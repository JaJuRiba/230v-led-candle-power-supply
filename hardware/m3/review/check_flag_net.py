#!/usr/bin/env python3
"""Audit the passive FLAG network against the revision-F root export."""
import argparse
import copy

from check_sense_net import audit
from check_startup_net import nets, require


def check(path, baseline):
    root, actual = nets(path)
    old, expected = nets(baseline)
    prior = {c.get('ref'): c.findtext('value') for c in old.findall('./components/comp')}
    comps = {c.get('ref'): c for c in root.findall('./components/comp')}
    values, virtuals = {}, set()
    for i in range(1, 6):
        flag = (f'U60{i}', '2')
        old_names = [name for name, pins in expected.items() if flag in pins]
        require(len(old_names) == 1 and expected[old_names[0]] == {flag}, f'Baseline FLAG{i} was not open')
        del expected[old_names[0]]
        eol, pull, rx, ex = f'R83{i}', f'R84{i}', f'XF{i}', f'XE{i}'
        expected[f'/Ports/FLAG{i}'] = {flag, (eol, '1'), (pull, '2'), (rx, '1')}
        expected[f'/Ports/Flag/EXC{i}'] = {(pull, '1'), (ex, '1')}
        expected['/SEC_RET'].add((eol, '2'))
        values.update({eol: '10k 1%', pull: '10k 1%', rx: 'PortLeft', ex: 'PortLeft'})
        virtuals.update({rx, ex})
    audit(actual, expected)
    require(not (set(prior) & values.keys()) and set(comps) == prior.keys() | values.keys(), 'Unexpected component set')
    for ref, value in (prior | values).items():
        require(comps[ref].findtext('value') == value, f'Wrong value at {ref}')
    for ref in virtuals:
        props = {p.get('name') for p in comps[ref].findall('property')}
        require(comps[ref].findtext('footprint') in (None, '') and
                {'exclude_from_bom', 'exclude_from_board'} <= props, f'{ref} must remain virtual')
    bridges = (('/Ports/FLAG1', '/Ports/FLAG2'), ('/Ports/FLAG1', '/Ports/RUN1'),
               ('/Ports/Flag/EXC1', '/Ports/Flag/EXC2'), ('/Ports/Flag/EXC1', '/AUX5'),
               ('/Ports/BANK', '/Guard/SW_OUT'), ('/PRE', '/Buck/BUCK_OUT'))
    for keep, remove in bridges:
        bad = copy.deepcopy(actual)
        bad[keep].update(bad.pop(remove))
        try:
            audit(bad, expected)
        except ValueError:
            continue
        raise ValueError(f'Undetected bridge: {keep}, {remove}')
    print(f'{len(actual)} nets checked; five independent passive FLAG circuits; {len(bridges)} bridge controls rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    parser.add_argument('--baseline', required=True)
    args = parser.parse_args()
    check(args.netlist, args.baseline)
