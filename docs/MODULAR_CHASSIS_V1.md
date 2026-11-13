# Modular chassis V1: component mounting and assembly

This is a physical mounting prototype for the supplied BO motors, wheels,
RLS-06, swivel caster, L298N, ESP32, GY-521, passive board and two catalog
batteries. It contains **18 separate printed parts**, M3 screw interfaces,
captive nuts and a separate fit coupon. Constructed in live Blender through
its directly configured MCP server on port 9876 on 9 October 2026.

Mounting patterns follow the updated
[component catalog, section 3](COMPONENT_SPECIFICATIONS.md). The printed chassis
is the deliverable; coloured purchased-component envelopes are removable
references. The native model opens with the chassis and fasteners visible.

## Files and principal dimensions

The model, individual mm-scale STLs and fastener list are under
`src/meshmerize_description/models/modular_chassis_v1/`. Inspection evidence and
assembly/structure/exploded renders are under
`reports/chassis/2026-10-09/modular_v1/`.

| Quantity | Dimension |
|---|---:|
| Main plate | 140 × 120 × 3 mm |
| Main plate with local ribs | 140 × 120 × 8 mm |
| Plate underside above floor | 47 mm |
| Tyres | 67 mm diameter × 20 mm width |
| Wheel-centre track | 150 mm |
| Width across tyres | 170 mm |
| Guarded assembly allowance | 205 × 170 × 100 mm |
| Rulebook box | 220 × 220 × 220 mm |
| Caster swivel axis | x = −90 mm, y = 0 |
| Caster mounting plane | 35 mm above floor |
| Caster hole pattern | 30 × 24 mm, four M3 clearance holes |
| Full caster swivel clear zone | 57 mm diameter |
| Nominal sensor board centre | x = 49 mm |
| Nominal sensing line | x = 60 mm |
| Sensing-line fore/aft adjustment | x = 45–70 mm |
| Initial optical clearance | 3 mm; commission over 2–6 mm |
| M3 clear holes | 3.4 mm diameter |
| M3 nut pockets | 5.8 mm across flats × 2.6 mm deep |

Coordinates use x forward from the drive axle, y left and z above the floor.
The 205 mm allowance includes the specified 15 mm USB insertion reservation;
installed wiring, battery connectors, START and red LED hardware still need an
assembled-envelope check. This is a mounting prototype, not a physically
validated production release.

## Printed modules and component attachment

| Part family | Count | How the component is retained |
|---|---:|---|
| Ribbed base | 1 | Common structure with windows, mounting holes and head recesses |
| Left/right motor pods | 2 | Bolt to the underside of the base |
| Left/right lower motor clamps | 2 | Four screws per motor capture the body; shafts stay unobstructed |
| AAA and PP3 drop trays | 2 | Removable trays; AAA holder uses its 35 mm hole pair; PP3 uses retaining straps |
| Driver carrier | 1 | 37 mm square mounting pattern on integral 10 mm supports |
| ESP32 carrier | 1 | Header clearance at 25.4 mm row spacing, supporting rails and tie slots |
| Passive-board carrier | 1 | Supporting rails and retaining-tie slots |
| IMU carrier | 1 | 15 mm hole pair on supports, X-axis forward |
| Regulator carrier | 1 | Replaceable reserved carrier; regulator not selected |
| Sensor booms | 2 | Slotted fore/aft flange and vertical height adjustment |
| Sensor frame | 1 | Open centre leaves the sensing face clear |
| Sensor mounting sliders | 2 | The sensor screws to a 60 mm hole pair; sliders screw to the frame |
| Caster bracket | 1 | Four holes for the actual metal plate and two base attachment screws |

The ESP32's supplied 46.5 × 23.5 mm footprint is not treated as proof that the
dev board has four screw holes. Its carrier accommodates the header rows and
uses straps to retain the board. Keep ties off components, antenna and USB.
The passive board also uses straps. Module-to-chassis interfaces use screws.

The motor's updated front and rear face offsets are +11 and −42 mm from the
shaft, giving a 53 mm face-to-face body. Its earlier catalog also lists a
70 mm overall envelope and 18 mm height, while section 3 specifies 18.8 mm
height. The cavity follows section 3's 53 × 22 × 18.8 mm body. External clamps
avoid relying on the unspecified absolute origin of the through-body holes.
Fit one motor and wheel before printing both sides. Actual hub engagement,
body contour and shaft seating remain physical fit checks.

The IMU hole pair is centred along its long X dimension because the catalog
does not give its hole-pair centroid. Its carrier is separately replaceable.
The sensor holes are at x = 49 and y = ±30 mm, 17 mm behind the board's front
edge; the emitters are at x = 60, 6 mm behind that edge. Actual optical-face
height relative to the PCB must be set on the assembled robot.

## Printing and assembly

Start with the **M3 fit coupon** and one motor pod/clamp. The coupon's three
stations, left to right, use 3.2/3.4/3.6 mm holes and 5.6/5.8/6.0 mm nut-pocket
widths. Use the fit that accepts the actual screws/nuts without forcing them.
Revise clearance if needed before printing the complete set.

STLs use millimetres, are placed with their lowest face at z = 0, and each
fits a 200 × 200 mm bed. Motor pods are exported roof-first; sensor booms are
on their sides. Other parts need slicer orientation/support review. In
particular, tray ears, carrier decks over their feet, the driver supports and
the caster bracket have overhangs. The AAA tray has lower nut bosses; its
floor needs support in the provided orientation. Do not assume all files
print without supports.

Use PLA, 0.4 mm nozzle, 0.2 mm layers and four walls as starting settings.
Start with 25% infill where applicable; reinforce clamp/nut regions locally.
Remove support residue from mating planes and nut pockets. Thin features may
be effectively solid despite the infill setting. There is no completed FEA,
creep test or impact-load qualification for this prototype.

1. Insert captive nuts in trays and carriers. Attach the electronics carriers
   and drop trays to the base **before fitting the motor pods**. Some upward
   carrier screws become accessible only after releasing a pod; roof recesses
   clear their assembled heads. The base/printed modules are M3-fastened.
2. Fit each motor in its pod with the shaft at x = 0. Fasten the lower clamp,
   then attach each pod to the base at the rear and front mounting points.
   Tighten evenly without distorting the gearbox. Check free shaft rotation,
   encoder space and tyre clearance. Fit the actual wheels and verify hub
   seating before loading the chassis. Fill the nominal fit clearance with
   suitable thin pads/shims where needed; locate the shaft without bending
   the pod to take up clearance.
3. Screw the caster metal plate to its printed bracket, then attach the
   bracket beneath the base. Confirm a full swivel through 360 degrees and
   a level chassis with all three supports contacting the floor.
4. Screw the empty AAA holder into its tray before inserting cells. Strap
   the PP3 securely into its tray and contain its clip/lead. These V1 trays
   have fixed locations; they are replaceable, not sliding battery stages.
5. Screw the L298N to the 37 mm support pattern and the IMU to its 15 mm
   pair. Retain the ESP32/passive board with ties, keeping pins and connectors
   accessible. Leave the L298N heatsink exposed and preserve USB access.
6. Screw the RLS-06 to its mounting sliders and the sliders to the frame.
   Attach the frame to the height slots, then the booms to the base flange
   slots using washers. Set the optical faces 3 mm above the actual floor,
   align the sensing line and lock the adjustments after calibration.
7. Route power and signal leads with strain relief. Weigh both drive-wheel
   reactions and caster reaction, measure total mass, and check starts,
   braking, pivots, sensor-gap variation and floor clearance.

The [fastener list](../src/meshmerize_description/models/modular_chassis_v1/fasteners.csv)
contains the model's 52 screws/nuts, including sensor cross bolts. Prototype
lengths assume the documented stacks; check real PCB and holder thicknesses
before installation. Use insulating hardware/spacers at boards as appropriate.
Keep nuts and screws captive during operation.

## Dynamics, speed and improvements

The nominal solid-PLA calculation places CoM approximately **9.6 mm behind
the axle**, **0.3 mm right of centre**, and **41 mm above the floor**. Using
the supplied caster trail, the static caster share is approximately **9–12%**
over its different orientations. These values use catalog masses and envelope
centres, not measured component mass distributions. They are starting balance
checks, not an optimized or certified load split.

Printed solids total approximately **156 g at solid PLA density**. Adding the
catalog component masses and its 15 g hardware allowance gives approximately
**494 g**. This is not a measured printed robot weight. Infill changes the
printed mass; 52 screws plus nuts require a fresh hardware mass budget, and
regulator, encoder and wiring masses remain unresolved. The original 65 g
chassis allocation is not met by this modular prototype. Do not report 402.8 g
as the completed assembly's mass.

The evidence includes a nominal full inertia tensor using mesh self-inertia
for printed parts, uniform boxes for purchased components, cylinders for
wheels, and parallel-axis terms. It does not simulate measured tyre friction,
caster resistance, gearbox response, compliance or control performance.

For the 67 mm tyres, `v = pi * 0.067 * loaded_RPM / 60`. With 150 mm track,
an ideal stationary quarter-turn takes `pi * 0.150 / (4 * v)`.

| Sustained loaded wheel RPM scenario | Straight speed | Ideal 90° pivot |
|---:|---:|---:|
| 30 | 0.105 m/s | 1.119 s |
| 40 | 0.140 m/s | 0.840 s |
| 50 | 0.175 m/s | 0.672 s |
| 60 | 0.210 m/s | 0.560 s |

The 60 RPM motor label does not establish loaded RPM. Acceleration, slipping,
caster realignment and control overhead add time. The earlier
[electrical/performance review](../reports/chassis/2026-10-09/DESIGN_REVIEW.md)
explains why motor-terminal voltage and a properly regulated supply matter.

After the fit build, reduce pod/brace material where tests establish sufficient
stiffness, reduce fastener count by combining low-load carriers, and select
the final battery/regulated supply. A replacement battery tray can shift mass
rearward slightly if measured caster reaction is too low. Keep heavy mass near
the axle, maintain lateral balance and avoid raising the batteries. Driver and
battery changes should remain carrier changes rather than complete base changes.

## Checks and reproduction

The artifact includes checks for watertight single-body STLs, bed fit, positive
solid intersections, screw-head clearance, USB insertion space, caster/encoder
reservations and all four corners of the sensor's 45–70 mm / 2–6 mm adjustment
range. Coplanar contact is allowed; tolerances are recorded in the reports.
This verifies the nominal CAD, not assembly with the physical parts.

Build stages can be run using
`src/meshmerize_simulation/scripts/chassis_blender_mcp.py STAGE --workspace WORKSPACE`.
Start Blender's installed MCP addon on 9876. Run stages in this order:
`init`, `build_base`, `build_motors`, `build_trays`, `build_electronics`,
`build_sensor_caster`, `finish_geometry`, `export_validate`,
`check_assembly_intersections`, `check_screw_head_clearance`,
`check_adjustment_range`, `check_usb_clearance`, `make_fit_coupon`,
`render_views`, `show_chassis`.

The helper reads the direct `blender-mcp` registration from Codex's local
config and uses the MCP SDK without the lazy gateway. This session tested
Blender's direct connection; the other migrated registrations were preserved
but have not all been connection-tested. Existing reference CAD and unrelated
workspace work are retained.
