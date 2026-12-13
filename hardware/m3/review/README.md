# M3 H | Secondary schematic review — production blocked

**NOT FOR FABRICATION OR ENERGIZATION.** [Project](m3.kicad_pro) · [Root](m3.kicad_sch) · [Monitor](Monitor.kicad_sch) · [PDF](m3.pdf) · [Netlist](net.xml) · [ERC](erc.rpt)

**Release decision:** [Primary and fit](m3primary.md) · [Buck](buck.md) · [Five ports](ports.md) · [Matched closure (D)](startup.md) · [Staged startup and reverse-path decision (E)](staged.md). All five branches are drawn, none is powered. The root joins the sense, logic and return nets. CUT12 and DRV12 have no source. BUCK_OUT → PRE and SW_OUT → BANK are intentionally open. XR13 is the BANK witness; XR14–18 are five independent, undriven RUN inputs. Do not connect these gaps.

**Combined screen:** the proposed buck misses the low-mode monitor boundary by 12.89 mV. With the provisional 350 mΩ port resistance rather than 135 mΩ, subtract another 10.75 mV from the isolated buck study's healthy minima: 2.92444 / 4.39895 V before dynamics. The nominal 70 mA limit is conditional at 3.3 V. Post-closure staged loading reduces the ideal current peak but cannot rescue excessive source impedance or a failed enable. Matched closure provides no reverse isolation during a hard PRE collapse. No complete source-to-load simulation is claimed.

![Root](svg/m3.svg)
![Monitor](svg/m3-Monitor.svg)

![Fault memory](svg/m3-Lock.svg)

![Guard](svg/m3-Guard.svg)
![Buck](svg/m3-Buck.svg)
![Ports](svg/m3-Ports.svg)
![Passive admission sense taps](svg/m3-Ports-Sense.svg)
![Passive FLAG supervision](svg/m3-Ports-Flag.svg)
![Series current-observation interfaces](svg/m3-Ports-Current.svg)

KiCad 10.0.8 root export: 0 ERC errors and warnings; [88 nets checked](check_current_net.py) against G (`ae40f97`). The [Current child](current.md) adds five 0.10 Ω shunts between the local switch bypasses and the connectors, with open Kelvin receiver boundaries. Under the modeled allocations, 50 mA healthy and 60 mA measured overload are separable even if FLAG is silent; keep the ~5.1 mV added full-load drop in the rail budget. [Voltage taps](sense.md) remain connector-side and [FLAG networks](flag.md) unchanged. No receiver wired to admission, no qualified mains source, mode interlock, hardware sequencer or complete feed. No PCB or factory files.

## Admission policy and alternative power-path screens

[Five-port admission controller](admission.md): editable RTL implements default-off, one-at-a-time admission with voltage checks, delayed fault observation, selective branch removal and deliberate rearm. The digital testbench exercises all five fault positions during startup and after admission. The modeled FLAG signal is not hardware-qualified: near-match limiting may not assert it. Active telemetry, bias and output gates remain open; RUN1–5 are undriven.

[Current-conditioned higher rail and local-capacitor weld](conditioned_weld.md): a local capacitor after the conditioner bypasses its forward limit during a final-pass short. With 4.7 µF effective, 7/24 modeled cases miss the provisional output ceiling at 250 ns after overdrive; 0.47 µF sensitivity is not a qualified regulator bypass. No new candidate wired into the KiCad hierarchy. Keep the revision E feeds open.

[Downstream current conditioning](output_conditioner.md) moves the candidate limiter after the regulator storage. The instantaneous 400 mA control passes all modeled points; 50 ns already misses 3/36 at a 6.2 V weld stimulus. The screen derives a bank charge budget and rejects a fixed ballast or the prior TPS25947 lead for this role. No new part or feed is qualified.

[Mode-bounded intermediate rail](bounded_rail.md): the low-mode DC window leaves 164.57 mV for guaranteed final-stage accuracy headroom under the stated tolerance and excursion assumptions. A forced final-stage weld misses the provisional voltage ceiling in 8 of 36 passive RLC cases, and neither screened LDO closes the gate. No alternate feed connected.

## Guard and bias

[Guard](Guard.kicad_sch) connects PERMIT to U502 IN+ and the detector to Q501 drain. IN− (BLOCK) is pulled high to DRV12, **not** to logic power. A future independent inhibit must tolerate that domain and keep the path off through bias loss. Do not bridge the open power interfaces. The UCC27517DBVR drives both gates relative to secondary ground, not relative to their moving common source. TI lists 23 ns maximum IN+ delay at 12 V with 1.8 nF; do not extend that test to this pair.[5]

Q501/Q502 CSD17577Q3A: top view S1–3, G4, D5–8, exposed drain. Off-state body diodes point from common source to each drain; enhanced channels conduct both ways. At 10.5 V drive supply, 0.2 V assumed loss and 4.61015 V source, VGS is 5.69 V. Twice 6.4 mΩ at the 4.5 V, 10 A, 25 °C test point gives 12.8 mΩ; doubling for sensitivity leaves 9.4 mΩ of 35 mΩ for everything else. Not a hot guarantee. Ratings 30 V VDS, ±20 V VGS: a stiff 14 V step into a lossless LC from zero can approach 28 V even before ringing. No avalanche, backfeed or hot SOA credit.[6]

Illustrative only: reserve 30 ns of 179.4 ns for the driver. To remove two 35 nC charges in 149.4 ns needs 0.469 A average total. The charge is a 10 V data-sheet point, not a bound at 13.3 V. Gate resistors, the Miller plateau, differential source movement and the driver's actual sink waveform govern cessation. No 250 ns claim.[5][6]

U501 TPS70950DBVR uses the plain DBV pinout, not A/B: EN intentionally floating per TI, NC open. At 6 mA assumed AUX load, 13.3 V to 4.9 V gives ~50 mW excluding bias. Require 2.2–47 µF effective total output capacitance and verify ESR and startup. DRV12 is not powered. Check AUX5 injection during collapse, input surge and the complete current budget before enabling.[7]

## Why SW_OUT stays open

Revision D [screens a two-sided match and default-off loads](startup.md). The following transfer and equalization results are historical C counterexamples, not startup behavior of the revised circuit.

The detector watches PRE, which can **fall** while an empty downstream capacitor rings high. In [transfer.cir](transfer.cir), an ideal abrupt connection joins a charged 47 µF reservoir to 5, 12, 13.2 or 26.4 µF through 25 nH and 35/100/220 mΩ with no regulator refill. The last case lumps the switched capacitance into BANK for sensitivity. At 35 mΩ and 5 µF the simulated peaks are 4.105 and 6.115 V for low and high mode; two of 24 cases exceed the dummy ceilings even before ringing reserve. This is a counterexample to assuming safe closure, not measured overshoot. [Results](transfer.txt).

[Equalization study](equalize.cir): a different, stiff source and an ideal 10 mA limited precharger with 1 Ω taper toward 99% of PRE, then forced connection at 7 ms through 36 mΩ and 25 nH. With 1 mA bank draw all eight cases stay below the provisional ceilings. With 9 mA draw **six of eight exceed them**: a timer alone cannot qualify closure. [Results](equalize.txt). Run `ngspice -n -b transfer.cir` and `ngspice -n -b equalize.cir` (44.2); compare CASE lines. The 10 ns maximum step corrects two false crossings at 26.4 µF and 9 mA: 3.38074 / 5.05295 V. A damped series RLC calculation with constant draw, recorded initial voltage and zero initial loop current sampled every 1 ns over 5 µs agrees within 0.1 mV for all 16 voltage peaks. This checks closure only. Even below the ceilings the ideal model reaches 70 A briefly; this is not a hardware current prediction.

Require verified bank voltage tracking, bounded charging and independent interruption. A candidate precharge path must not bypass shutdown, including a failed switch. Keep loads disabled until ready; check actual bank capacitance, reverse collapse, hot-plug and fault recovery. Neither deck is a FET model. Precharge and voltage matching are **not implemented**.

## Fault memory

[Lock sheet](Lock.kicad_sch): OV_REQ and INHIBIT feed U401 NOR. Either high pulls CLEAR_N low. U402 has D and PRE_N tied high. True Q (5), not inverted Q (3), is PERMIT. The detector and memory share AUX5 and SEC_RET. A fresh ARM rising edge is required after clear releases. R401/R404 request shutdown on open inputs; R402/R403 bias ARM and PERMIT low. These defaults assume valid logic power; the memory is volatile. There is deliberately no ARM source.[3][4]

At 5 V, use 4.5 ns NOR and 6.1 ns asynchronous clear propagation for the timing screen (through 125 °C, data sheet switching test conditions). CLR low minimum 2 ns, inactive at least 1 ns before clock; require clean actively driven edges, no direct button or RC clock. Check input slew, comparator loading including R404 and minimum fault pulse at the actual pins.[3][4] The 10.6 ns sum is only the logic allocation. Reserving 60 ns for detection after overdrive leaves 179.4 ns of the 250 ns target for remaining delay including true interruption. Neither allocation is an end-to-end guarantee. Require independent hardware disable through power ramp/loss and until bias, mode and rail have settled; no blind ARM after brownout.

Run `iverilog -g2012 -o lock.vvp lock.sv test_lock.sv && vvp lock.vvp` in a scratch copy. Icarus 12: 19 settled checks plus asynchronous deadline passed. [Timing model](lock.sv) and [testbench](test_lock.sv) assume clean inputs; no metastability, supply ramp, loss of state or physical gate load modeled. The 6.1 ns output delay applies to both clock and clear transitions in this model. Inertial delays can filter short pulses; the model cannot guarantee their capture. The separate A ramp study below does **not** contain the B memory.

## Detector allocation

TLV3201AIDBVR, 5 V, active high. Its 4 mV full-temperature offset limit at mid-supply and 1.2 mV typical hysteresis are not a bound for an arbitrary ramp. The 20 mV overdrive / 15 pF test is not a switch-off guarantee.[1] REF5025IDGKR provides 2.5 V nominal, high grade ±0.05% initial. Require 1–50 µF effective output capacitance and ESR ≤1.5 Ω; verify DC bias, stability and startup.[2]

Model combined input error ±12 mV (5 mV reference allowance, 4 mV offset, 3 mV remaining for hysteresis and other error), ±50 nA sense leakage, resistors ±0.2% total and 0–1 Ω bridge. These are conditional allocations. PRE threshold = (2.5 ± 0.012) × (1 + R301 / Rbottom) ± 50 nA × R301. Rbottom is R302 alone or in parallel with R303 plus bridge. Use opposite resistor corners.

- Open: 3.134645–3.170391 V vs 3.09515 V normal maximum. Latest with 20 mV overdrive: 3.195631 V.
- Bridged: 4.704109–4.768108 V vs 4.61015 V normal maximum. Latest with overdrive: 4.806070 V.

The lower bounds must cover release too before enabling. No auto-rearm. Check reference settling and default-off behavior with loss of AUX5. Input clamps can inject current back into AUX5; the comparator input current limit is 10 mA, not permission to back-power the rail.[1] No protection credited after trip without a separate clamp and bias survival check.

## Revision A timing study (unchanged)

Run `ngspice -n -b ramp.cir` (44.2); compare CASE lines to [cases.txt](cases.txt). [Deck](ramp.cir) includes 12 pF sense allocation, latest resistor corner, 50 nA and 2.532 V decision level. Delay starts **after** that crossing and includes comparator, latch, driver and actual current cessation. Mode 0/1 = low/high. Stiff 14 V, 0.6 A initial coil, 5 µF bank, no load. Starting voltages are shared stress points, not high-mode steady operation. The zero-start case deliberately forces an already conducting guard, not a normal startup sequence.

Across 24 cases per delay, peak plus 30 mV exceeded the provisional 3.4/5.1 V dummy ceilings in 0 at 250 ns, 3 at 500 ns and 24 at 3 µs. All three 500 ns misses start at zero. **Do not rely on 500 ns alone.** Keep the guard off until PRE is inside a qualified mode window and reject rapid crossings. The simulated switch is not latched: it can close again when the comparator deasserts. Recheck brownout and reclosure separately; the product must hold the fault until deliberate reset. Target 250 ns after overdrive for further evaluation, not a proven hardware capability.

The large simulated coil currents expose the limits of an ideal fixed inductor and stiff source, not a prediction of obtainable current. No transistor, core saturation, gate feedthrough, cable ringing, source clamp, real bias or load model. The output may remain charged. No physical tests run.

## Sources

[1] https://www.ti.com/lit/ds/symlink/tlv3201.pdf

[2] https://www.ti.com/lit/ds/symlink/ref50.pdf

[3] https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf

[4] https://www.ti.com/lit/ds/symlink/sn74lvc1g02.pdf

[5] https://www.ti.com/lit/ds/symlink/ucc27517.pdf

[6] https://www.ti.com/lit/ds/symlink/csd17577q3a.pdf

[7] https://www.ti.com/lit/ds/symlink/tps709.pdf
