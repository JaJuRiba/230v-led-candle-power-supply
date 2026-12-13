# M3 | Downstream current conditioning — fault charge and latency

**NOT FOR FABRICATION OR ENERGIZATION.** Moving the limiter downstream of the post-regulator and its required output capacitor removes the direct low-impedance discharge path only if the limiter controls the leading edge. An ideal 400 mA ceiling works in the fixture; a 50 ns response does not cover the sweep. No qualifying component or real actuator was established. Keep the revision E root unchanged and all positive feed gaps open.

## Candidate boundary

`Intermediate source → reverse barrier → precision regulator and its output bypass → fast forward conditioner → independent cutoff → BANK → five default-off ports`. Keep the regulator's sense point ahead of the conditioner: remote feedback across this path would change loop behavior and could demand the wrong voltage while the bank is disconnected. The independent, mode-aware cutoff must sense **BANK**, not the regulator output as on the existing PRE detector. Its bias, reset and ability to stop current during the fault remain separate requirements. Do not treat this forward limiter as a reverse barrier. Any precharge, telemetry or auxiliary feed crossing the partition must have its own bounded charge and shutdown behavior. All upstream storage, including the regulator's output capacitor, is represented by a voltage step held stiff; no depletion credit. Nothing in this study qualifies that regulator or the upstream source.

## Charge contract and model

For each mode start at the upper normal envelope (3.09515/4.61015 V). Use 5/13.2 µF effective BANK, 0.1/1/10 nF linear feedthrough across the entire conditioner/cutoff path, and 0.1/0.3/1 Ω unconditioned fault-path sensitivity. Assume the bank is already connected and take no load sink credit. At the weld, force 5.6 or 6.2 V; 14 V is a separate high-stress sensitivity, not a signed crest or a proven coincident fault. The model starts just after the step: `ΔVbank = ΔVsource × CX/(CB + CX)`. The largest charge into CB from that edge is 109 nC. The deck cannot infer impulse current or ringing. The conductive path is initially resistive, then limited to 400 mA after the indicated latency measured **from the weld**. The pre-limit current can exceed 100 A in a stiff-source, low-R sensitivity. This is not a hardware current bound.

The cutoff endpoint is 250 ns **after BANK first reaches overdrive** (3.195631/4.806070 V), not 250 ns after the weld. Sample the voltage at that imposed time; the cutoff itself and the waveform after opening are not modeled. Dummy ceilings are 3.4/5.1 V with 30 mV held for ringing, leaving 3.370/5.070 V. At 5 µF, the corresponding post-overdrive charge budgets are 0.872/1.320 µC. A full 400 mA × 250 ns uses 0.100 µC, leaving **0.772/1.220 µC** for any excess charge delivered *after* overdrive and before actual current cessation. Earlier feedthrough is accounted for in the initial step and moves the time of detection; an impulse that crossed overdrive would require separate accounting. This scalar budget is necessary under the lumped assumptions, not sufficient for bank or connector voltage under distributed L, ESR, ESL and control-pin injection.

| Imposed limiter response | 5.6 V stimulus misses / 36 | 6.2 V stimulus misses / 36 | 14 V stimulus misses / 36 |
|---|---:|---:|---:|
| Instantaneous cap (positive control) | 0 | 0 | 0 |
| 50 ns | 0 | 3 | 12 |
| 250 ns | 9 | 12 | 30 |
| No limiting (negative control) | 12 | 15 | 33 |

At 6.2 V, low mode, 5 µF, 10 nF and 0.1 Ω, overdrive occurs at 15.48 ns and the 50 ns limiter gives 3.412872 V at the cutoff endpoint. Solving backward in this fixture gives latency ceilings of 42.29/164.77 ns (low/high); the 14 V stress gives 10.88/23.10 ns at identical C and R. These are fixture boundaries with no spare voltage margin, not component specifications. Prefer a demonstrable bound on delivered charge, including the pre-limit edge, to extrapolating a typical response time.

## Design gate

- **Fixed ballast rejected.** With 6.2 V upstream and 3.09515 V at the bank, initially holding at 400 mA by resistance alone needs ≥7.76 Ω, costing ≥2.41 V at 310 mA. The previous common-path allocation was 35 mΩ total (10.85 mV at 310 mA), not an additional allowance for the conditioner. Allocate actual hot series-drop and port-loss budgets before claiming ±1% at the regulated node or a healthy far-end floor. A real limiting pass device must show a minimum threshold above the 310 mA bounded demand and a maximum/charge response compatible with the bank budget; 400 mA is a model input, not a tolerance envelope. With a 0.4 A cap, the pass-stage dissipation initially screens at about 1.24 W for 6.2 V and 4.36 W for 14 V in low mode. Verify pulse/repetitive SOA and sustained loss if the cutoff never opens.
- **No credit for the prior TPS25947 lead here.** TI specifies 0.5 A minimum adjustable setting, 400 µs typical active-limit settling and 500 ns typical fast-trip response under a separate high-overcurrent test (§§1, 6.6). Neither is a specified sub-50 ns bank charge limit at 3/4.5 V. This rejects applying that part to this boundary, not its use elsewhere. No part is advanced to KiCad on the strength of the ideal control.
- **Next decision:** bound the largest credible upstream crest independently, then compare a genuinely fast local clamp/conditioner (including pulse SOA, actual series loss and measured-or-guaranteed charge) against a mode-specific, independently bounded intermediate rail. If no defensible series element meets both drop and charge, do not repeat timing-only substitutions. Individual port limit and command qualification can proceed independently; none of those five branches has a qualified feed. Recheck matched closure and reverse collapse under the chosen topology before wiring BANK.

## Reproduction and checked state

[Deck](output_conditioner.cir) · [Runner](output_conditioner.py) · [432 results](output-conditioner-results.csv). Run `python3 -B output_conditioner.py --ngspice /path/to/ngspice > /tmp/output-conditioner.csv` with ngspice 44.2. The runner compares each simulated endpoint with an independent exponential pre-limit / constant-current post-limit calculation. Replay was byte-identical; `--fine` (0.125 instead of 0.25 ns maximum internal step) changed the endpoint by at most 1 µV and preserved all 432 classifications. The reported conductive peak and initial feedthrough charge are calculated from the fixture, not sampled hardware values.

Fresh KiCad 10.0.8 root ERC found zero errors or warnings; the existing root audit checked 72 nets, separate undriven RUN1–5 and unchanged positive gaps against D. The extracted CLI still logs a missing global API schema separately. Zero of five ports powered; no schematic substitution, board, factory files or physical tests. P1 remains separate.

Source: [TI TPS25947 data sheet](https://www.ti.com/lit/ds/symlink/tps25947.pdf), checked local PDF SHA-256 `8f96de389903091650d4f462dcfad3210071c3ae7093623a7978f34baf8a65b4`.
