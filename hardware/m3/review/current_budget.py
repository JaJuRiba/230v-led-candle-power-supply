#!/usr/bin/env python3
"""Deterministic DC and acquisition allocations; not a silicon model."""
import argparse
from itertools import product
import xml.etree.ElementTree as ET


def shunts(path):
    root = ET.parse(path)
    values = {c.attrib['ref']: c.findtext('value') for c in root.findall('components/comp')}
    specs = set()
    for i in range(1, 6):
        value = values.get(f'R85{i}')
        if not value:
            raise ValueError(f'Missing R85{i} value')
        resistance, tolerance = value.split()
        if not (resistance.endswith('R') and tolerance.endswith('%')):
            raise ValueError(f'Unexpected R85{i} units')
        specs.add((float(resistance[:-1]), float(tolerance[:-1]) / 100))
    if len(specs) != 1:
        raise ValueError('Shunts must share one transfer budget')
    return specs.pop()


def window(amps, r, tol, extra_error=0.010):
    # 0.500 V reference; error allocated separately from ±40 µV input error.
    outcomes = [0.500 + (amps * r * (1 + tol * rs) + 40e-6 * os)
                * 100 * (1 + 0.004 * gs) + extra_error * es
                for rs, os, gs, es in product((-1, 1), repeat=4)]
    return min(outcomes), max(outcomes)


def main(path):
    r, tol = shunts(path)
    trip = 1.050
    low, high = r * (1 - tol), r * (1 + tol)
    # Sense divider worst draw rounded upwards; receiver is still absent.
    healthy = 0.05025
    print(f'Shunt {r:.3f} ohm, total tolerance ±{tol:.1%}; trip {trip:.3f} V')
    for amps, description in ((0.0, 'zero'), (healthy, '50 mA load + tap'),
                              (0.055, '55 mA ambiguous control'), (0.060, '60 mA detect allocation'),
                              (0.065, '65 mA near-match example'), (0.080, '80 mA sensitivity'),
                              (-0.020, '-20 mA reverse sensitivity')):
        v0, v1 = window(amps, r, tol)
        print(f'{description:29s} {v0:.6f} to {v1:.6f} V')
    good = trip - window(healthy, r, tol)[1]
    bad = window(0.060, r, tol)[0] - trip
    print(f'Healthy / 60 mA decision margins: {1e3*good:.3f} / {1e3*bad:.3f} mV')
    print(f'Worst 50.25 mA / 80 mA added drop: {1000*healthy*high:.3f} / {1000*0.080*high:.3f} mV')
    print(f'80 mA shunt dissipation: {1000*0.080**2*high:.3f} mW (steady illustration)')
    # Assume 70-ohm load and a 65 mA plateau through it; omit divider here only.
    print(f'Near-match example OUT 4.550 V; switch VIN−VOUT with shunt: '
          f'{1000*(4.61015 - 4.550 - 0.065*high):.2f} to {1000*(4.61015 - 4.550 - 0.065*low):.2f} mV')
    clock_min, clock_max = 980, 1020
    analog = 0.250  # ms, target not a guaranteed acquisition bound
    path = analog + 2000 / clock_min
    print(f'Target continuous overload acquisition: {path:.3f} ms; '
          f'fastest dwell less acquisition target: {28000/clock_max - path:.3f} ms')
    ambiguous = window(0.055, r, tol)
    shorted = window(0.065, 0, 0)
    reversed_inputs = window(-0.020, r, tol)  # a reversal points below baseline while linear
    if not (good > 0 and bad > 0 and ambiguous[0] < trip < ambiguous[1]
            and shorted[1] < trip and reversed_inputs[1] < 0.500
            and window(healthy, r, tol, 0.050)[1] > trip):
        raise ValueError('Budget or negative-control behavior changed')
    print('Controls: 55 mA ambiguous; shunt bypass aliases zero; reverse does not assert forward trip; ±50 mV receiver fails.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist', nargs='?', default='net.xml')
    main(parser.parse_args().netlist)
