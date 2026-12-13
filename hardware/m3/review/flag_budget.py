#!/usr/bin/env python3
"""Conditional DC and lumped-RC screen; no MAX4995 silicon model."""
from itertools import product
from math import exp

from check_startup_net import require


R = (9900, 10100)
V = (3.234, 3.366)
ERR = 0.025
ILEAK = 3e-6  # FLAG + receiver
IOFF = ILEAK + 2e-6  # extra disconnected-driver allocation
ON, OFF = (1.45, 1.85), (-0.10, 0.15)


def bounds(values):
    return min(values) - ERR, max(values) + ERR


def inside(inner, outer):
    return outer[0] < inner[0] <= inner[1] < outer[1]


def report(name, interval):
    print(f'{name:34} {interval[0]:+8.4f} to {interval[1]:+8.4f} V')


def cross(v, up, r1, r2, link, ia, ib):
    # Excitation ON at A, high-Z at B, grounded termination at each end.
    ga, gb, gl = 1/up + 1/r1, 1/r2, 1/link
    ja, jb = v/up + ia, ib
    det = ga * gb + gl * (ga + gb)
    return ((ja * (gb + gl) + jb * gl) / det,
            (ja * gl + jb * (ga + gl)) / det)


def main():
    good = bounds([(v/up + i)/(1/up + 1/dn)
                   for v, up, dn, i in product(V, R, R, (-ILEAK, ILEAK))])
    dark = bounds([i*r for i, r in product((-IOFF, IOFF), R)])
    opened = bounds([v+i*r for v, i, r in product(V, (-ILEAK, ILEAK), R)])
    asserted = bounds([0, 0.4])
    for name, result in [('Healthy, excitation on', good), ('Healthy, excitation high-Z', dark),
                         ('Open line or termination, on', opened), ('Asserted FLAG, on', asserted),
                         ('Hard return short, on', bounds([0])), ('Hard BANK short, on', bounds([2.90, 4.62]))]:
        report(name, result)
    require(inside(good, ON) and inside(dark, OFF), 'Healthy corner rejected')
    require(max(asserted[1], ERR) < ON[0] and min(opened[0], 2.90-ERR) > ON[1], 'Fault corner accepted')
    print(f'Maximum excitation source current: {1e3*V[1]/min(R):.3f} mA per branch under a ground short')
    print(f'Five intact lines, max passive draw: {1e3*5*(V[1]/(2*min(R)) + ILEAK/2):.3f} mA, excluding active bias')

    for link in (0.1, 1000, 10000, 100000, 1e6):
        pairs = [cross(v, up, ra, rb, link, ia, ib)
                 for v, up, ra, rb, ia, ib in product(V, R, R, R, (-ILEAK, ILEAK), (-IOFF, IOFF))]
        a, b = [bounds(vals) for vals in zip(*pairs)]
        report(f'{link:g} ohm link, excited side', a)
        report(f'{link:g} ohm link, high-Z side', b)
        if link <= 10000:
            require(a[1] < ON[0] or b[0] > OFF[1], 'Bridge negative control accepted')
        if link == 1e6:
            require(inside(a, ON) and inside(b, OFF), 'Weak bridge no longer illustrates blind spot')

    # Equal bias masks a hard interline bridge when the two branches match.
    require(inside(bounds([3.3/2]), ON), 'Symmetric always-on control no longer aliases')
    # A FLAG lead fracture ahead of the termination leaves the passive network intact.
    require(inside(good, ON) and inside(dark, OFF), 'Lost device stub control no longer aliases')
    # Lumped line settling only; ADC acquisition and digital qualification are separate.
    tau = max(R) * 200e-12
    print(f'One 10.1k/200pF pole: tau {tau*1e6:.2f} us, 1% at {4.60518*tau*1e6:.2f} us')
    require(V[1] * exp(-50e-6/tau) < 1e-3, '50 us wait insufficient in the lumped pole model')
    require(5 * 50e-6 < 1e-3/1.02, 'Settling alone exceeds one fastest controller tick')
    print('Five walking excitation phases allocate 250 us settling; no acquisition or CDC included.')
    print('Always-on cross-short and open device-stub controls alias; passive supervision is not independent protection.')


if __name__ == '__main__':
    main()
