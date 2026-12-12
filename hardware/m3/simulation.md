# Secondary design limits | ngspice 44.2

Run `python3 sweep.py` here with ngspice on PATH. [Recorded output](results.txt). These are two separate behavioral models, not a component simulation. Physical tests NOT RUN.

## Port allocation

[Static circuit](ports.cir): target 3.015 / 4.515 V before the guard, ±1% total DC, with 50 mV extra allowed for ripple and steps. Positive offset compensates some of the path loss. Zero-load DC highs 3.04515 / 4.56015 V. Allocate 35 mΩ hot common path, 135 mΩ per limiter and 200 mΩ branch round trip including connectors. The last figure requires shorter or heavier wiring than a 1 m pair of 0.14 mm² copper. No credit for the P1 limiter: its current ceiling is too high.

With all five at 50 mA plus 4 mA overhead, the low corner gives 2.95921 / 4.44421 V. Rotating a 10 mΩ short and assuming an 80 mA ceiling leaves 2.95816 / 4.44316 V on the other four. Require 60–80 mA limiting over tolerance, including a separate bound on initial excess charge. A short can dissipate ~369 mW at high setting in one limiter; require thermal shutdown or latch. This model assumes the limiter works; it does not demonstrate selectivity during a transient.

At 10.5 V after input protection and 75% assumed efficiency, budget (284 mA + 26 mA) × 4.61015 / (10.5 × 0.75) + 8 mA = 189.5 mA. The 26 mA represents 130 µF maximum aggregate at 0.20 V/ms. Require a qualified source before ramp, loads inhibited until ready and controlled connection of downstream capacitance. Not a bound on hot plug, short pulse, startup efficiency or inrush at the raw input.

## Common fault

[Transient circuit](weld.cir): impose 14 V directly at the switching node with 0.6 A initial inductor current and no load. Effective reservoir ESR 10 mΩ, 5 µF downstream, latest trips 3.22 / 4.83 V. Measure the first 12 µs, not steady survival. Subtract an additional 30 mV ringing allowance from the 3.4 / 5.1 V dummy ceilings. These are engineering allocations, **not candle ratings**.

- At 15 µH / 47 µF, 1 µs from threshold to open produces 3.275 / 4.895 V on the common bank. Even here the coil carries up to 4.16 A at opening, not the current through the guard.
- At 5 µH / 22 µF the low mode has only 3 mV remaining at 1 µs. Reject that timing target. All eight 3 µs cases miss the budget after reserve.
- **Target 500 ns total**, not comparator delay alone. Minimum modeled margin then 97.8 mV across the eight sampled corners. This is not a continuous worst-case proof. Require guaranteed L vs current and temperature, effective capacitance, fault slope and maximum initial current. A slower ramp from a lower initial voltage can build more coil current before trip.

Next circuit gate: independent reference, divider, comparator, latch, driver and bilateral switch. Verify threshold extrema against normal peaks 3.09515 / 4.61015 V, then verify timing including overdrive, gate charge, parasitics, feedthrough and actual current cessation. Reject any direct path bypassing L. Check remote cable ringing, reverse collapse, hot restart and device SOA. The ideal breaker omits all these effects. The upstream LC can overshoot even the forced voltage; qualify or clamp that side independently. No selected BOM or KiCad integration implied.
