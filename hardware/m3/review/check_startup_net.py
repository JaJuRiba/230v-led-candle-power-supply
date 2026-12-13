#!/usr/bin/env python3
"""Check M3 startup wiring in an independently exported KiCad XML netlist."""
import argparse
import xml.etree.ElementTree as ET


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nets(path):
    root = ET.parse(path)
    netlist = {}
    seen = set()
    for node in root.findall('./nets/net'):
        name = node.attrib['name']
        pins = [(part.attrib['ref'], part.attrib['pin']) for part in node]
        require(name not in netlist and len(set(pins)) == len(pins)
                and not (seen & set(pins)), f'Duplicate net or pin at {name}')
        netlist[name] = set(pins)
        seen.update(pins)
    return root, netlist


def check(path, baseline=None):
    root, actual = nets(path)
    branches = range(1, 6)
    expected = {
        '/Ports/BANK': {('XR13', '1')} | {
            (f'U60{i}', p) for i in branches for p in ('1', '10')
        } | {(f'C60{i}', '1') for i in branches},
        '/Ports/PORT_RUN': {('XR14', '1')} | {(f'R62{i}', '1') for i in branches},
        '/PRE': {('R301', '1')} | {('Q501', str(p)) for p in range(5, 9)},
        '/Guard/SW_OUT': {('XR10', '1')} | {('Q502', str(p)) for p in range(5, 9)},
        '/Guard/DRV12': {(r, '1') for r in ('C501', 'C503', 'C504', 'R501', 'U501', 'U502', 'XR8')},
        '/Guard/BLOCK': {('R501', '2'), ('U502', '4'), ('XR9', '1')},
        '/Buck/CUT12': {('C701', '1'), ('C702', '1'), ('R705', '1'), ('U701', '2'), ('XR11', '1')},
        '/Buck/BUCK_OUT': {('C705', '1'), ('C706', '1'), ('C707', '1'), ('L701', '2'), ('R701', '1'), ('XR12', '1')},
    }
    comps = {c.attrib['ref']: c for c in root.findall('./components/comp')}
    for i in branches:
        expected[f'/Ports/ON{i}'] = {(f'U60{i}', '3'), (f'R62{i}', '2'), (f'R63{i}', '1')}
        require((f'R63{i}', '2') in actual['/SEC_RET'], f'R63{i} return missing')
        for ref, value in ((f'R62{i}', '1k 1%'), (f'R63{i}', '10k 1%')):
            require(comps[ref].findtext('value') == value, f'Wrong value for {ref}')
    for name, members in expected.items():
        require(actual.get(name) == members, f'Wrong members on {name}: {actual.get(name)}')
    witness = comps['XR14']
    require(witness.findtext('footprint') in (None, '') and
            {'exclude_from_bom', 'exclude_from_board'} <=
            {p.get('name') for p in witness.findall('property')}, 'XR14 must be virtual')
    if baseline:
        _, prior = nets(baseline)
        new_refs = {'XR14'} | {f'R6{j}{i}' for j in (2, 3) for i in branches}
        moved = {(f'U60{i}', '3') for i in branches}
        old = {n: p - moved for n, p in prior.items()}
        stripped = {n: {p for p in pins - moved if p[0] not in new_refs}
                    for n, pins in actual.items()}
        require(old == {n: p for n, p in stripped.items() if p}, 'Unrelated root connectivity changed')
    print(f'{len(actual)} nets checked; five independent pull-downs, four open power boundaries, no PORT_RUN driver')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('netlist')
    cli.add_argument('--baseline')
    args = cli.parse_args()
    check(args.netlist, args.baseline)
