"""Run from this directory with ngspice 44.2; stdout is the report."""
import itertools
import math
from pathlib import Path
import re
import subprocess
import tempfile


def run(deck, **changes):
    text = Path(deck + '.cir').read_text()
    for key, value in changes.items():
        text, count = re.subn(r'\b' + key + r'=(?!=)[^\s]+', key + '=' + str(value), text)
        if count != 1:
            raise ValueError(key)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'case.cir'
        f.write_text(text)
        p = subprocess.run(['ngspice', '-n', '-b', str(f)], text=True,
                           capture_output=True, timeout=15)
    if p.returncode or re.search('error|failed|aborted', p.stderr + p.stdout, re.I):
        raise RuntimeError(p.stdout + p.stderr)
    return {k: float(v) for k, v in re.findall(r'^([a-z0-9()]+)\s+=\s+([-+.0-9e]+)', p.stdout, re.M)}


print('mode_V short_port source_A P1_V P2_V P3_V P4_V P5_V')
for m, short in itertools.product(range(2), range(6)):
    r = run('ports', mode=m, fault=short)
    load = .284 if short else .254
    good = (3.015 + 1.5*m)*.99 - load*.035 - .05*.335
    volts = [r[f'v(p{i})'] for i in range(1, 6)]
    expected = [load] + [.0008 if i == short else good for i in range(1, 6)]
    actual = [-r['i(vreg)']] + volts
    if not all(math.isclose(a, b, abs_tol=2e-6) for a, b in zip(actual, expected)):
        raise ValueError((actual, expected))
    print(3 + 1.5*m, short, *actual)

print('mode_V L_uH C_uF lag_us detect_us L_at_open_A bank_peak_V margin_after_30mV_V')
for m, (l, c), lag in itertools.product(range(2), [(15, 47), (5, 47), (15, 22), (5, 22)], [.5, 1, 3]):
    r = run('weld', mode=m, lag=f'{lag}u', induct=f'{l}u', cap=f'{c}u')
    if not (abs(r['opened'] - r['detect'] - lag*1e-6) < 5e-9 and
            3.09515 + 1.515*m < r['tracking'] < r['peak'] and
            abs(r['residual'] - r['peak']) < .001):
        raise ValueError(r)
    margin = (5.1 if m else 3.4) - .03 - r['peak']
    if (l, c) == (15, 47) and ((lag == 1 and margin <= 0) or (lag == 3 and margin >= 0)):
        raise ValueError('baseline or late-opening control changed')
    print(3 + 1.5*m, l, c, lag, round(r['detect']*1e6, 5), r['current'], r['peak'], round(margin, 6))
