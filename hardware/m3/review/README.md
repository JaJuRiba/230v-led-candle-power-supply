# M3 A | Overvoltage detector, not a disconnect

**NOT FOR FABRICATION OR ENERGIZATION.** [Project](m3.kicad_pro) · [Root](m3.kicad_sch) · [Monitor](Monitor.kicad_sch) · [PDF](m3.pdf) · [Netlist](net.xml) · [ERC](erc.rpt)

![Root](svg/m3.svg)
![Monitor](svg/m3-Monitor.svg)

KiCad 10.0.8 root export: seven connected nets plus five singleton unused reference pins. Checked all memberships including XR1–4 (review endpoints only). XML source path shortened to the filename. Zero ERC errors/warnings; passive pins do not check drive or power. Extracted CLI reported a missing global api.v1.schema.json resource separately. The independent AUX5 supply, feedback key agreement, latch, driver, switch, buck and five ports are not implemented here.

## Detector allocation

TLV3201AIDBVR, 5 V, active high. Its 4 mV full-temperature offset limit at mid-supply and 1.2 mV typical hysteresis are not a bound for an arbitrary ramp. The 20 mV overdrive / 15 pF test is not a switch-off guarantee.[1] REF5025IDGKR provides 2.5 V nominal, high grade ±0.05% initial. Require 1–50 µF effective output capacitance and ESR ≤1.5 Ω; verify DC bias, stability and startup.[2]

Model combined input error ±12 mV (5 mV reference allowance, 4 mV offset, 3 mV remaining for hysteresis and other error), ±50 nA sense leakage, resistors ±0.2% total and 0–1 Ω bridge. These are conditional allocations. PRE threshold = (2.5 ± 0.012) × (1 + R301 / Rbottom) ± 50 nA × R301. Rbottom is R302 alone or in parallel with R303 plus bridge. Use opposite resistor corners.

- Open: 3.134645–3.170391 V vs 3.09515 V normal maximum. Latest with 20 mV overdrive: 3.195631 V.
- Bridged: 4.704109–4.768108 V vs 4.61015 V normal maximum. Latest with overdrive: 4.806070 V.

The lower bounds must cover release too before enabling. No auto-rearm. Check reference settling and default-off behavior with loss of AUX5. Input clamps can inject current back into AUX5; the comparator input current limit is 10 mA, not permission to back-power the rail.[1] No protection credited after trip without a separate clamp and bias survival check.

## Revised timing decision

Run `ngspice -n -b ramp.cir` (44.2); compare CASE lines to [cases.txt](cases.txt). [Deck](ramp.cir) includes 12 pF sense allocation, latest resistor corner, 50 nA and 2.532 V decision level. Delay starts **after** that crossing and includes comparator, latch, driver and actual current cessation. Mode 0/1 = low/high. Stiff 14 V, 0.6 A initial coil, 5 µF bank, no load. Starting voltages are shared stress points, not high-mode steady operation. The zero-start case deliberately forces an already conducting guard, not a normal startup sequence.

Across 24 cases per delay, peak plus 30 mV exceeded the provisional 3.4/5.1 V dummy ceilings in 0 at 250 ns, 3 at 500 ns and 24 at 3 µs. All three 500 ns misses start at zero. **Do not rely on 500 ns alone.** Keep the guard off until PRE is inside a qualified mode window and reject rapid crossings. The simulated switch is not latched: it can close again when the comparator deasserts. Recheck brownout and reclosure separately; the product must hold the fault until deliberate reset. Target 250 ns after overdrive for further evaluation, not a proven hardware capability.

The large simulated coil currents expose the limits of an ideal fixed inductor and stiff source, not a prediction of obtainable current. No transistor, core saturation, gate feedthrough, cable ringing, source clamp, real bias or load model. The output may remain charged. No physical tests run.

## Sources

[1] https://www.ti.com/lit/ds/symlink/tlv3201.pdf

[2] https://www.ti.com/lit/ds/symlink/ref50.pdf
