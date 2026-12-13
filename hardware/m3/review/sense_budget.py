#!/usr/bin/env python3
"""Deterministic DC and first-order bounds for the passive admission taps."""
from itertools import product
from math import log

RT, RB, C = 15000., 6800., 1e-9
CORNERS = tuple(product((RT*.99, RT*1.01), (RB*.99, RB*1.01)))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sense(voltage, error=.005):
    # Positive current flows out of the divider into the hypothetical receiver.
    values = [(voltage*b - current*a*b)/(a+b) + offset
              for a, b in CORNERS for current in (-1e-6, 1e-6)
              for offset in (-error, error)]
    return min(values), max(values)


def window(healthy_lo, healthy_hi, reject_lo, reject_hi, lower, upper):
    margin = min(sense(healthy_lo)[0]-lower, lower-sense(reject_lo)[1],
                 upper-sense(healthy_hi)[1], sense(reject_hi)[0]-upper)
    require(margin > 0, 'Window not separable at all corners')
    return margin


def main():
    dead = .078
    require(sense(.2)[1] < dead < sense(.3)[0], 'Dead aperture missed')
    print(f'DEAD: {sense(.2)[1]*1000:.3f} < {dead*1000:.1f} < {sense(.3)[0]*1000:.3f} mV')
    require(sense(.2, .010)[1] >= sense(.3, .010)[0], 'Larger receiver error should close DEAD aperture')
    # Inclusive guaranteed healthy intervals are on PCB terminals, not end of cable.
    for mode, hlo, hhi, rlo, rhi, lo, hi in (
        ('3.0', 2.90, 3.10, 2.75, 3.30, .881, 1.000),
        ('4.5', 4.37, 4.62, 4.15, 4.86, 1.328, 1.478),
    ):
        print(f'{mode} V: healthy tap [{sense(hlo)[0]:.6f}, {sense(hhi)[1]:.6f}] V; '
              f'window [{lo:.3f}, {hi:.3f}] V; minimum margin '
              f'{1000*window(hlo, hhi, rlo, rhi, lo, hi):.3f} mV')
    require(sense(3.10)[1] < 1.328 and sense(4.37)[0] > 1.000, 'Wrong mode slipped through')
    require(sense(4.62)[1] >= sense(4.80)[0], 'Tighter high-mode upper allocation should fail')
    # Idealized negative controls: disconnected divider upper leg and dead receiver clamp.
    require(max(1e-6*b+.005 for _, b in CORNERS) < dead, 'Open upper leg must demonstrate false DEAD')
    clamp = .3
    iback = max((4.61015-clamp)/a-clamp/b for a, b in CORNERS)
    print(f'Unpowered 0.30 V clamp: {1e3*iback:.3f} mA per tap, {6e3*iback:.3f} mA six taps')
    require(iback > 0, 'Unexpected no-backfeed control')
    print(f'Six taps draw at most {max(6*(4.61015 + 1e-6*b)/(a+b) for a,b in CORNERS)*1e3:.3f} mA with valid receiver')
    tau = max(a*b/(a+b)*1.2*C for a,b in CORNERS)
    print(f'One-pole 1% step settling: {tau*log(100)*1e6:.2f} us (stiff source, no receiver acquisition)')
    # First-order estimate: lump both caps on the slow discharge timescale.
    # Positive output leakage and receiver injection raise the final floor.
    tmax = 0
    for a, b in CORNERS:
        floor = 5e-6*(a+b)+1e-6*b
        tmax = max(tmax, (a+b)*(2.64e-6+1.2*C)*log((4.61015-floor)/(.20-floor)))
    print(f'Discharge to physical 0.20 V: {tmax*1e3:.2f} ms (conditional, never a timer interlock)')
    print('Negative controls: wrong mode rejected; tighter window, wider error, open top and clamp expose limits')


if __name__ == '__main__':
    main()
