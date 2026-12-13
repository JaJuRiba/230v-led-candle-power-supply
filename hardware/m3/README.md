# M3 | One voltage regulator, five current limits

[Revision H: secondary circuit review](review/README.md) · [Schematic PDF](review/m3.pdf) · [Matched closure](review/startup.md) · [Port staging and reverse-path decision](review/staged.md) · [Passive admission sense taps](review/sense.md) · [Passive FLAG supervision](review/flag.md) · [Branch current-observation interfaces](review/current.md)

[Simulation results and circuit budgets](simulation.md) · [Five-port model](ports.cir) · [Buck weld fault model](weld.cir) · [Alternative higher-rail weld screen](review/conditioned_weld.md)

**Offline secondary design. NOT FOR FABRICATION OR ENERGIZATION.** No external module substituted. P1 remains DC-only. No branch or primary connection released.

```mermaid
flowchart LR
 A[230 VAC 50 Hz] --> B[Custom isolated flyback]
 B -. unqualified 12 V .-> C[Raw disconnect]
 C --> D[Selectable synchronous buck]
 D --> E[LC reservoir]
 E --> F[Normally off bilateral disconnect]
 E --> G[Separate reference + fast OV latch]
 G --> F
 F --> H[Five parallel current limiters]
 H --> I[Cell-free candles]
```

This is the target architecture, not a wiring diagram. Retain one secured, unpowered 3.0/4.5 V choice for all five 50 mA ports. Use independent coding for feedback and protection; disagreement must inhibit startup. Wrong matching high keys still require mechanical load keying. A shared trip intentionally darkens all ports; an individual load short should not. Require a deliberate reset after a common fault.

**Delete the 6 V rail and all five series voltage regulators.** Unlike two cascaded LDOs, a buck has a storage inductor even when its high-side transistor shorts. Use that time to isolate the load after the reservoir, not to stop the failed switch by EN. Do not rely on the raw current limit during discharge of its local bypass. Sense before the disconnect. Keep feedback there too so opening the guard cannot command maximum duty. No direct bypass across the guard. Use an independently supplied, default-off actuator. The downstream stored charge remains after opening.

**Primary boundary.** Retain [TI PMP20634 Rev C](https://www.ti.com/tool/PMP20634) only as 12 V reference evidence. The 207–253 VAC normal envelope excludes a copied 250 VAC fuse. No credit for OVC III from an OVC II transformer statement. Need exact insulation coordination and fault interruption, surge and thermal verification, available approved magnetics, and review of the upstream relay rating. Require a controlled 10.7–13.3 V loaded rail after ready, including ripple; 14 V is a fault study point, not a maximum. Retain floating secondary and reinforced separation objective. No primary PCB until qualified review. KAISER 1555-05 fit with wiring, Shelly and barriers is unproven.
