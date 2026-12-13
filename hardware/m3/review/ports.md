# M3 | Five latch-off ports — conditional dummy-load study

**NOT FOR FABRICATION OR ENERGIZATION.** No source or mains connection. One shared guarded rail, not five regulators. No guaranteed 60–80 mA solution established at both operating voltages. The design intent is 50 mA continuous per port, 250 mA total (0.75 / 1.125 W nominal delivered before loss). No batteries, candles or externally driven outputs.

## Interface and pin audit

In project `m3`, use sheet `Ports` (`Ports.kicad_sch`), sheet symbol UUID `6505ab1e-7430-44d0-8099-2fd3ecae06b0` under `2342916e-7009-576a-9c8e-0ad31bd841e5`. Register `M3Ports` as `${KIPRJMOD}/M3Ports.kicad_sym`. Seven passive sheet pins: `BANK` (future post-disconnect positive, **leave open at XR13**, never PRE or AUX5), `SEC_RET` (floating common secondary return), and `RUN1`–`RUN5` (**undriven at XR14–18**). No protection bypass. Revision E splits D's common command to support [staged load admission](staged.md). No implemented ready sequencer, flag telemetry or per-port reset. ON toggling and bank brownouts can clear faults. Parent must prevent unsafe restart.

For i = 1…5, U601–605 are **MAX4995BAVB+T**, 10-pin UTQFN, not AUT or ATA. Ordering table and pin descriptions pp. 1, 7–8.[5]

| Pins | Expected connection |
|---|---|
| 1, 10 IN | BANK; C601–605 pin 1, one local bypass per device |
| 3 ON active high | Private ONi, between series R621–625 (1 kΩ from RUNi) and pull-down R631–635 (10 kΩ to SEC_RET) |
| 4 GND | SEC_RET, as are the SETI resistor, pull-down and bypass capacitor pin 2s |
| 5 SETI | private SETi to R601–605 pin 1, 412 kΩ; short quiet trace, no added capacitor, keep total ≤20 pF |
| 7, 8 OUT | both tied to private SWi and C611–615 pin 1; H adds R851–855 in series from SWi to connector OUTi ([Current](current.md)) |
| 2 FLAG active low open drain; 6, 9 NC | pin 2 goes to its own passive [FLAG supervision](flag.md) network in G; 6 and 9 stay individually marked no-connect |
| J601 pairs 1/2, 3/4, 5/6, 7/8, 9/10 | OUT1…5 respectively, followed by SEC_RET on every even pin; not isolated returns |

Connector is a logical harness definition. No footprints or purchase release. Verify keying, contact resistance, package orientation and land pattern before layout. Route separate returns to a low-impedance common point, not through SETI grounds.

## Selection and limits

TI TPS22946 CL low is called 70 mA, but §6.5 gives 60/80/**115** mA at VIN/VOUT 3.3/3.0 V, 70/85/120 at 1.8/1.5 V. Floating can limit at 28 mA at the former point. Inrush has its own 375/435/685 mA row at 3.3/2.3 V. Reject for this allocation.[1]

MAX4995B operates over 1.7–5.5 V and latches off rather than A retry or C sustained limiting. The Rev 3 indexed electrical table agrees with the full Rev 2 copy on the decisive conditions: **VIN 3.3 V, VIN−VOUT 1 V**, product 26138/29042/31946, and RON 130 typ / 350 max mΩ at 3.3 V below limit.[4][5]

With R in kΩ, I in mA = product / (R + 2.48). Budget ±1% **total** including drift, not 1% initial plus unlimited temperature error. Minimum 26138/(412×1.01+2.48) = 62.44; nominal 29042/414.48 = 70.07; maximum 31946/(412×0.99+2.48) = 77.85 mA. The product already includes IC spread. This supports 50 mA only as a design hypothesis: not a guarantee of onset near zero drop, hard-short plateau, or operation at either actual bank voltage. Recheck latest full ordering and limits before selection; no stock or lifecycle claim.

## Replacement for ideal port assumptions

Using M3 `simulation.md` allocations, **assume** 350 mΩ instead of 135 mΩ at both modes until characterized. At 50 mA that is 17.5 mV and 0.875 mW switch loss. Keep 200 mΩ branch loop, 35 mΩ common, 4 mA total overhead. Five times 300 µA = 1.5 mA only at the quoted 3.3 V no-load condition; confirm actual overhead including other circuits.[4]

Healthy far end = 0.99 × (3.015 or 4.515) − 0.035 × Ibank − 0.050 × (0.350 + 0.200), SI units. Last column additionally deducts 50 mV ripple/step reserve.

| Case | Bank | Low DC, V (low/high mode) | Including reserve, V |
|---|---:|---:|---:|
| Five × 50 mA + overhead | 254 mA | 2.94846 / 4.43346 | 2.89846 / 4.38346 |
| Four × 50 + assumed 80 mA fault + overhead | 284 mA | 2.94741 / 4.43241 | 2.89741 / 4.38241 |

This costs another 10.75 mV versus the original DC model. The table predates H's shunts; [subtract up to another 5.075 mV](current.md) at a healthy 50 mA terminal load plus tap. No evidence that the upstream supply maintains these levels. Retain the conditional raw-input screen: (0.284+0.026)×4.61015/(10.5×0.75)+0.008 = 189.5 mA. Not a peak rating.

The B switch limits then opens on sustained overload; blanking 10/16.3/22.6 ms, not instantaneous. Reaction 5 µs typical at 3.3 V and 578 kΩ is **not** a maximum here. Thermal shutdown is not normal control. The reverse-blocking leakage spec after shutdown is not a reverse transient bound.[5]

At assumed 80 mA into a short, normal high envelopes 3.09515/4.61015 V give 248/369 mW, up to 8.34 mJ at high mode for 22.6 ms of flat limiting alone. Steady illustration: 0.369 W × 143.1 °C/W ≈ 53 °C rise on the reference board, not pulse SOA or enclosure proof.[5] Repeated sub-blanking overloads may evade latch-off. Bound initial current, excess charge, capacitor discharge, temperature, common droop and fault recovery separately.

Use ceramic IN and OUT bypasses per pp. 7–8, 11; require ≥1 µF effective each after bias, tolerance, aging and temperature.[5] Provisional 2.2 µF 16 V X7R each, impose ≤2.64 µF each. Thus up to 13.2 µF directly on BANK and another 13.2 µF switched, **not** the weld model’s 5 µF. Re-run disconnect and collapse studies with actual states and parasitics. Up to 28.1 µJ per local output at 4.61015 V can discharge without switch limiting. Count 26.4 µF inside 130 µF, leaving 103.6 µF elsewhere. At 0.20 V/ms this share needs 5.28 mA only if all nodes track; the enable topology alone does not ensure this. At just 10 mA spare, charging 2.64 µF to 4.61015 V takes 1.22 ms ideally; no credit for startup or hot plug without waveforms.

## Verification boundary

Revision E root: KiCad CLI 10.0.8, BANK and RUN1–5 undriven and SEC_RET joined. ERC 0 errors / 0 warnings; SVG and XML exported from the root. The [netlist checker](check_staged_net.py) checks exactly one local resistor and one virtual endpoint per RUN input, with all other revision D net memberships preserved. Duplicate power terminals use passive pins with one driving OUT per switch; ERC does not establish source availability. CLI reported missing API schema at startup. No silicon simulation, PCB or physical qualification.

**NOT RUN** at either voltage: unloaded, one and five regulated 50 mA dummy sinks, cold start, load steps, rotating single fault with four healthy loads, collapse and restart. Nominal resistive equivalents 60 Ω / 90 Ω dissipate 150 / 225 mW at exact setpoints; allow ≥0.5 W derated and use controlled sinks for exact current. Future isolated, energy-bounded evaluation must verify 60–80 mA across voltage/drop/temperature, latch time, peak and integrated excess current, minimum healthy output, resets, source limiting and recovery. Reject if a healthy branch drops out or if the required limits cannot be established.

Source scope: [1] TI SLVS984B; [4] ADI Rev 3 indexed excerpt only (direct PDF fetch failed); [5] Maxim 19-4363 Rev 2 full family datasheet via Octopart, including UTQFN pin table.

## Sources

[1] https://www.ti.com/lit/ds/symlink/tps22946.pdf
[4] https://www.analog.com/media/en/technical-documentation/data-sheets/max4995a-max4995c.pdf
[5] https://datasheet.octopart.com/MAX4995AATA%2B-Maxim-Integrated-datasheet-13725938.pdf
