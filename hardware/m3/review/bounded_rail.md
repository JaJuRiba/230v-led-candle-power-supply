# M3 | Mode-bounded intermediate rail — regulation and weld tradeoff

**NOT FOR FABRICATION OR ENERGIZATION.** A mode-specific first stage can constrain a final pass weld at DC, but neither the precision-LDO candidates nor the provisional weld transient close the low-mode gate. Do not populate or connect another KiCad power stage on these results. The E root and P1 are unchanged.

## Boundary and DC feasibility

`Isolated source → Stage 1 (mode-bounded rail) → Stage 2 (shared precision regulator) → separate default-off BANK disconnect → five individual 50 mA ports`. The final regulator would sense before the disconnect. A mode-aware protection circuit must still observe BANK or another node proven equivalent in the fault under review. This is an alternative to [downstream current conditioning](output_conditioner.md), not a schematic change.

If Stage 2 welds, assume the first stage can drive BANK to its maximum no-load crest; take no load sink, outage or series-resistance credit at DC. With Stage 1 nominal `S`, fractional DC tolerance `e`, an additional bidirectional excursion `d` (not already included in `e`), and 10.85 mV interstage loss (310 mA × 35 mΩ, separate from the existing 35 mΩ common output allocation), require:

- `S ≥ (Stage 2 DC maximum + required pin headroom + d + interstage loss)/(1−e)`.
- `S ≤ (dummy ceiling − 30 mV ringing allowance − d)/(1+e)`.

Use the existing final DC upper bounds 3.04515/4.56015 V and provisional dummy ceilings 3.4/5.1 V, not load withstand ratings. Required pin headroom is for the **accuracy specification at the final IC**, not the lower voltage at which an already-degraded dropout criterion is measured. Even an ideal, invariant intermediate rail with zero loss and zero headroom would need ≥4.56015 V for high mode and ≤3.370 V to contain the low-mode weld. An intermediate rail must be mode-specific for this containment mechanism.

| Assumed mid-rail tolerance and excursion | Maximum final-stage pin headroom, low / high | Example at 100 mV final headroom: nominal intermediate intervals, low / high |
|---|---:|---|
| ±0.75%, no extra excursion | 263.83 / 423.52 mV | 3.17985–3.34491 / 4.70630–5.03226 V |
| ±0.75%, ±50 mV separate excursion | 164.57 / 324.26 mV | 3.23023–3.29529 / 4.75667–4.98263 V |

Across [40 DC cases](bounded-rail-results.csv), 24 have nonempty intervals under their stated static assumptions. At 200 mV accuracy headroom with ±0.75% and ±50 mV, low mode is already short by 35.70 mV of nominal setpoint window. At 500 mV low mode fails even with **perfect Stage 1 precision and no path or transient losses**: 3.54515 V required versus the full 3.4 V dummy ceiling. High mode fails once the stated losses, 30 mV reserve and ±0.75% tolerance are applied, even with no extra excursion. These intervals are necessary but do not cover a fast weld transient.

## Exact part screens

- **TPS7A5201RPSR**: TI SBVS295A §6.5 gives ±0.75% from 5 mA with VIN 1.4–6.5 V under the table conditions (`VIN = VOUT(nom) + 0.5 V` here); the ±0.5% and 65 mV maximum dropout rows are at **VIN = 1.1 V with BIAS**, not at these intermediate rails.[1] The DC accuracy row is interesting, but no credit for carrying it down to the required low-mode operating headroom. Do not linearly scale a dropout row from another bias point. Meeting the 5 mA condition before bank closure would need local loading or separate evidence below 5 mA. That preload must not consume the matched bank's charge allowance and must enter the source budget. TI warns that reverse current can damage the device with OUT > IN + 0.3 V; neither EN nor the discharge resistor supplies reverse isolation.[1]
- **TPS7A9401DSCR**: TI SBVS336C §6.5 gives ±1% on NR/SS current in the relevant voltage band and a separate ±2 mV output offset.[2] Even with an ideal set resistor and without path loss, the worst-case output envelope is `N × (1 ± 0.01) ± 0.002 V`; shifting `N` cannot satisfy both limits of a ±1% window. Do not substitute the headline figure for the combined output budget. Reject as an untrimmed final stage for this allocation independently of the headroom question.

## Weld transient at an illustrative DC midpoint

Use the midpoint of each 100 mV, ±0.75%, ±50 mV interval. Apply the corresponding worst Stage 1 crest as a stiff source at the instant of weld (3.337227/4.956175 V) into a BANK already at the normal upper dynamic envelope (3.09515/4.61015 V). Series loop: 35/100/220 mΩ, 10/25/100 nH, zero initial current. BANK: 5 or 13.2 µF effective, no load. Treat the source as held stiff and give no credit for shutoff. This separate sensitivity tests one already-charged state; a lower initial BANK can ring higher. It does not model regulator recovery, distributed wiring, capacitor ESL, opening, load thresholds or reverse behavior.

| Mode | Overshoot above 30 mV reserve | Peak above dummy ceiling | Worst peak | Largest simulated loop current (different case) |
|---|---:|---:|---:|---:|
| Low | 6 / 18 | 5 / 18 | 3.500838 V | 4.254006 A |
| High | 7 / 18 | 3 / 18 | 5.190041 V | 6.080687 A |

The worst voltage uses 35 mΩ, 100 nH and 5 µF in both modes. Its ideal overshoot factor is `F = exp(−πζ/√(1−ζ²)) = 0.675864`; `peak = crest + F(crest − initial)`. Solving back from each ceiling gives maximum source crests of 3.27706/4.90245 V **with no reserve for additional ringing**. Substituting these into the DC tolerance equations leaves at most **73.01/159.20 mV** for required accuracy headroom in that fixture. In low mode this excludes even the illustrative 100 mV lead if the path remains undamped. The largest modeled currents are not device current bounds. The capacitor values are BANK-only; the final regulator's mandatory upstream-of-disconnect bypass is not represented as a separate node. Include the actual capacitor locations and path parasitics before relying on any damping or extra-capacitance credit. A new stage must meet both drop and independently bounded dynamic charge or damp the weld loop without spending the wanted DC margin.

## Other independent failure paths

- **Stage 1 weld:** the final stage must withstand the *actual* fault envelope at its pins, stay regulated or disconnect before loss of control, and cover stored energy after opening. A directly exposed 10.5–13.3 V source already exceeds the recommended input range of these LDOs (6.5/5.7 V).[1][2] At 13.3 V and 310 mA, an ideal surviving linear stage would dissipate 3.19/2.72 W even without ground current. A qualified intermediate protection boundary, not a 14 V assumption, is needed before choosing the final stage. Do not count this fault as a simultaneous weld of both stages.
- **Wrong code, collapse and startup:** Stage 1 high / Stage 2 low defeats the low-mode weld budget if left enabled. Independent sensing, a keyed load mode and no live change are required; same-state logic alone does not detect a common wrong key. Reverse collapse must be closed independently at both stages, and no regulator power-good substitutes for two-sided matching or default-off RUN1–5. Recheck local bypass discharge, hot restart and early port load.
- **Next decision:** do not advance either LDO or connect the open E feeds. Reopen this architecture only with a credible Stage 1 fault boundary and a final stage with guaranteed low-headroom accuracy plus a controlled weld loop; otherwise advance independent port limiting and command qualification instead of another timing-only common-series substitution.

## Reproduction

Run `python3 -B bounded_rail.py` for the DC CSV; it evaluates both extreme inequalities independently and checks positive and negative controls. Run `python3 -B bounded_rail_weld.py --ngspice /path/to/ngspice` (44.2), with [editable deck](bounded_rail_weld.cir) and [36 recorded results](bounded-rail-weld-results.csv). The runner cross-checks each simulated peak against the passive RLC solution. The 0.5 ns run repeated byte-for-byte; `--fine` (0.25 ns) changed reported peaks by at most 1 µV and 1 µA without changing any classifications. Fresh KiCad 10.0.8 ERC found zero violations, and the fresh root netlist passed all 72 E net checks against D. The CLI logs its missing global API schema separately. Zero of five ports powered, no PCB or physical tests.

PDFs checked: [1] SHA-256 `c175a1861cb8e09cc46b01fa9dd3e307052ccd55d5fef9584fbbc920de12a3e4`; [2] SHA-256 `1a4fcdb00111c72cc9acdca72ea119428cf7a14882bda8135c48a472641fe862`.

## Sources

[1] https://www.ti.com/lit/ds/symlink/tps7a52.pdf — TI tps7a52 datasheet
[2] https://www.ti.com/lit/ds/symlink/tps7a94.pdf — TI tps7a94 datasheet
