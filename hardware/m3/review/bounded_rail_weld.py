#!/usr/bin/env python3
"""Check the nominal midpoint screen against a forced, passive RLC weld."""
import argparse
import csv
from itertools import product
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from bounded_rail import I_PATH, MODES, R_INTERSTAGE, RING_RESERVE, interval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngspice', default='ngspice')
    parser.add_argument('--fine', action='store_true')
    args = parser.parse_args()
    template = Path(__file__).with_suffix('.cir').read_text()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('mode', 'R_ohm', 'L_nH', 'C_uF', 'initial_V', 'crest_V',
                     'peak_V', 'peak_A', 'ring_V', 'within_ring_reserve', 'within_ceiling'))
    classifications = []
    with tempfile.TemporaryDirectory(prefix='m3-bounded-weld-') as scratch:
        circuit = Path(scratch) / 'weld.cir'
        for (mode, target, ceiling), r, l_nh, c_uf in product(
            MODES, (0.035, 0.1, 0.22), (10, 25, 100), (5, 13.2)
        ):
            lo, hi, _ = interval(target, ceiling, 0.1, 0.0075, 0.05, I_PATH * R_INTERSTAGE)
            vb, vf = target * 1.01 + 0.05, (lo + hi) / 2 * 1.0075 + 0.05
            params = dict(VB=vb, VF=vf, RR=r, LL=f'{l_nh}n', CB=f'{c_uf}u',
                          DT='0.25n' if args.fine else '0.5n')
            lines = template.splitlines()
            if sum(line.startswith('.param ') for line in lines) != 1:
                raise ValueError('expected one deck parameter line')
            circuit.write_text('\n'.join(
                '.param ' + ' '.join(f'{k}={v}' for k, v in params.items())
                if line.startswith('.param ') else line for line in lines
            ) + '\n')
            result = subprocess.run([args.ngspice, '-n', '-b', str(circuit)], cwd=scratch,
                                    text=True, capture_output=True, check=True, timeout=30)
            log = result.stdout + '\n' + result.stderr
            if re.search(r'\b(error|failed|aborted)\b', log, flags=re.I):
                raise ValueError(log)
            measures = []
            for name in ('peak', 'ipk'):
                values = re.findall(rf'^{name}\s*=\s*(\S+)', log, flags=re.M)
                if len(values) != 1 or not math.isfinite(float(values[0])):
                    raise ValueError(f'missing or invalid {name}: {log}')
                measures.append(float(values[0]))
            peak, ipk = measures
            zeta = r / 2 * math.sqrt(c_uf / l_nh * 1000)
            fraction = math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)) if zeta < 1 else 0
            analytic = vf + (vf - vb) * fraction
            if abs(peak - analytic) > 20e-6 or ipk <= 0:
                raise ValueError(f'model mismatch {mode}/{r}/{l_nh}/{c_uf}: {peak}, {analytic}, {ipk}')
            ring_ok, ceiling_ok = peak - vf <= RING_RESERVE, peak <= ceiling
            classifications.append((mode, ring_ok, ceiling_ok))
            writer.writerow((mode, r, l_nh, c_uf, *(f'{x:.6f}' for x in (vb, vf, peak, ipk, peak-vf)),
                             int(ring_ok), int(ceiling_ok)))
    if len(classifications) != 36:
        raise ValueError('incomplete sweep')
    for mode, _, _ in MODES:
        outcomes = {(r, c) for m, r, c in classifications if m == mode}
        if (True, True) not in outcomes or (False, False) not in outcomes:
            raise ValueError(f'missing pass/fail controls: {mode} {outcomes}')


if __name__ == '__main__':
    main()
