# M3 D | Default-off ports and matched startup

This is the revision D record. [Revision E](staged.md) replaces the one undriven command with five independent inputs and retains the open power paths; the closure and collapse studies here are unchanged.

**NOT FOR FABRICATION OR ENERGIZATION.** The five ON pull-downs and series resistors are in the editable review schematic; the precharge circuit, comparator, state machine, actuator changes and PORT_RUN driver are **not** implemented. No feed was joined. These are isolated secondary models, not a source-to-load or silicon simulation.

## Port enable interface in the root

XR14 is the undriven PORT_RUN witness. PORT_RUN feeds each ON input through its own 1 kΩ resistor R621–625. R631–635 each pull one ON pin to SEC_RET with 10 kΩ. A local ON node no longer follows BANK, and an open series resistor leaves its ON pulled down. This does not claim single-fault protection against a short, an open pull-down or a stuck-high driver. FLAG remains unwired. ON cycling can clear a latch-off, so a failed start or common fault must latch out rather than periodically re-enable ports.[1]

ADI gives VIH ≥1.6 V, VIL ≤0.4 V and ±1 µA input leakage at VON = GND or VIN under the table conditions.[1] With 1% pull-down and a provisional 1 µA injection allocation per ON within the operating range, even if all five currents have the same sign and the driver is open, each node rises to at most 10.1 mV in the equal-loading worst case. This is a static screen, not proof below minimum VIN, at intermediate ON voltage, or during ramp/EMI. A future 3.0 V minimum command would yield about 2.72 V at ON and draw about 1.4 mA total, but a fixed logic-high source is **not** accepted: it may remain powered when BANK collapses. Require a BANK-referenced high path with cross-domain control (no back-power into ON or BANK), an actively checked off state through brownout, and a fresh deliberate rearm. Neither a BANK tie nor a direct AUX5 drive is acceptable.

## Startup handoff: conditions, not scheduled closure

1. With ports off and both power paths blocked, qualify bias, independent mode agreement and PRE in a valid mode window. No release from a floating input, bias ramp or voltage crossing alone.
2. Conditional model: 470 Ω feed from PRE to BANK through a separately interrupted, unilateral precharge path. At 4.61015 V and −1% R, initial current is 9.91 mA. The path must also fail off and must not defeat the guard after either a common fault or a single precharge switch short; no circuit meets that requirement here. A diode's ordinary forward drop would prevent the required matching; no zero-drop physical component is implied.
3. For the stiff-source screen, require true |PRE−BANK| ≤15 mV continuously for 100 µs, allowing no more than 20 mV actual mismatch at closure (5 mV provisional total for error and drift to closure, not verified). A 60 ms timeout **rejects** a start; it does not close the guard. Match is necessary, not sufficient: hold ports off until actual closure and healthy post-closure BANK are independently established. Keep OV interruption independent of match; block rearm on loss of bias or mode agreement, and isolate reverse current without trusting firmware or a forward-OV detector.

Precharge math: equilibrium `PRE − R × Ioff`, and the approach has time constant `R × Cbank`. With 5–13.2 µF direct, 0 or 25 µA constant draw reached the window in 12.62–45.11 ms including dwell; 50, 100 and 1000 µA did not reach 15 mV. With +1% R the theoretical leakage limit is 31.60 µA, leaving only 6.60 µA after five illustrative 5 µA shutdown loads. The underlying data-sheet point is at VIN = 5.5 V and VOUT = 0, not a complete leakage bound at actual conditions.[1] Comparator dividers, switch leakage and capacitor leakage must fit too. A retained BANK 200 mV above PRE is rejected when there is no verified discharge path. **Early load:** even one 60/90 Ω dummy at 1.7 V needs 28.17/18.82 mA through 350 mΩ versus 2.97/6.19 mA available. The deficit exists before charging its output capacitor. This forced early-enable control cannot hold up the rail; actual chatter and start threshold are not modeled.

## Measured in the models only

[Runner](startup.py) · [Results CSV](startup-results.csv) · [Closure](startup_close.cir) · [Loading](startup_load.cir) · [Collapse](startup_reverse.cir).

- **Closure:** 47 µF PRE reservoir, 50 mΩ source feed, 5 or 13.2 µF direct BANK, 15/35/220 mΩ and 10/25/100 nH loop, ideal switch. Both polarities matter. With ±25 mV mismatch, 4 of 72 cases miss the provisional 0.500 A absolute peak allocation (worst 0.580 A); all pass the voltage screen. At ±20 mV, all 72 pass both allocations (worst absolute peak 0.464 A). Worst BANK maxima at ±25 mV are 3.12015/4.63515 V before the separate 30 mV ringing allowance; compare provisional dummy ceilings 3.4/5.1 V. No hardware current or voltage rating is inferred. All 36 forced 7 ms closures with 1 mA precharge draw fail the current allocation, and 11 also miss the voltage screen. Worst BANK values 3.733/5.484 V, forward peaks 30.6/42.0 A. These are abrupt ideal-switch counterexamples, not obtainable silicon currents.
- **Simultaneous loading after closure:** 13.2 µF directly on BANK and another 13.2 µF behind the five modeled limiters, with 60/90 Ω dummies, 80 mA per branch modeled plateau, and an assumed stiff source behind 50/200 mΩ. Abrupt enable draws up to 0.400 A in branches and 0.422 A in the common loop. Minimum BANK across the two source impedances is 3.001/4.516 V at the upper PRE endpoints, before harness loss and tolerance. Even a hypothetical 500 µs current-limit ramp still reaches about 0.400 A in high mode. The ON pin is logic, not an analog slew input. Next compare staggered enables against real source transient margin and branch turn-on behavior; do not schedule the other ports from a timer alone after a failed enable. The current-limit hypothesis does not establish 60–80 mA across both modes or latch selectivity.
- **Collapse:** unloaded direct BANK initially charged, PRE forced down in 100 ns while the bilateral pair remains conducting. The observation window starts when PRE first falls. The table shows maxima across 5/13.2 µF, 15/35 mΩ and 10/25/100 nH. Reverse charge is the integral of the reverse component only, not a post-opening leakage spec. No switched output stores, FET SOA, bias decay, diode or gate dynamics, clamp or post-opening transient are modeled. Even 50 ns gives ampere-scale backfeed. This rules out *assuming* the forward fault timing solves reverse isolation; a real signed source, slew, absorbable charge and current envelope is needed, or an independently reverse-blocking/current-conditioned path. Do not select a shorter delay from these artificial current magnitudes.

| Observation window | Low peak / reverse charge | High peak / reverse charge |
|---|---:|---:|
| 50 ns | 3.77 A / 0.063 µC | 5.61 A / 0.094 µC |
| 250 ns | 50.54 A / 5.56 µC | 75.28 A / 8.28 µC |
| 1 µs | 77.69 A / 53.71 µC | 115.71 A / 80.00 µC |

## Reproduction and gate

From this directory, `python3 startup.py > /path/to/scratch/results.csv` (ngspice 44.2; select an extracted binary with `--ngspice`). 288 rows: 24 analytical precharge classifications, 180 closure, 72 collapse and 12 load transients. An identical rerun was byte-for-byte; `--fine` halves internal max step and preserved all classifications with ≤10 µV, ≤0.12 mA and ≤0.00002 µC observed numerical differences (rounded). The collapse deck forces a sampling breakpoint at the interval end and includes the interpolated endpoint in its peak; otherwise a monotonic current crest can be missed. These checks cover numerical repeatability only. The precharge analytical model and the transient decks are separate fixtures.

`python3 check_startup_net.py net.xml --baseline /path/to/revision-C-net.xml` checks the fresh exported root against the previous pin map. Root ERC: zero errors and warnings, with a separate relocated CLI resource-path diagnostic. The checker rejected an ON-to-BANK reconnection and a SW_OUT-to-BANK bridge. KiCad passive pins and ERC do not establish drive, default behavior or protection.

**Next offline decision:** screen a reverse-current-bounded actuator/current-conditioned path against the 35 mΩ common-drop budget and forward interruption target before drawing and joining any precharge path. Do not spend another iteration solely tightening the match threshold. Independently fix the buck/monitor DC conflict and qualify port limits before relying on start or fault selectivity. Primary insulation, wired fit with separate Shelly, layout, physical safety/thermal/fault/EMC and manufacturing validation remain open. No measurements or energization were performed.

## Sources

[1] https://www.analog.com/media/en/technical-documentation/data-sheets/max4995a-max4995c.pdf — ADI MAX4995A/AF/AL/B/C data sheet, Rev 3 (indexed electrical characteristics)
