# M3 | Shared secondary buck — conditional review

**NOT FOR FABRICATION OR ENERGIZATION.** [Child](Buck.kicad_sch) · [Library](M3Buck.kicad_sym). The nominal codes work on paper. **Reject for release:** the LMR36510ADDAR cannot substantiate ±1% DC, and the low-mode peak screen overlaps the independent monitor. Neither startup nor 50 mV dynamics is qualified. No physical tests or regulator simulation.

## Boundary and implementation

KiCad 10 project `m3`, root `2342916e-7009-576a-9c8e-0ad31bd841e5`, sheet `Buck` UUID `6505ab1e-7430-44d0-8099-2fd3ecae07b0`. Register `M3Buck` as KiCad library `${KIPRJMOD}/M3Buck.kicad_sym`. Exactly three passive sheet pins:

| Pin | Intended interface | Review parent |
|---|---|---|
| `CUT12` | U701.2, C701/702.1, R705.1; isolated post-protection 12 V, 10.5–13.3 V at pins assumed | Leave open; no qualified source |
| `SEC_RET` | U701.1 and thermal pad 9, bypass and divider returns | Common floating secondary return only |
| `BUCK_OUT` | L701.2, C705–707.1, R701.1; eventual pre-guard rail and Kelvin origin for PRE | Leave open; no PRE, guard or load feed |

Reuses the M2-C1 preregulator family for input margin and a documented 400 kHz, 1 A power stage, **not** its voltage budget. U701 DDA: EN 3 via R705/R706, PG 4 deliberately NC (not a precision window), FB 5, VCC 6 locally bypassed only, BOOT 7 to SW 8 via C704. Pad number 9 is a CAD convention: thermal ground attachment, not a substitute for PGND. Verify land mapping. Keep input ceramics tight, SW compact, FB and return Kelvin-quiet. No path from SW to BUCK_OUT around L701.[1]

JP701 is a factory-controlled, inaccessible configuration link, not a user switch. Require a sealed keyed assembly with a separate monitor pole JP301, open/open low or bridged/bridged high only. No live changes. Mechanical retention, coding verification and independent startup/run agreement inhibit are **missing**. An open high link drops the code; a false bridge raises it. High monitor with low buck leaves low loads underprotected; the reverse can trip. A common wrong code defeats agreement. Keep guard off for wrong, unstable or unknown codes. No dependence on firmware or PG for overvoltage interruption.

## DC error and monitor conflict

Use the allocations from M3 `simulation.md` and `review/README.md` (B). Let T = R701 + R702 = 60,449.9 Ω; G = 1/R703 + h/(R704 + Rlink), R703 = 30 kΩ, R704 = 40.3 kΩ, h = 0/1. Calculate `V = Vref (1 + T G) + Ierr T`. Assume each feedback resistor ±0.10% **total** including drift, link 0–1 Ω, ±50 nA combined FB/board leakage referred to FB, open leakage included. Take opposite top/bottom extremes, zero link resistance for high voltage, 1 Ω for low. Typical FB leakage 2.1 nA is not used as a guarantee.[1]

| Code | Ideal 1 V, zero leakage/link | Required DC (V) | FB screen (V) | Wider light-load screen (V) |
|---|---:|---:|---:|---:|
| Open | 3.0149967 (−3.3 µV) | 2.98485–3.04515 | 2.96279–3.06734 (−1.73/+1.74%) | 2.96279–3.09753 (−1.73/+2.74%) |
| Bridged | 4.5149942 (−5.8 µV) | 4.46985–4.56015 | 4.43730–4.59289 (−1.72/+1.73%) | 4.43730–4.63811 (−1.72/+2.73%) |

TI §§6.5–6.8: 0.985–1.015 V FB already misses even with perfect resistors. Separately apply the −1.5/+2.5% PFM system range to the ideal divider result instead of stacking it on FB. The latter is a typical-circuit, 24 V system specification, not production tested; neither extrapolation guarantees this line/load range. Require a different precision solution or verified correction with about ±0.76% or better left for all regulator errors, including line/load and mode shifts. One-point trim alone cannot establish that.[1]

Adding the allowed 50 mV gives 3.14753 / 4.68811 V against B earliest trips 3.134645 / 4.704109 V: **−12.89 / +16.00 mV** margin before other uncertainty. Recheck release too. Do not raise trips to mask this. At the opposite corner, 310 mA through 35 mΩ plus 50 mA through 135 + 200 mΩ costs 27.60 mV: healthy DC could be 2.93519 / 4.40970 V before dynamics. Original port margins no longer apply.

## Power stage and dynamics

- L701 XAL6060-223MEC, 22 µH ±20% gives 17.6 µH initial minimum. Coilcraft lists 60.6 mΩ max at 25 °C and 5.6 A typical at 30% inductance loss; neither proves hot fault behavior.[2] Assume 15 µH minimum **in normal operation** and 90 mΩ hot. TI Table 8-1 uses 22 µH at 3.3 and 5 V, with three and two 22 µF rated capacitors respectively.[1]
- C705–707: three 22 µF 50 V X7R candidates, 66 µF nameplate, **47 µF nominal effective target** (71.2% retention), 10 mΩ effective ESR assumption, 79.2 µF upper screen at +20%. No exact MLCC, biased minimum or ESR guarantee. Verify both modes, cold/hot, aging, ESL, ripple current, tolerance and loop gain with downstream capacitance. C701/702 require at least 2.2 µF effective bulk ceramic plus HF bypass; C703/704 are 1 µF / 100 nF, 16 V ceramic per TI. Check source impedance and input damping.[1]
- Round the high dynamic screen up to 4.69 V. Allow 465 mΩ for either switch (HS/LS maxima 465/310 mΩ at specified test) plus L DCR. `D ≈ (4.69 + 0.310 × 0.555)/10.5 = 0.4631`; shortest corresponding off interval 1.167 µs at 460 kHz vs 102 ns max minimum off-time. Even an illustrative 2.86 V low at 13.3 V needs ~467 ns on vs 92 ns nominal minimum, not a guaranteed maximum. These are steady PWM comparisons, not dropout or UV ride-through proof.[1]
- At 13.3 V, 340 kHz, 15 µH, ideal CCM `ΔIpp = V(1−V/Vin)/(Lf)` at nominal low/high = 0.457/0.585 A. Screening 4.69 V gives 0.595 A p-p, 0.608 A peak at 310 mA vs 1.6 A minimum HS limit at specified conditions. **Already above the M3 0.6 A initial fault case.** At light load do not extrapolate CCM. The 2.4 A max HS limit at test conditions does not bound delayed interruption, saturation or a welded switch.[1]
- `ΔVpp ≈ ΔIpp(ESR + 1/(8fC))` gives 8.15/10.42 mV at nominal codes, 10.61 mV at 4.69 V. A 310 mA step costs another 3.1 mV ESR. Reserving full p-p ripple leaves only `47 µF × (50−10.61−3.1) mV / 310 mA = 5.50 µs` of uncompensated deficit. Not a pass: check burst ripple, load release, line steps, remote ringing, guard connection, short onset and recovery with a real control model and measurements.

## Startup, loading and heat

R705/R706 = 61.9 kΩ/10 kΩ. With ±1% total each, EN rising 1.157–1.3 V and assumed ±50 nA, `Vin,start = Ven(1 + R705/R706) ± I R705` gives 8.17–9.52 V. This **auto-starts before guaranteed CUT12**; typical 110 mV EN hysteresis does not qualify brownout. Require source-ready gating or a different enable circuit and independent load inhibit. Check prebias, sudden collapse, reverse paths, retry and hot restart.[1]

M3 budget: five healthy × 50 + 4 = 254 mA; four healthy × 50 + 80 limited fault + 4 = 284 mA. Include divider (about 0.06 mA) in overhead. Add 130 µF × 0.20 V/ms = 26 mA for **310 mA**. This assumes a functioning branch limiter; not implemented. With 79.2 µF local maximum, only 50.8 µF remains in that aggregate allocation.

TI internal soft-start 3–6 ms.[1] Linear full-span proxy to 4.69 V: 0.782–1.563 V/ms, not the required 0.20 V/ms (23.45 ms minimum). Local charge alone ~62–124 mA; all 130 µF together up to ~203 mA. Even local fast charge plus 284 mA asks ~408 mA, or ~251 mA input at end of ramp at 10.5 V, assumed 75% and 8 mA extra. These are averages over a hypothetical ramp, not peak bounds. Hold downstream off, qualify local inrush separately and slew-limit downstream connection; if the slope limit applies to PRE itself replace U701 or implement qualified ramp control. CUT12 bypass alone at +20% needs 78.5 µC to 13.3 V; input slew and source current limit unknown.

At 310 mA and 4.69 V, Pout = 1.454 W. At 75% assumed efficiency `Iin = Pout/(0.75 × 10.5) + 8 mA = 192.6 mA` vs original 189.5 mA at 4.61015 V. No source margin claimed. Conversion loss 0.485 W plus separate overhead up to 0.106 W at 13.3 V. With 0.596 A ripple, `Irms² = 0.31² + ΔIpp²/12`; ~58 mW switch conduction and ~11 mW L copper are **inside** conversion loss, not additional. Switching, core loss and efficiency unverified. Assigning all conversion loss to U701 at 70 °C local ambient gives ~90.8 °C using TI 42.9 K/W test-board θJA; a 110 °C design target requires ≤82.5 K/W before adjacent heating. Verify pad, copper, enclosure, branch fault heating and thermal coupling; not a junction guarantee.[1]

## Fault and CAD status

A forced 14 V SW with 3 V initially across the bank gives `(14−3)/15 µH ≈ 0.733 A/µs` before losses or saturation. Re-run the B overdrive-to-interruption study (250 ns target, **not** 500 ns assumed safe) with bounded initial current, nonlinear L, effective C extremes, actual clamp, wiring, source and guard. At 4.69 V local 79.2 µF stores 0.871 mJ before further source energy. No output clamp, independent cutoff, reverse blocking, discharge guarantee, mode interlock, source qualification or port protection here. Check FB, SW, BOOT, capacitor and monitor injection stress at overshoot and loss of bias. No isolation barrier provided by this buck.

Historical standalone check: KiCad 10.0.8 scratch parent with matching project, library table and all three pins intentionally NC: ERC 0 errors / 0 warnings; XML checked 16 parts, ten connected nets plus unused PG, and PDF visually inspected. CLI also reported missing global `api.v1.schema.json`. Passive symbols do not check drive. Not a repository integration, footprint assignment, safety verification or release.

## Sources

[1] https://www.ti.com/lit/ds/symlink/lmr36510.pdf — TI SNVSBD7B, November 2025, §§4–8, especially pin functions, thermal and electrical tables, timing, system conditions and Table 8-1. Retrieved PDF SHA-256 `044a93685ac555b1fe1241ed91ad439300f7b22fa87e5b38eaf57da88e083a7b`.

[2] https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal60xx/xal6060-223 — Coilcraft manufacturer-indexed electrical specifications, XAL6060-223MEC row and notes 2–6; hot curves not verified.
