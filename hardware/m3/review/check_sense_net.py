#!/usr/bin/env python3
"""Audit the six passive taps against the published revision-E root netlist."""
import argparse
import copy

from check_startup_net import nets, require


def audit(actual, expected):
    require(actual == expected, 'Unexpected connectivity: ' + ', '.join(
        name for name in sorted(actual.keys() | expected.keys())
        if actual.get(name) != expected.get(name)))


def check(path, baseline):
    root, actual = nets(path)
    old, expected = nets(baseline)
    prior = {c.get('ref'): c.findtext('value') for c in old.findall('./components/comp')}
    comps = {c.get('ref'): c for c in root.findall('./components/comp')}
    new = set()
    for i in range(6):
        top, bottom, cap, witness = f'R81{i}', f'R82{i}', f'C81{i}', f'XS{i}'
        name = '/Ports/BANK' if i == 0 else f'/Ports/OUT{i}'
        expected[name].add((top, '1'))
        expected['/SEC_RET'].update({(bottom, '2'), (cap, '2')})
        expected[f'/Ports/Sense/TAP{i}'] = {(top, '2'), (bottom, '1'), (cap, '1'), (witness, '1')}
        for ref, value in ((top, '15k 1%'), (bottom, '6.8k 1%'), (cap, '1nF'), (witness, 'PortLeft')):
            new.add(ref)
            require(comps[ref].findtext('value') == value, f'Wrong value at {ref}')
        props = {p.get('name') for p in comps[witness].findall('property')}
        require(comps[witness].findtext('footprint') in (None, '') and
                {'exclude_from_bom', 'exclude_from_board'} <= props, f'{witness} must remain virtual')
    require(set(comps) == set(prior) | new and not (set(prior) & new), 'Unexpected component set')
    require(all(comps[ref].findtext('value') == value for ref, value in prior.items()), 'Prior component value changed')
    audit(actual, expected)
    for keep, remove in (('/Ports/OUT1', '/Ports/OUT2'), ('/Ports/BANK', '/Guard/SW_OUT'),
                         ('/Ports/Sense/TAP1', '/Ports/RUN1'), ('/PRE', '/Buck/BUCK_OUT')):
        bad = copy.deepcopy(actual)
        bad[keep].update(bad.pop(remove))
        try:
            audit(bad, expected)
        except ValueError:
            continue
        raise ValueError(f'Undetected bridge: {keep}, {remove}')
    print(f'{len(actual)} nets checked; exactly six passive taps; four bridge controls rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    parser.add_argument('--baseline', required=True)
    args = parser.parse_args()
    check(args.netlist, args.baseline)
