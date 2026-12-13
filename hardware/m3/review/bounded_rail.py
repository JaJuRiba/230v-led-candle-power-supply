#!/usr/bin/env python3
"""M3 shared dual-series-stage feasibility screen; not a silicon model."""
import csv
from itertools import product
import sys

# Existing allocated source target and dummy ceiling, not candle ratings.
MODES = (("low", 3.015, 3.4), ("high", 4.515, 5.1))
I_PATH = 0.310
R_INTERSTAGE = 0.035  # new sensitivity, in addition to the existing common path
RING_RESERVE = 0.030


def interval(target, ceiling, headroom, accuracy, excursion, path_drop):
    """Return required and allowed nominal upstream setpoints, in volts."""
    required_pin = target * 1.01 + headroom
    minimum = (required_pin + excursion + path_drop) / (1 - accuracy)
    maximum = (ceiling - RING_RESERVE - excursion) / (1 + accuracy)
    max_headroom = maximum * (1 - accuracy) - excursion - path_drop - target * 1.01
    return minimum, maximum, max_headroom


def sweep():
    for (mode, target, ceiling), headroom, accuracy, excursion in product(
        MODES, (0.100, 0.150, 0.200, 0.300, 0.500), (0.0075, 0.015), (0, 0.050)
    ):
        drop = I_PATH * R_INTERSTAGE
        lo, hi, max_headroom = interval(target, ceiling, headroom, accuracy, excursion, drop)
        mid = (lo + hi) / 2
        # Independent endpoint substitution: in-band under simultaneous worst
        # low regulation and high no-load weld, or fails both at the midpoint.
        observed = [
            (mid * m + e - drop >= target * 1.01 + headroom,
             mid * m + e + RING_RESERVE <= ceiling)
            for m, e in product((1 - accuracy, 1 + accuracy), (-excursion, excursion))
        ]
        limit_checks = (all(x[0] for x in observed), all(x[1] for x in observed))
        feasible = lo <= hi
        if limit_checks != (feasible, feasible) or feasible != (headroom <= max_headroom):
            raise ValueError(f"interval/endpoint disagreement: {mode}, {lo}, {hi}")
        yield (mode, headroom, accuracy, excursion, lo, hi, hi - lo, max_headroom, feasible)


def main():
    rows = list(sweep())
    if len(rows) != 40 or len({row[:4] for row in rows}) != 40:
        raise ValueError("missing or repeated cases")
    for mode in ("low", "high"):
        anchor = {row[1:4]: row[-1] for row in rows if row[0] == mode}
        if not anchor[(0.100, 0.0075, 0.050)]:
            raise ValueError(f"{mode} positive control failed")
    low = [row for row in rows if row[0] == "low"]
    if any(row[-1] for row in low if row[1] == 0.500):
        raise ValueError("low-mode headroom negative control failed")
    # Even perfect DC, no series loss and zero headroom cannot share one
    # invariant intermediate rail across the two output codes.
    low_ceiling = MODES[0][2] - RING_RESERVE
    if MODES[1][1] * 1.01 <= low_ceiling:
        raise ValueError("invariant-rail negative control failed")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "final_headroom_V", "first_accuracy_fraction",
                     "first_excursion_V_each_direction", "nominal_min_V", "nominal_max_V",
                     "nominal_window_V", "max_final_headroom_V", "conditional_window"))
    for *numbers, feasible in rows:
        writer.writerow((numbers[0], *(f"{v:.6f}" for v in numbers[1:]),
                         "OPEN" if feasible else "EMPTY"))


if __name__ == "__main__":
    main()
