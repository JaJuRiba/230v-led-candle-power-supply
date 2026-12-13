# M3 F | Passive admission voltage taps

**NOT FOR FABRICATION OR ENERGIZATION.** The editable [Sense child](Sense.kicad_sch) sits under Ports. BANK and OUT1–5 each feed a 15 kΩ / 6.8 kΩ divider with 1 nF at the tap. All six lower legs return to SEC_RET. TAP0 is BANK and TAP1–5 are the connector-side PCB outputs. XS0–5 are virtual, open receiver boundaries. There is no sampler, FLAG circuit, drive path, precharge or independent cutoff here. BANK is still not fed; RUN1–5 remain undriven.

## Conditional static receiver budget

Use ±1% **total** per resistor (including temperature and drift), ±1 µA tap loading and ±5 mV input-referred decision error (including conversion, reference, offset and return shift). Those are requirements on a future receiver, not specifications of a selected part. For each tap, `Vtap = (Vin × Rbottom − Itap × Rtop × Rbottom) / (Rtop + Rbottom)`. The calculation applies opposite and same-direction resistance corners, both leakage directions and both decision-error signs. It checks PCB voltages, not cable-end voltage.

| Mode | Guaranteed GOOD input allocation | Guaranteed reject at or beyond | Tap decision band | Smallest modeled margin |
|---|---:|---:|---:|---:|
| 3.0 V | 2.90–3.10 V | ≤2.75 V or ≥3.30 V | 0.881–1.000 V | 1.524 mV |
| 4.5 V | 4.37–4.62 V | ≤4.15 V or ≥4.86 V | 1.328–1.478 V | 5.927 mV |

These are provisional admission allocations around the conditional [port budget](ports.md), not updated regulator specs or safe load limits. Behavior between the guaranteed GOOD and reject ranges is not guaranteed. Neither range overrides the independent overvoltage trip. Even an ideal threshold cannot distinguish 4.62 V healthy from 4.80 V reject at the modeled high-mode corners. If actual healthy or reject bounds need to be closer, tighten ratio and receiver errors before changing decisions. Opposite-mode healthy inputs are rejected. A separate DEAD comparison at 78.0 mV guarantees DEAD below or at 0.20 V and not DEAD at or above 0.30 V under these assumptions. With ±10 mV instead of ±5 mV those two corner populations overlap. Do not equate not-GOOD with DEAD.

## Loads, discharge and invalid bias

- At 4.61015 V, all six taps can draw 1.284 mA with a valid receiver. If this load was not included in the original 4 mA standing allocation, the 284 mA one-fault target becomes 285.284 mA before receiver bias, any FLAG excitation and other new loads. This changes neither the unqualified port limit nor the transient envelope.
- The 1 nF tap cap with +20% effective capacitance gives a 26.12 µs first-order 1% settling estimate from a stiff source, excluding sampling pulses, multiplexing and signal settling before the tap. At a port, a lumped first-order discharge estimate from 4.61015 V to 0.20 V is 232.09 ms with 2.64 µF output capacitance, +5 µA output leakage and +1 µA receiver injection. No credit for fixed-delay arming or for discharge of the common BANK without a bound on bank storage. With any sustained external backfeed or higher leakage, the output may never indicate DEAD.
- An illustrative receiver clamped to 0.30 V while unpowered would inject up to 0.247 mA per live tap (1.479 mA over six). A series divider does not guarantee powered-off isolation or valid outputs. An open upper divider leg can read DEAD on a live port. Do not attach a conventional protected ADC and assume its off-state behavior or line integrity. Require a powered-off-safe input and an independent prebias/open-sense diagnostic; veto admission with invalid bias, mode or stale observations.
- An already limited port can fall inside GOOD. FLAG is a separate active-low open-drain input on the existing switch and is still marked NC in the schematic. A plain receiver pull-up makes an open FLAG wire indistinguishable from no fault. Next screen a switch-end signature and receiver window (or an independent current observation), with explicit limits on FLAG leakage, assertion voltage and transport delay at both bank voltages. Require proof that a short or open is not accepted as healthy and that loss of telemetry bias removes permission. Do not use the admission timer as a current or fault-energy limit.

## Reproduction

Run in the review directory. `m3.kicad_sch` is the project root; do not check only the Sense child.

```sh
git show 2c1bca5:hardware/m3/review/net.xml > "$TMPDIR/m3-e.xml"
kicad-cli sch erc --exit-code-violations -o "$TMPDIR/m3-f.rpt" m3.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$TMPDIR/m3-f.xml" m3.kicad_sch
python3 -B check_sense_net.py "$TMPDIR/m3-f.xml" --baseline "$TMPDIR/m3-e.xml"
python3 -B sense_budget.py
```

KiCad 10.0.8: zero ERC violations; the audit verifies all 78 nets, all original components and values, and exactly the six added passive paths and virtual receivers. Negative controls reject bridged ports, a TAP-to-RUN bridge, and both bridged positive handoffs. The published netlist shortens only the design source path to `m3.kicad_sch`. The extracted CLI separately reported a missing global API schema. No analog receiver, fault input, qualified common source, physical test or production release.
