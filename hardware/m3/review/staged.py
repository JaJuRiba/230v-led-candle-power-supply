#!/usr/bin/env python3
"""M3 E five-port startup fixture and conditional budget, not sequencer firmware."""
import argparse
import csv
from itertools import product
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SCENARIOS = {
    'simultaneous': (0, 5, False),
    '100us': (100, 5, False),
    '1ms': (1000, 5, False),
    'third short, blind': (1000, 5, True),
    'third short, block later': (1000, 3, True),
}
NAMES = ('bank_lo', 'bank_hi', 'loop_peak', 'source_peak', 'bank_final', 'source_final',
         *(f'out{i}' for i in range(1, 6)))


def simulate(exe, scratch, *, target, feed, cap, dummy, scenario, step):
    spacing, enabled, short = SCENARIOS[scenario]
    overhead = .004
    lines, measures = [], []
    for i in range(1, 6):
        start = 25 + spacing * (i - 1)
        cmd = f'PWL(0 0 {start}u 0 {start + .1:.1f}u 1)' if i <= enabled else '0'
        load = .01 if short and i == 3 else dummy + .2
        lines += [f'Vcmd{i} cmd{i} 0 {cmd}',
                  f'Bport{i} bank out{i} I=v(cmd{i})*min(80m,max(0,(v(bank)-v(out{i}))/0.350))',
                  f'Cout{i} out{i} 0 {cap}u ic=0', f'Rload{i} out{i} 0 {load}']
        measures.append(f'.meas tran out{i} find v(out{i}) at=5100u')
    spec = f'.param target={target} feed={feed} bankcap={5*cap:.7g}u overhead={overhead} step={step}'
    deck = (HERE / 'startup_staged.cir').read_text()
    for marker, text in (('PARAMS', spec), ('PORTS', '\n'.join(lines)), ('MEAS', '\n'.join(measures))):
        if deck.count(f'* @{marker}@') != 1:
            raise ValueError(f'Invalid template: {marker}')
        deck = deck.replace(f'* @{marker}@', text)
    path = scratch / 'case.cir'
    path.write_text(deck)
    p = subprocess.run([exe, '-n', '-b', path.name], cwd=scratch, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    if p.returncode or re.search(r'error|failed|timestep too small', p.stdout, re.I):
        raise RuntimeError(f'{scenario}: {p.stdout}')
    got = {}
    for name in NAMES:
        val = re.findall(rf'^\s*{name}\s*=\s*(\S+)', p.stdout, re.M | re.I)
        if len(val) != 1 or not math.isfinite(float(val[0])):
            raise RuntimeError(f'Invalid measurement {name}: {p.stdout}')
        got[name] = float(val[0])
    # Independent steady-state KCL; separately detect uncommanded or missing ports.
    healthy = enabled - int(short)
    rpath = .035 + feed
    ibias = overhead + .080 * short
    itotal = (ibias + healthy * target / (dummy+.550)) / (1 + healthy * rpath / (dummy+.550))
    b = target - itotal * rpath
    if abs(got['bank_final'] - b) > 5e-6 or abs(got['source_final'] - itotal) > 5e-6:
        raise ValueError(f'{scenario}: settled KCL mismatch: {got}')
    for i in range(1, 6):
        want = 0 if i > enabled else .0008 if short and i == 3 else b * (dummy+.2)/(dummy+.550)
        if abs(got[f'out{i}'] - want) > 5e-6:
            raise ValueError(f'{scenario}: wrong settled OUT{i}')
    return got


def sweep(exe, fine, output):
    step = '50n' if fine else '100n'
    columns = ('mode', 'src_V', 'feed_ohm', 'cap_each_uF', 'scenario', *NAMES, 'droop_V', 'budget')
    w = csv.DictWriter(output, columns, lineterminator='\n')
    w.writeheader()
    with tempfile.TemporaryDirectory(prefix='m3-staged-') as tmp:
        for (mode, low, high, dummy), upper, feed, cap in product(
            [('low', 2.98485, 3.09515, 60), ('high', 4.46985, 4.61015, 90)],
            (False, True), (.050, .100, .200), (1.0, 2.64)
        ):
            target = high if upper else low
            results = {}
            for scenario in SCENARIOS:
                r = simulate(exe, Path(tmp), target=target, feed=feed, cap=cap, dummy=dummy,
                             scenario=scenario, step=step)
                results[scenario] = r
                droop = target - r['bank_lo']
                budget = max(r['loop_peak'], r['source_peak']) <= .310 and droop <= .050
                w.writerow(dict(mode=mode, src_V=target, feed_ohm=feed, cap_each_uF=cap,
                                scenario=scenario, droop_V=f'{droop:.7f}',
                                budget='within' if budget else 'exceeds', **r))
            if not (results['simultaneous']['loop_peak'] > .400 and
                    results['1ms']['loop_peak'] < results['simultaneous']['loop_peak'] and
                    results['third short, blind']['loop_peak'] > results['1ms']['loop_peak'] and
                    results['third short, block later']['loop_peak'] <
                    results['third short, blind']['loop_peak']):
                raise ValueError(f'Startup negative control failed: {results}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--ngspice', default='ngspice')
    cli.add_argument('--fine', action='store_true')
    opt = cli.parse_args()
    sweep(opt.ngspice, opt.fine, sys.stdout)
