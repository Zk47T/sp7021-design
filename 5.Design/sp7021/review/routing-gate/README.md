# Pre-routing engineering gate — HOLD

Reviewed against placement milestone `bb47ea7`. Native board SHA256:
`55ef4d5a173ade751c8ede1295d9216cba569cc8caea9f7b97f25c9f98cf43d6`.

The owner authorized routing only after schematic and placement are genuinely ready.
That condition is **not met**. No copper was added. The earlier placement pass means
no detected placement collisions or schematic mismatches; it is not circuit signoff.
This review identifies blockers, not a completed exhaustive qualification.

## Fresh checks

- KiCad ERC: zero violations under the existing project settings (previously
  documented ignored ERC categories were not changed).
- Native PCB DRC: zero placement violations; zero schematic-parity issues;
  422 unconnected items. Zero tracks and zero vias.
- CH347F polygon-based same-net via/pad/hole auditor: zero findings, vacuous
  because there are no vias. No thresholds or exceptions were weakened.
- `measurements.json` records actual critical pad distances and incomplete MPNs.
- Two-sided placement review remains valid; this gate makes no CAD edits.

## Reference evidence and its limits

The BPI-F2S V3 schematic is a relevant SP7021 reference, and the board manufacturer's
[product page](https://wiki.banana-pi.org/Banana_Pi_BPI-F2S) provides board-specific
Linux images and boot resources. The [manufacturer's publication](https://forum.banana-pi.org/t/bpi-f2s-schematic-diagram-and-dxf-file-public/11572)
identifies the V3 schematic and DXF release. This is reference-board evidence,
not an observed boot of our derivative or an exact-revision bench report.

The locally inspected BPI-F2S DXFs contain silkscreen, pin and outline layers:
`PG_SILKSCREEN_*`, `BG_SILKSCREEN_*`, `PIN_*`, `BG_OUTLINE`, and `0`.
They do not provide a complete copper stack, vias, planes or routed netlist.
Do not claim to have copied or validated its power loops/return planes from them.
A routed SP7021 reference or equivalent independently justified routing plan is needed.

The requested CH347F handoff explicitly separates the ordered older prototype
from the later unbuilt reroute. Its 0.2 mm spacing, centred entries, 45-degree
routing, same-net no-via-in-pad audit and critical-path/return-plane checks are
applicable techniques. Its 0.15 mm USB/fanout exceptions, power widths and measured
path targets are **not** automatically SP7021 rules. Its hardware is not proof
that this SP7021 circuit works. That project was read only and remains separate.

## Findings that prevent signoff

| ID | Evidence | Required closure |
|---|---|---|
| P1 — silicon limits | April 2019 preliminary 0.3 PDF gives core absolute maximum 0.945 V and peripheral maximum 1.25 V. Archived vendor web electrical table gives core nominal 0.95 V/max 1.00 V and peripheral nominal 1.25 V/max 1.32 V. Our calculated peripheral reference/resistor upper corner is 1.2624 V, before ripple/transients. | Identify actual IF silicon marking/revision and establish applicable electrical limits or documented supersession. Do not combine incompatible tables or silently lower the rail. |
| P2 — power component qualification | 119 resistor/capacitor entries lack exact MPNs. Not every generic resistor prevents routing, but regulator output/input ceramic capacitance at bias and temperature is not established. AP6320 guidance calls for close input capacitors, local feedback and a thermal layout. | Select critical capacitor MPNs with effective capacitance evidence; establish 3.3 V combined load and converter thermal/current margins; verify chosen L/C against regulator guidance. |
| P3 — critical placement | U1.60→L5.1 is 8.637 mm; U1.168→L6.1 is 6.473 mm. Y1 connections have 8.815/6.951 mm straight-line distances; Y2 connections are 5.979 mm each. | Re-place/reorient converter and clock cells and demonstrate feasible short complete loops, grounded returns and quiet feedback corridors. These distances are review risks, not invented universal maximum specifications. |
| P4 — oscillator loading | Y1 CL=20 pF with two 33 pF capacitors implies about 3.5 pF stray load. Y2 CL=12.5 pF with two 18 pF capacitors likewise assumes about 3.5 pF. Vendor V3 uses 22 pF main-clock capacitors; oscillator guidance differs. | Check pin/PCB stray estimates, selected crystal ESR/drive and oscillator capability. Do not substitute 22 pF just to match a different crystal. Require startup/drive tests on prototype. |
| P5 — EP and stackup | No-via-in-pad rule removes the usual EP via array. No final routed surface-ground connection or thermal analysis exists. Four layers are planned, but no supplier stackup is fixed. | Plan off-pad ground connection and heat spreading, qualify assembly approach, choose supplier stackup and calculate USB geometry. Do not silently permit EP vias. |
| D1 — debug scope | J7 carries A7 SWD, VTREF, reset and GND. ARM926/8051 JTAG pins 104–107 are NC; pins112/113 serve boot straps. | Current board can be a minimal SWD boot board; it cannot be advertised as exposing JTAG. If adding the proposed control/debug expansion, resolve strap isolation and pinmux before freezing routing. Obtain exact probe/configuration and test attach later. |

Manufacturer sources: [electrical characteristics](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453116097/8.%2BElectrical%2BCharacteristics),
[reference circuit](https://sunplus.atlassian.net/wiki/spaces/doc/pages/444989441/7.%2BSP7021%2BReference%2BCircuit).
The live electrical page returned an incomplete body during this pass; the local
archived table and preliminary PDF were inspected directly. `sources.json` binds
those files and component PDFs to this review. Neither a search snippet nor an
old schematic is treated as new silicon qualification.

ABM8's manufacturer family sheet specifies 50 ohm maximum ESR at 27 MHz and
100 uW maximum drive. ABS07 specifies 70 kohm maximum ESR for its standard
-40 to +85 C option and 0.5 uW maximum drive. These crystal limits alone do not
establish the SP7021 oscillator's startup margin or actual drive level.

## Routing acceptance once the gate is closed

1. Confirm final schematic scope, critical part choices and all footprint/pin maps;
   export and compare native nets/fields, rerun ERC and inspect all changed pages.
2. Re-place critical cells with explicit power/clock/USB escape reservations;
   repeat both-side populated and courtyard checks. Preserve 0603 preference,
   accessible service labels and top rail test points.
3. Route critical power/feedback/ground loops, clocks and USB against the chosen
   stackup; then route remaining nets with whole-board congestion review. Inner
   ground references must remain continuous under actual signal paths.
4. Enforce 0.2 mm spacing except the documented U1 fixed-land exception; default
   vias 0.60/0.30 mm, no via-in-pad including EP, uniform widths per run, centred
   entries and 45-degree directions. Additional exceptions need specific evidence.
5. Require zero DRC violations, zero opens and zero parity issues on the saved,
   refilled board; independently check same-net pad/hole spacing, path topology,
   power widths, bends, decoupling loops and reference continuity. Inspect every
   copper layer and populated side. Rebind all exports to the final CAD hashes.
6. Fabrication/release is separate: first-article rail, reset, oscillator, SD boot,
   UART, recovery and debug tests remain mandatory. We can complete CAD before a
   prototype exists, but cannot truthfully confirm this new board works beforehand.
