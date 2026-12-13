# M3 G | Passive fault-line supervision

**NOT FOR FABRICATION OR ENERGIZATION.** The integrated [Flag child](Flag.kicad_sch) documents one independent passive supervision network per port. Each MAX4995B pin 2 now has a 10 kΩ switch-end termination (R831–835 on [Ports](Ports.kicad_sch)); R841–845 are 10 kΩ pull-ups to five separate excitation boundaries XE1–5, and XF1–5 are receiver boundaries on the FLAG lines. XE and XF are unconnected virtual markers. There is no physical excitation, receiver, diagnostic sequencer or connection to RUN. There are five drawn branches and zero powered branches.

## Proposed line check

Before ARM and with all RUN outputs off, first verify all five FLAG nodes low with all excitation outputs high impedance. Then excite one line at a time and observe **all five** lines in each phase: only the excited line may be in its healthy window; the others must remain in their low windows. This tests each pair in both directions. In service, restore all excitation and treat any out-of-window observation as fault or invalid, not as a healthy high. Do not mask active fault observation with an online diagnostic unless an independent monitor covers the blind interval. This proposal is not implemented in the admission RTL.

| State at the receiver | Modeled apparent voltage | Decision |
|---|---:|---|
| Intact, FLAG deasserted, excitation on | 1.5608–1.7398 V | Healthy ON window 1.45–1.85 V |
| Intact, excitation high-Z | −0.0755 to +0.0755 V | Expected OFF window −0.10 to +0.15 V |
| Excited, open line between receiver/termination, or open termination | 3.1787–3.4213 V | Reject |
| Excited, asserted FLAG or hard short to return | −0.025 to +0.425 V | Reject |
| Excited, hard short to a stiff valid BANK (either setting) | 2.875–4.645 V | Reject if the receiver survives and reports overrange |
| 10 kΩ bridge, adjacent phases with one side driven and other high-Z | Driven 1.2325–1.4083 V; other 0.5757–0.7452 V | Both fail their respective windows |

[Corner model](flag_budget.py) uses 10 kΩ ±1% **total** per resistor, excitation at the XE node 3.3 V ±2% under load, combined ±3 µA FLAG/receiver leakage, another ±2 µA on the disconnected driver, and ±25 mV input-referred decision error. Negative readings are apparent values, not permission to violate input pin limits. Switch Rev 2 lists FLAG low ≤0.4 V at 1 mA and off leakage ≤1 µA at VIN = VFLAG = 5.5 V.[1] Using these in this screen is conditional: verify low and leakage at actual excitation, load and both BANK voltages, including UVLO and disabled state. Excitation may exceed BANK; FLAG absolute maximum is not a powered-off or injection guarantee. Keep excitation off until supervised biases are valid. A rail or return fault can imitate healthy analog levels; use an independent default-off bias/mode veto, enforce receiver survival on BANK shorts, and reject stale/invalid samples before enabling anything.

The worst ground-short excitation is 0.340 mA per line before receiver currents. Five intact, excited lines demand up to 0.858 mA from the excitation supply, excluding active stages. Budget conversion losses before referring this to BANK; do not silently add an equal BANK current for a separate source. A provisional 200 pF lumped capacitance and 10.1 kΩ give 9.30 µs to 1% in a one-pole model. Five walking phases at 50 µs each allocate 250 µs for passive settling alone. ADC acquisition and driver/reference settling, digital capture, sampling age and clock-domain crossing are outside that result. The settling allocation does not increase the [existing 2.81 ms admission timing reserve](admission.md) during normal always-excited operation.

## Rejection limits

- Equal always-on excitation masks a symmetric hard interline short. The walking check rejects the modeled 0.1 Ω, 1 kΩ and 10 kΩ pairs; a 100 kΩ link is not guaranteed rejected, and 1 MΩ aliases healthy in this model. An open between the switch die/lead and the end termination also aliases healthy, as does a deasserted or internally failed FLAG sink. Put termination at the device pad, but do not claim independent protection. An open receiver input is outside this passive line model; prove the actual receiver does not accept a disconnected sample path.
- The switch datasheet lists a **650 mV typical** VIN−VOUT FLAG assertion drop at 3.3 V while limiting; it is not a guaranteed threshold.[1] A 4.61015 V BANK with 4.55 V OUT has only 60.15 mV drop. Do not infer this overload will be reported within the admission window (or at all) from the blanking specification. Also do not infer a flag for sub-blanking overloads. Before relying on admission to identify a near-match overload, qualify independent current observation or a different switch with specified detection at both operating points and the required small drop. This is separate from checking the wire and from limiting short energy.

## Verification

```sh
git show 0239c2a:hardware/m3/review/net.xml > "$TMPDIR/m3-f.xml"
kicad-cli sch erc --exit-code-violations -o "$TMPDIR/m3-g.rpt" m3.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$TMPDIR/m3-g.xml" m3.kicad_sch
python3 -B check_flag_net.py "$TMPDIR/m3-g.xml" --baseline "$TMPDIR/m3-f.xml"
python3 -B flag_budget.py
```

Run from this directory. KiCad 10.0.8 reported zero ERC violations. The extracted runtime separately reported a missing global API schema. The [netlist audit](check_flag_net.py) verifies all 83 nets against F, including that the RUN commands and both positive feeds remain open. The published netlist shortens only the design source path to `m3.kicad_sch`. See [model output](flag-results.txt). No powered test, part qualification, PCB or release.

## Sources

[1] Maxim 19-4363 Rev 2 MAX4995 family datasheet, mirrored by Octopart: https://datasheet.octopart.com/MAX4995AATA%2B-Maxim-Integrated-datasheet-13725938.pdf (pp. 2–3 electrical characteristics, p. 7 pin description).
