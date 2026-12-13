#!/usr/bin/env python3
"""M3 D conditional startup screen. Prints reproducible CSV to stdout."""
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
RCH = 470.0
MATCH = 0.015
DWELL = 0.0001
TIMEOUT = 0.060


def match(target, cap, leak, start=0.0):
    """Stiff PRE, ideal unilateral resistor path, constant BANK load."""
    if start > target:
        # Retained charge control: no sink or leakage credit for a prebiased bank.
        if leak != 0:
            raise ValueError('Hot test assumes zero bank leakage')
        return (DWELL, start) if start <= target + MATCH else None
    equilibrium = target - RCH * leak
    if equilibrium <= target - MATCH:
        return None
    entry = 0 if start >= target - MATCH else RCH * cap * math.log(
        (equilibrium - start) / (equilibrium - target + MATCH))
    t = entry + DWELL
    if t > TIMEOUT:
        return None
    return t, equilibrium + (start - equilibrium) * math.exp(-t / (RCH * cap))


def run(exe, scratch, deck, names, **parameters):
    spec = '.param ' + ' '.join(f'{k}={v:.12g}' for k, v in parameters.items())
    path = scratch / 'case.cir'
    path.write_text((HERE / f'startup_{deck}.cir').read_text().replace('* @PARAMS@', spec))
    result = subprocess.run([exe, '-n', '-b', path.name], cwd=scratch,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    if result.returncode or re.search(r'error|failed|timestep too small', result.stdout, re.I):
        raise RuntimeError(f'{deck} {parameters}:\n{result.stdout}')
    values = {}
    for name in names:
        hits = re.findall(rf'^\s*{name}\s*=\s*(\S+)', result.stdout, re.M | re.I)
        if len(hits) != 1 or not math.isfinite(float(hits[0])):
            raise RuntimeError(f'Bad measurement {name}:\n{result.stdout}')
        values[name] = float(hits[0])
    return values


def exercise(exe, fine, out):
    step = 0.5e-9 if fine else 1e-9
    keys: tuple[str, ...] = ('study', 'mode', 'case', 'cap_uF', 'path_ohm', 'ind_nH', 'leak_uA',
            'elapsed_ms', 'mismatch_mV', 'bank_peak_V', 'pre_min_V', 'forward_A',
            'reverse_A', 'reverse_uC', 'bank_end_V', 'i_end_A', 'bank_min_V',
            'feed_ohm', 'enable_ramp_us', 'port_sum_A', 'out_end_V', 'delay_ns', 'result')
    rows = csv.DictWriter(out, keys, lineterminator='\n')
    rows.writeheader()

    def emit(**kw):
        rows.writerow({k: f'{v:.7g}' if isinstance(v, float) else v for k, v in kw.items()})

    with tempfile.TemporaryDirectory(prefix='m3-startup-') as tmp:
        scratch = Path(tmp)
        for mode, target, ceiling, dummy in [('low', 3.09515, 3.4, 60), ('high', 4.61015, 5.1, 90)]:
            for cap, leak in product((5e-6, 13.2e-6), (0, 25e-6, 50e-6, 100e-6, 1e-3)):
                ready = match(target, cap, leak)
                if bool(ready) != (leak <= 25e-6):
                    raise RuntimeError('Unexpected match/leakage classification')
                values = {} if not ready else dict(elapsed_ms=ready[0]*1000,
                                                   mismatch_mV=(target-ready[1])*1000)
                emit(study='precharge', mode=mode, case='cold', cap_uF=cap*1e6,
                     leak_uA=leak*1e6, result='match' if ready else 'reject', **values)
            if match(target, 13.2e-6, 0, target+.2) is not None:
                raise RuntimeError('Charged bank must inhibit closure')
            emit(study='precharge', mode=mode, case='hot retained', cap_uF=13.2,
                 leak_uA=0, mismatch_mV=-200, result='reject')
            # Even one branch at 1.7 V exceeds the available charge current.
            deficit = 1.7/(dummy+.350) - (target-1.7)/RCH
            if deficit <= 0:
                raise RuntimeError('Early-enable negative control did not overload precharge')
            emit(study='precharge', mode=mode, case='one port early at 1.7 V',
                 forward_A=(target-1.7)/RCH, port_sum_A=1.7/(dummy+.350), result='reject')
            for cap, path, ind in product((5e-6, 13.2e-6), (.015, .035, .220), (10e-9, 25e-9, 100e-9)):
                for name, initial, leak in [('cold 25 mV bound', target-.025, 25e-6),
                                            ('hot 25 mV bound', target+.025, 0),
                                            ('cold 20 mV bound', target-.020, 25e-6),
                                            ('hot 20 mV bound', target+.020, 0),
                                            ('7 ms forced, 1 mA', (target-.470)*(-math.expm1(-.007/(RCH*cap))), .001)]:
                    r = run(exe, scratch, 'close', ('bank_hi', 'pre_lo', 'i_fwd', 'i_min'),
                            target=target, cap=cap, path=path, ind=ind, initial=initial, leak=leak, step=step)
                    peak = max(r['i_fwd'], -r['i_min'])
                    ok = r['bank_hi']+.030 <= ceiling and peak <= .500
                    if (name.startswith('7 ms') and ok) or ('20 mV' in name and not ok):
                        raise RuntimeError(f'Unexpected closure screen classification: {name}')
                    emit(study='closure', mode=mode, case=name, cap_uF=cap*1e6, path_ohm=path,
                         ind_nH=ind*1e9, leak_uA=leak*1e6, mismatch_mV=(target-initial)*1000,
                         bank_peak_V=r['bank_hi'], pre_min_V=r['pre_lo'], forward_A=r['i_fwd'],
                         reverse_A=max(0, -r['i_min']), result='screen pass' if ok else 'screen fail')
            for delay, cap, path, ind in product((50e-9, 250e-9, 1e-6), (5e-6, 13.2e-6),
                                                 (.015, .035), (10e-9, 25e-9, 100e-9)):
                r = run(exe, scratch, 'reverse', ('i_min', 'q_reverse', 'bank_end', 'i_end'),
                        target=target, cap=cap, path=path, ind=ind, delay=delay, step=step)
                emit(study='collapse', mode=mode, case='100 ns PRE fall', cap_uF=cap*1e6,
                     path_ohm=path, ind_nH=ind*1e9, delay_ns=delay*1e9,
                     reverse_A=max(-r['i_min'], -r['i_end']),
                     reverse_uC=r['q_reverse']*1e6, bank_end_V=r['bank_end'], i_end_A=r['i_end'],
                     result='no reverse stress allowance')
            for feed, ramp in product((.050, .200), (1e-9, 100e-6, 500e-6)):
                r = run(exe, scratch, 'load', ('bank_lo', 'i_peak', 'i_ports', 'out_end'),
                        feed=feed, ramp=ramp, target=target, rload=dummy, step=(10e-9 if fine else 20e-9))
                emit(study='loading', mode=mode, case='all five after closure', feed_ohm=feed,
                     enable_ramp_us=ramp*1e6, bank_min_V=r['bank_lo'], forward_A=r['i_peak'],
                     port_sum_A=r['i_ports'], out_end_V=r['out_end'], result='illustrative only')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--ngspice', default='ngspice')
    cli.add_argument('--fine', action='store_true', help='halve maximum internal timestep')
    args = cli.parse_args()
    exercise(args.ngspice, args.fine, sys.stdout)
