#!/usr/bin/env python3
"""Check H against the G root: only the five output paths may change."""
import argparse
import copy

from check_sense_net import audit
from check_startup_net import nets, require


def check(path, baseline):
    root, actual = nets(path)
    old, expected = nets(baseline)
    prior = {c.get('ref'): c.findtext('value') for c in old.findall('./components/comp')}
    comps = {c.get('ref'): c for c in root.findall('./components/comp')}
    new = {}
    for i in range(1, 6):
        out, internal = f'/Ports/OUT{i}', f'/Ports/SW{i}'
        cap_side = {(f'U60{i}', '7'), (f'U60{i}', '8'), (f'C61{i}', '1')}
        connector_side = {('J601', str(2 * i - 1)), (f'R81{i}', '1')}
        require(expected[out] == cap_side | connector_side, f'Unexpected baseline at {out}')
        shunt, plus, minus = f'R85{i}', f'XP{i}', f'XN{i}'
        expected[internal] = cap_side | {(shunt, '1'), (plus, '1')}
        expected[out] = connector_side | {(shunt, '2'), (minus, '1')}
        new.update({shunt: '0.10R 1%', plus: 'PortLeft', minus: 'PortLeft'})
    audit(actual, expected)
    require(not (prior.keys() & new.keys()) and set(comps) == prior.keys() | new.keys(), 'Unexpected component set')
    for ref, value in (prior | new).items():
        require(comps[ref].findtext('value') == value, f'Wrong value at {ref}')
    for ref in new:
        props = {p.get('name') for p in comps[ref].findall('property')}
        require(not comps[ref].findtext('footprint'), f'No footprint selected at {ref}')
        if ref.startswith('X'):
            require({'exclude_from_bom', 'exclude_from_board'} <= props, f'{ref} must remain virtual')
        else:
            require(not (props & {'exclude_from_bom', 'exclude_from_board', 'dnp'}), f'{ref} is not a series population candidate')
    controls = []
    for i in range(1, 6):
        out, internal = f'/Ports/OUT{i}', f'/Ports/SW{i}'
        wrong_tap = copy.deepcopy(actual)
        tap = (f'R81{i}', '1')
        wrong_tap[out].remove(tap)
        wrong_tap[internal].add(tap)
        controls.append(wrong_tap)
    for keep, remove in (('/Ports/SW1', '/Ports/OUT1'), ('/Ports/OUT1', '/Ports/OUT2'),
                         ('/Ports/SW1', '/Ports/RUN1'), ('/Ports/SW1', '/Ports/BANK'),
                         ('/Ports/BANK', '/Guard/SW_OUT'), ('/PRE', '/Buck/BUCK_OUT')):
        bridge = copy.deepcopy(actual)
        bridge[keep].update(bridge.pop(remove))
        controls.append(bridge)
    for bad in controls:
        try:
            audit(bad, expected)
        except ValueError:
            continue
        raise ValueError('Undetected negative control')
    print(f'{len(actual)} nets checked; five series shunts and ten open sense boundaries; {len(controls)} negative controls rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    parser.add_argument('--baseline', required=True)
    args = parser.parse_args()
    check(args.netlist, args.baseline)
