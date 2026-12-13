#!/usr/bin/env python3
"""Check revision E enable isolation and net-for-net preservation against D."""
import argparse
from check_startup_net import nets, require


def check(path, baseline):
    root, actual = nets(path)
    _, prior = nets(baseline)
    old = prior.pop('/Ports/PORT_RUN')
    require(old == {('XR14', '1')} | {(f'R62{i}', '1') for i in range(1, 6)},
            'Expected the revision D common command baseline')
    components = {c.attrib['ref']: c for c in root.findall('./components/comp')}
    for i in range(1, 6):
        xr = f'XR{13+i}'
        name = f'/Ports/RUN{i}'
        wanted = {(xr, '1'), (f'R62{i}', '1')}
        require(actual.get(name) == wanted, f'{name} must be open and private')
        witness = components[xr]
        props = {p.get('name') for p in witness.findall('property')}
        require(witness.findtext('footprint') in (None, '') and
                {'exclude_from_bom', 'exclude_from_board'} <= props,
                f'{xr} must be virtual')
        for ref, value in ((f'R62{i}', '1k 1%'), (f'R63{i}', '10k 1%')):
            require(components[ref].findtext('value') == value, f'Wrong value for {ref}')
        del actual[name]
    require(prior == actual, 'Unrelated root connectivity changed, including open power feeds')
    print(f'{len(actual)+5} nets checked; five undriven independent enables; power feeds unchanged')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('netlist')
    cli.add_argument('--baseline', required=True)
    args = cli.parse_args()
    check(args.netlist, args.baseline)
