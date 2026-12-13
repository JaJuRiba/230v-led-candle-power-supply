# M3 H | Independent branch-current observation interface

**NOT FOR FABRICATION OR ENERGIZATION.** The editable [Current child](Current.kicad_sch) adds five series 0.10 Ω shunt candidates (R851–855) after the port switch and its local bypass. SWi joins switch pins 7/8 and local C61i. OUTi joins the connector and its existing passive voltage tap. XP1–5 and XN1–5 mark the positive and negative Kelvin pickoffs; they are virtual and have no receiver. The five return pins remain on SEC_RET. Both positive feed gaps and all five RUN commands remain open.

## Why measure current here

The overload indication must not depend on VIN−VOUT across the MAX4995B. A 65 mA plateau into 70 Ω gives 4.55 V at the connector, with only 53.59–53.72 mV across the switch at a 4.61015 V BANK after accounting for shunt drop (neglecting the tap current in this example). The connector voltage can still look healthy and FLAG need not assert. This interface senses connector feed plus the voltage-tap current, not pre-shunt charging current. It does not replace FLAG supervision, independent OV interruption, or a switch with a qualified current limit. A short at SWi bypasses current observation. The charged local bypass can discharge through the shunt into a connector short without passing through the switch; its stored energy allocation is up to 28.1 µJ before wiring and other storage. The 0.10 Ω shunt is not a pulse limiter. Size and qualify it against the actual discharge and excess-current waveforms, not only steady loss.

## Conditional DC screen (both modes)

Lead only: INA190A3IDCKR, 100 V/V, DCK/SC70-6: REF=1, GND=2, VS=3, IN+=4, IN−=5, OUT=6. TI specifies the gain-error range with output between 0.1 V and VS−0.1 V and gives ±0.3% gain error and up to 7 ppm/°C gain drift.[1] Allocate an independent regulated 3.3 V supply and buffered 0.500 V REF, ±0.4% total gain error and ±40 µV additive input error. The latter is a design allocation including offset, drift, supply and common-mode change, copper and dynamic residual at the sample, not a datasheet guarantee at these biases. Allocate another ±10 mV at the decision for reference, receiver, noise and return errors together. Shunt tolerance ±1% **total** includes temperature and drift; no exact shunt package or MPN is selected. Route Kelvin traces at each pad; separate load and sense returns, and recalculate using the selected parts and acquisition circuit.

[Netlist-driven corners](current_budget.py) give 0.981501–1.023571 V at 50 mA load plus 0.25 mA allocated for its tap, and 1.077640–1.122440 V at 60 mA measured total. With a 1.050 V decision, margins are 26.43 and 27.64 mV. A continuous 65 mA condition is detectable *under these allocations* without a FLAG. At 55 mA corners straddle the decision. False rejection is possible with ±50 mV receiver error. The screen does not establish that the switch actually limits between 60 and 80 mA.

The shunt costs at most 5.075 mV at 50.25 mA and 8.080 mV at 80 mA. Applying **only** that new drop to G's single-fault far-end numbers with reserve (2.89741 / 4.38241 V) leaves 2.89233 / 4.37733 V, before other standing-current revisions or cable changes. This is not a new supply guarantee. At 80 mA only 0.646 mW is dissipated steadily in the shunt, not a pulse rating. Do not feed the observation circuitry from a per-port OUT. Budget its actual supply and REF/ADC loads before crediting any remaining current margin.

## Acquisition and faults still open

- TI lists 30 µs settling for a current step to within 1% in its electrical table **as typical**, not a maximum for this input transition or the installed ADC network.[1] Model allocation: 0.250 ms analog/decision settling plus two observation ticks at 980 Hz gives 2.291 ms for a *continuous* overload once established. This leaves 25.160 ms of the fastest 28-tick admission dwell for the latest plateau onset if observation starts no later than that boundary. It is not a maximum fault-energy cutoff and is independent of the FLAG timing budget. The [admission RTL](admission.md#current-receiver-contract--not-wired) now consumes fresh, valid current frames before and after admission; a fault arriving late in the dwell may be acted on only after admission. Pulses between samples may still be missed. No receiver is wired. Do not add a blanket blind period; qualify startup excursions and implement appropriate pulse capture.
- An open shunt can leave the switch-side bypass charged while OUT is dead; a shunt short or a shorted sense pair can report near-zero current under load. A simple forward threshold cannot detect reverse current or swapped leads. Before relying on the receiver, demonstrate bias/rail validity, a known stimulus or other diagnostic for each sense path, and fail closed on invalid, stale or open readings. Verify common-mode transients, REF/OUT injection during bias collapse, and external prebias on both shunt sides, including unequal pin voltages. Absolute maximum ratings do not prove powered-off behavior or functional recovery.[1] Do not wire the amplifier, bias or actuator until these interfaces are closed.

## Verification

From this directory:

```sh
git show ae40f97:hardware/m3/review/net.xml > "$TMPDIR/m3-g.xml"
kicad-cli sch erc --exit-code-violations -o "$TMPDIR/m3-h.rpt" m3.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$TMPDIR/m3-h.xml" m3.kicad_sch
python3 -B check_current_net.py "$TMPDIR/m3-h.xml" --baseline "$TMPDIR/m3-g.xml"
python3 -B current_budget.py "$TMPDIR/m3-h.xml"
```

KiCad 10.0.8 reported zero ERC violations. The extracted runtime separately reported a missing global API schema. The [root audit](check_current_net.py) compares all 88 nets, verifies cap and connector placement on opposite sides, and rejects 11 deliberately invalid maps. The published netlist shortens only the design source path to `m3.kicad_sch`. See [corner results](current-results.txt). No powered test, sourcing release, PCB or ordering release.

## Sources

[1] https://www.ti.com/lit/ds/symlink/ina190.pdf — TI INA190 datasheet, SBOS863D, §§5, 6.1 and 6.5.
