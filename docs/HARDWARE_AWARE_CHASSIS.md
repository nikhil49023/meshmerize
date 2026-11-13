# Hardware-aware one-piece chassis

**Use `hardware_chassis_v1` for the current build.** Built in the live Blender
session through Blender MCP. It keeps the two motor cradles, lowered front IR
frame, rear caster pad and 14 integral right-angle triangular braces, with
dedicated electronics seats and cable/tie clearances. No screw bosses,
predetermined screw patterns or separate printed modules are included.

**Preprint audit, 10 October:** nominal topology, P1S bed fit and all 38 existing
hardware envelopes pass. Actual soldered wiring still needs fit checks: the
motor rear stops leave only 0.8 mm of nominal lead clearance, the tested
5 × 3 mm tie slot will not pass a 4 mm sensor bundle, and deeper ESP32 connectors
can meet the caster-pad structure. Encoder readers, battery selection and
control/switch mounting remain unconfirmed. Review the
[full audit and proposed wiring routes](../reports/chassis/2026-10-10/preprint_audit/AUDIT.md)
before treating the prototype as the finished chassis.

![Hardware locations, top view](../reports/chassis/2026-10-09/hardware_chassis_v1/hardware_layout.png)

**Front is RIGHT in this top view; back is LEFT.** The top of the image is the
robot's left side when facing forward. Labels and colours are preview aids;
only the single skeleton is exported for printing. The Blender file opens on
this bare labelled view. Purchased-part envelopes occupy a separate reference
scene and are excluded from the STL and 3MF.

| Component | Position | Nominal accommodation and retention |
|---|---|---|
| L298N motor driver | Rear right, lower left in image | 43 × 43 mm board seat around a 33 × 33 mm underside window; corner lands and tie slots. Keep heatsink and screw terminals upward and exposed. |
| ESP32 | Rear left, upper left in image | 28.5 × 51.5 mm rotated footprint; two short-end supports and an open underside for the long header pins. USB faces the outer side through the edge notch. |
| Four-AAA holder | Rear centre basket | Clear opening 54 × 51 mm; nominal holder 53 × 50 × 12 mm. End slots permit a retaining strap. |
| Rectangular 9 V battery | Front centre basket | Clear opening 50 × 28 mm; nominal battery 48.5 × 26.5 × 17.5 mm. Clip faces the front through the opened end wall; transverse strap slots retain the battery. |
| Breadboard / perfboard | Front left | 45 × 35 mm flat area with tie slots. Use an insulating pad under exposed solder. |
| Regulator / spare PCB | Front right | 40 × 24 mm flat area with tie slots and open wire exits. |
| Optional MPU6050 / GY-521 | Left side near drive axle | 20.5 × 15.6 mm flat area. Match its axes to the firmware if used. The seat does not make this sensor mandatory. |
| Unspecified additional sensor board | Right side near drive axle | 25 × 20 mm spare flat area. Larger/unknown devices still require a fit check. |
| Two motors | Under the side rails | Nominal bodies 53 × 22 × 18.8 mm, shafts outward; plain locators plus tape/tie retention. |
| Encoder discs | Inboard of the motors | Reserved 32 mm discs and existing 36 × 6 mm deck openings. Optical reader shape and attachment remain unspecified. |
| Six-channel IR board | Below the front frame | Two plain pads shifted to the rear corners at X = 37, Y = ±32 mm. These avoid the pot and connector rows inferred from the photo. Optics point down. |
| Rear caster | Below rear centre | Blank 42 × 38 mm pad; put its metal plate against the underside, with fork/wheel pointing down. Mark/drill the real plate pattern later if necessary. |

The rear deck is longer than the previous core deck so the driver and ESP32
both sit on dedicated support rather than overhanging the battery opening.
The overall printed envelope remains **182 × 120 × 35 mm**. The driver has no
enclosure over its heatsink. Batteries insert from above; route loose leads
along the solid rails so they do not obstruct insertion, encoder discs, caster
rotation or sensor optics. The open central strip between the battery baskets
is mainly for straps and wire routing.

Use roughly **1 mm insulating tape/pad under the driver and ESP32 supports**,
and roughly **2 mm under soldered optional boards**, checking actual pin and
solder projections. Keep the ESP32's long downward pins inside the window.
Tie around board edges while leaving terminals, antenna, USB and heatsink clear.
Bare PCB solder should not carry the mounting load.

![Motor, caster and sensor supports underneath](../reports/chassis/2026-10-09/hardware_chassis_v1/mounts_underside.png)

The caster mounting face is nominally **35 mm above the floor**, with the
assumed 67 mm drive wheels. For the reported 30–35 mm caster, fit a rigid spacer
between its metal plate and the printed pad of **35 mm minus its actual
floor-to-plate height**: 5 mm at 30 mm, 2.5 mm at 32.5 mm, none at 35 mm. Check
that the real chassis sits level before setting the IR gap.

The sensor model targets **3 mm optical clearance** on level ground. Its board
attaches below the two pads, with tape on clear PCB corners rather than on pots
or connectors. Thick foam here lowers the optics, so confirm the real gap.
Sensor top-side envelopes were inferred conservatively from the photo, not
measured. Actual pot, plug and cable shapes can differ.

## Print files

- [STL — print this one body](../src/meshmerize_description/models/hardware_chassis_v1/hardware_chassis_v1.stl)
- [Editable slicer 3MF](../src/meshmerize_description/models/hardware_chassis_v1/hardware_chassis_v1.3mf)
- [Blender model](../src/meshmerize_description/models/hardware_chassis_v1/hardware_chassis_v1.blend)
- [Nominal dimensions and layout](../src/meshmerize_description/models/hardware_chassis_v1/parameters.json)

The STL is already **inverted, flat upper deck on the bed**. Keep that orientation
and 100% scale. The generic starting profile uses PLA, a 0.4 mm nozzle,
0.28 mm layers, four walls, 20% infill, a 2 mm brim and **supports everywhere**.
Supports under the lowered baskets and frame must be removed before fitting
parts. Select the actual printer profile and temperatures before producing
printer G-code; the stored inspection G-code is not a printer-ready file.

The final generic slicing estimate is recorded in the
[slicer report](../reports/chassis/2026-10-09/hardware_chassis_v1/stl_and_slicer_validation.json).
Budget approximately **7½ hours and 114 g PLA including supports**; printer and
speed settings affect this estimate.

## Checks and limits

The STL is watertight, consistently wound and one connected positive-volume
body. Slicing succeeds without warnings. The
[collision checks](../reports/chassis/2026-10-09/hardware_chassis_v1/nominal_clearance_check.json)
test the skeleton against nominal board/battery envelopes, ESP32 downward pins,
USB plug, battery clip, sensor PCB/optics/top components/connectors, motors,
encoder discs and a full 57 mm caster sweep. The named board/battery envelopes
also do not overlap each other.

The [conditional balance calculation](../reports/chassis/2026-10-09/hardware_chassis_v1/layout_and_balance_audit.json)
puts the estimated centre of mass roughly 16–19 mm behind the drive axle with
the stated hardware. Its nominal static cases remain inside the wheel support
triangle, including the optional board case. This is not a physical balance,
strength or moving-clearance test: actual battery/board variants, mass,
attachment, wheel size and caster geometry are unmeasured. A few degrees of
nose-down pitch can close a 3 mm sensor gap. Fit the actual parts and verify
level stance and optical clearance on the assembled robot.

The older `chassis_final` and unified revisions remain preserved. Their generic
electronics placement is superseded by this hardware-aware build.
