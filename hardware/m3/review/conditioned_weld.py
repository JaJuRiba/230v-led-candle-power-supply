#!/usr/bin/env python3
"""Sweep local stored-energy bypass of a forward current conditioner."""
import argparse
import csv
from itertools import product
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DECK = Path(__file__).with_suffix('.cir')
MODES = {'low': (3.09515, 3.195631, 3.4), 'high': (4.61015, 4.806070, 5.1)}
LIMIT = 0.4
RESERVE = 0.03


def oracle(t, h, v0, cl, co, r):
    total = cl + co
    tau = r * cl * co / total
    delta_eq = r * LIMIT * co / total
    excess = h - v0 - delta_eq
    vout = v0 + (LIMIT * t - cl * excess * math.expm1(-t / tau)) / total
    current = (delta_eq + excess * math.exp(-t / tau)) / r
    return vout, current


def crossing(target, h, v0, cl, co, r):
    args = (h, v0, cl, co, r)
    lo, hi = 0., 1e-3
    if not v0 < target < oracle(hi, *args)[0] or h - v0 <= r * LIMIT:
        raise ValueError('crossing outside the monotonic model envelope')
    for _ in range(60):
        mid = (lo + hi) / 2
        if oracle(mid, *args)[0] < target:
            lo = mid
        else:
            hi = mid
    return (hi + lo) / 2


def simulate(exe, template, path, **params):
    for name, value in params.items():
        template, hits = re.subn(rf'(?m)(^\.param[^\n]*?\b{name}=)\S+',
                                 lambda m: f'{m[1]}{value:.15g}', template)
        if hits != 1:
            raise ValueError(f'Parameter {name}: {hits} assignments')
    path.write_text(template)
    result = subprocess.run([exe, '-n', '-b', path.name], cwd=path.parent,
                            text=True, capture_output=True, timeout=30)
    log = result.stdout + result.stderr
    if result.returncode or re.search(r'error|failed|aborted|too small', log, re.I):
        raise RuntimeError(log)
    readings = []
    for name in ('endpoint', 'peak', 'ipath'):
        values = re.findall(rf'(?m)^\s*{name}\s*=\s*(\S+)', log)
        if len(values) != 1 or not math.isfinite(float(values[0])):
            raise RuntimeError(f'Invalid measurement {name}: {log}')
        readings.append(float(values[0]))
    return readings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngspice', default='ngspice')
    parser.add_argument('--fine', action='store_true', help='halve maximum internal step')
    opt = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('mode input_V local_uF output_uF path_ohm delay_ns crossing_ns '
                    'bank_at_open_V path_peak_model_A path_at_open_A margin_V'.split())
    template = DECK.read_text()
    rows = 0
    with tempfile.TemporaryDirectory(prefix='m3-weld-') as work:
        path = Path(work) / 'case.cir'
        for mode, h, local, output, r, delay in product(
            MODES, (5.6, 6.2), (.47, 4.7, 10.), (15., 23.2), (.035, .1, .3), (0, 250, 500, 3000)
        ):
            v0, threshold, ceiling = MODES[mode]
            cl, co = local * 1e-6, output * 1e-6
            elapsed = crossing(threshold, h, v0, cl, co, r)
            opening = elapsed + delay * 1e-9
            expected, current = oracle(opening, h, v0, cl, co, r)
            step = 0.25e-9 if opt.fine else 0.5e-9
            end, peak, ipath = simulate(opt.ngspice, template, path, H=h, V0=v0, CL=cl, CO=co,
                                        ILIM=LIMIT, RPATH=r, TSTOP=opening, TSTEP=step)
            # Interval MAX may miss its final solver point; use explicit endpoint too.
            previous, _ = oracle(opening - step, h, v0, cl, co, r)
            if (abs(end - expected) > 15e-6 or not previous - 15e-6 <= peak <= expected + 15e-6
                    or abs(ipath - current) > 0.001):
                raise RuntimeError(f'Oracle mismatch {(mode,h,local,output,r,delay)}: '
                                   f'{(end,peak,ipath)} vs {(expected,current)}')
            v = max(end, peak)
            writer.writerow((mode, h, local, output, r, delay, f'{elapsed*1e9:.2f}', f'{v:.6f}',
                             f'{(h-v0)/r:.3f}', f'{ipath:.6f}', f'{ceiling-RESERVE-v:.6f}'))
            rows += 1
    if rows != 288:
        raise RuntimeError(f'Unexpected case count {rows}')


if __name__ == '__main__':
    main()
