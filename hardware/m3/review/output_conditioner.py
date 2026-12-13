#!/usr/bin/env python3
"""Check a delayed downstream current ceiling against the M3 bank charge budget."""
import argparse
import csv
from itertools import product
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from conditioned_weld import LIMIT, MODES, RESERVE

DECK = Path(__file__).with_suffix('.cir')
GUARD = 250e-9


def screen(mode, h, cap, feed, r, latency):
    start, overdrive, ceiling = MODES[mode]
    total = cap + feed
    initial = start + (h - start) * feed / total
    tau = r * total
    end_rc = h - r * LIMIT
    if not initial < overdrive < ceiling - RESERVE < end_rc:
        raise ValueError('Outside the screened fault envelope')

    def rc_time(voltage):
        return -tau * math.log1p(-(voltage - initial) / (h - initial))

    def rc_voltage(t):
        return initial - (h - initial) * math.expm1(-t / tau)

    # Guard timing is measured from the BANK overdrive, not from weld or
    # limiter activation. The chosen corners never exhaust limiter compliance.
    raw_cross = rc_time(overdrive)
    if raw_cross <= latency:
        cross = raw_cross
    else:
        cross = latency + (overdrive - rc_voltage(latency)) * total / LIMIT
    stop = cross + GUARD
    v = rc_voltage(min(stop, latency)) + max(0., stop - latency) * LIMIT / total
    if v >= end_rc and stop > latency:
        raise ValueError('Loss of limiter compliance')
    qfeed = cap * (initial - start)
    peak = min((h - initial) / r, LIMIT) if latency == 0 else (h - initial) / r
    return initial, cross, stop, v, qfeed, peak, ceiling - RESERVE


def run(exe, template, path, **params):
    for key, value in params.items():
        template, hits = re.subn(rf'(?m)(^\.param[^\n]*?\b{key}=)\S+',
                                 lambda m: f'{m[1]}{value:.15g}', template)
        if hits != 1:
            raise ValueError(f'Parameter {key}: {hits} assignments')
    path.write_text(template)
    result = subprocess.run([exe, '-n', '-b', path.name], cwd=path.parent,
                            capture_output=True, text=True, timeout=30)
    log = result.stdout + result.stderr
    if result.returncode or re.search(r'error|failed|aborted|too small', log, re.I):
        raise RuntimeError(log)
    values = []
    for key in ('endpoint', 'peak'):
        matches = re.findall(rf'(?m)^\s*{key}\s*=\s*(\S+)', log)
        if len(matches) != 1 or not math.isfinite(float(matches[0])):
            raise RuntimeError(f'Invalid measurement {key}: {log}')
        values.append(float(matches[0]))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngspice', default='ngspice')
    parser.add_argument('--fine', action='store_true', help='halve maximum internal step')
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('mode fault_V bank_uF feed_nF path_ohm limiter_ns overdrive_ns '
                    'bank_at_cutoff_V conductive_peak_model_A edge_charge_nC margin_V'.split())
    template = DECK.read_text()
    outcomes = set()
    cases = 0
    step = (0.125 if args.fine else 0.25) * 1e-9
    with tempfile.TemporaryDirectory(prefix='m3-output-') as scratch:
        path = Path(scratch) / 'case.cir'
        for mode, h, bank, feed, r, wait in product(
            MODES, (5.6, 6.2, 14.), (5., 13.2), (.1, 1., 10.), (.1, .3, 1.), (0, 50, 250, 'off')
        ):
            cap, cf = bank * 1e-6, feed * 1e-9
            latency = math.inf if wait == 'off' else wait * 1e-9
            initial, crossing, stop, expected, charge, peak, ceiling = screen(mode, h, cap, cf, r, latency)
            tfast = stop + 10e-9 if wait == 'off' else max(1e-12, latency)
            end, measured_peak = run(args.ngspice, template, path, H=h, VINIT=initial, CB=cap,
                                     CX=cf, RPATH=r, ILIM=LIMIT, TFAST=tfast, TSTOP=stop, TSTEP=step,
                                     INITIALARM=int(wait == 0))
            # Interval MAX may miss an endpoint; allow one internal step of rise.
            if (abs(end - expected) > 25e-6
                    or not expected - peak * step / (cap + cf) - 25e-6 <= measured_peak <= expected + 25e-6):
                raise RuntimeError(f'Oracle mismatch {(mode,h,bank,feed,r,wait)}: '
                                   f'{(end, measured_peak)} vs {expected}')
            v = max(end, measured_peak)
            outcomes.add((wait, v <= ceiling))
            writer.writerow((mode, h, bank, feed, r, wait, f'{crossing*1e9:.2f}', f'{v:.6f}',
                             f'{peak:.3f}', f'{charge*1e9:.3f}', f'{ceiling-v:.6f}'))
            cases += 1
    if cases != 432 or (0, False) in outcomes or ('off', False) not in outcomes:
        raise RuntimeError(f'Case count or controls invalid: {cases}, {outcomes}')


if __name__ == '__main__':
    main()
