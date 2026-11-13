# Photo-based printed chassis design

**Current requested build:** the [hardware-aware chassis guide](HARDWARE_AWARE_CHASSIS.md)
provides one 182 × 120 × 35 mm body with dedicated driver and ESP32 seats,
two battery baskets, optional-board areas, motor cradles, 14 triangular braces,
rear caster pad and lowered front IR frame. Labelled bare views identify the
component positions and mounting surfaces. There are no screw bosses or module
interfaces. Earlier models, including the core-only V3, remain preserved separately.

The [modular chassis V1 assembly guide](MODULAR_CHASSIS_V1.md)
describes the earlier constructed 18-part Blender model and individual STL prototypes.
It uses the updated component mounting patterns, a 140 × 120 mm base, 150 mm
track and rear swivel caster. The earlier study below is retained as design
history; its dimensions and open battery/support choices are superseded by the
current prototype. Physical fit and final power-system selection remain open.

Started 9 October 2026. The user selected **3D printing**. This is the first
component layout, to be refined as additional photographs and measurements
arrive. On 9 October the user resumed design work and requested a rules review.
The battery remains undecided. Account for rigid-body dynamics and weight
distribution while keeping battery accommodation adjustable. No fitted motor
clamps, sensor bracket or fabrication-ready STL has been released.

The intended arrangement is a custom two-wheel base with one rear support, a
low front sensor and electronics above the base. The
[layout data](../src/meshmerize_description/models/photo_chassis/layout.json)
records the photographs, visible components, unknown measurements and study
dimensions. These notes preserve the existing imported robot and earlier
adjustable prototype. Component measurements remain necessary for fitted CAD.

## Rules translated into design constraints

Baseline: the supplied **Techfest 2026–27 Meshmerize**
[problem statement](reference/Meshemerize_Problem_Statement_compressed.pdf),
reviewed again on 9 October 2026. The current official competition URL was
checked, but its retrieved page did not expose readable updated rules. This
matrix describes the supplied PDF and does not establish amendment status.

| Rule in supplied PDF | Chassis consequence |
|---|---|
| Bot specifications 1: fit a 220 × 220 × 220 mm box | Check the complete assembled envelope, including tyres, sensors, brackets, controls and wiring. Leave assembly clearance below the limit. |
| Bot specifications 2: start using only one switch | Provide one accessible START control. Keep the start procedure simple. |
| Bot specifications 3: red LED on reaching the end zone | Provide a visible mount for a confirmed red LED. The loose photographed LED's colour is unconfirmed. |
| Bot specifications 4: no arena damage, deposits or marks | Use rounded ground-facing surfaces and a suitable support; contain fasteners, wires and battery securely. |
| Bot specifications 5–6: onboard power, at most 24 V between any two points | Reserve a secured onboard battery and electronics space. Select actual supply voltages from component ratings. |
| Bot specifications 7: no ready-made Lego kits/mechanisms; ready-made gear assemblies allowed | Design and print the chassis and fitted mounts ourselves; use the BO gear assemblies as components. |
| Restarts 6–7: sensor/hardware adjustment allowed, weight-reducing alterations prohibited | Tune battery location and ballast before the match. Keep component mass onboard through restarts; do not exchange for a lighter battery. |
| Arena specifications: 30 mm white vinyl paths, 90° junctions, 400 × 400 mm finish | Keep the optical line clear of wheels/supports and provide adjustable sensor alignment. |
| Gameplay 3–4: 180 s dry, 150 s actual, 330 s combined; dry overtime reduces actual allowance | Prioritize reliable line sensing, efficient pivots and low support drag. |
| Game rules 1: one minute calibration; no code alterations after depositing the bot | Keep sensor pots and calibration controls accessible without dismantling the chassis. |
| General rules 3: no nearby laptop/PC; Wi-Fi/Bluetooth devices switched off | Run autonomously onboard and disable radios for the event. |

The supplied PDF specifies no maximum robot mass, required wheel count,
centre-of-mass location or chassis material. It does not prohibit optimizing
mass distribution. This is an interpretation of what the document specifies,
not an organizer approval of a particular assembly. The starting architecture
is a custom printed two-wheel base with local ribs at motor mounts, removable
clamps, a low adjustable sensor bracket, one rear support and an adjustable
battery tray. Rib dimensions and mass allocation await measured loads.

## Dynamics objectives

Keep the centre of mass low, laterally centred and slightly behind the drive
axle, with its gravity projection inside the wheel/rear-support triangle. This
puts useful load on the drive wheels while maintaining contact at the rear
support. The complete assembly, including front sensor and driver, determines
the balance; the battery position alone does not establish it.

For a level floor, put the axle at x=0 and the rear contact at x=-L. If the centre
of mass is at x=-a, static drive-wheel load is `mg(1-a/L)` and rear-support load
is `mg*a/L`. A stable interior position requires `0 < a < L`, with a margin for
braking, acceleration, lateral forces and surface imperfections. These are
static idealizations, not predictions of the actual robot's dynamic stability.

Heavy components close to the drive axle reduce inertia about the pivot axis.
Low mass height reduces longitudinal and lateral load transfer. Extra mass
raises motor demands as well as normal forces, so optimize placement and
structure using measured motor output, traction and component masses.

The fitted design should keep motor axes aligned, avoid gearbox flex and
minimize rear-support drag. Evaluate pitch/roll, drive-wheel slip, pivot
settling and sensor-height variation on the assembled chassis. Battery and
support selection remain open. No target load split or stability certification
can be assigned before the masses, contact geometry and motion limits are known.

## Arrangement

- Use two matched BO motors with coaxial drive wheels. Keep removable, measured
  motor clamps so a motor can be replaced without reprinting the whole chassis.
- Reserve space at the inward output shafts for encoder discs and adjustable
  readers. Only one loose disc is visible; the small black part is not yet
  identified. Neither encoder electrical completeness nor direction sensing can
  be established from the photos.
- Place the battery centrally, slightly behind the axle. Keep its mass as close
  to the axle and as low as actual gearbox clearance allows. Adjust the tray
  using the complete assembly's balance, including driver and front sensor.
- Use one rear caster or rounded low-friction support. Its contact point and
  the two wheel contacts form the support triangle. The pictured rear position
  is a reservation, not a selected caster or a measured spacer stack.
- Mount the SmartElex sensor across the front, with access to its adjustment
  pots and connectors. Use a separate bracket with fore/aft travel and height
  adjustment. Leave the optics unobstructed; measure the gap at the optical
  faces, including their offset below the PCB. Start around **3 mm** and check
  actual contrast across the intended height range. The
  [RLS-06 manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf)
  specifies an approximately 3 mm optimal sensing distance.
- Put the ESP32 and driver on insulating standoffs above the base. Keep the
  driver heatsink exposed, allow a USB plug to enter from the front edge, and
  include strain relief for power and sensor cables. The drawing's board
  rectangles reserve space; they are not measured outlines or hole patterns.
- Add accessible START/power controls and an LED mount after their actual
  hardware is supplied. Leave final bracket, hole and wire-route details open.

The kit sheet documents a generic four-wheel assembly. This design uses its
motors, wheels and suitable hardware as parts references for a custom chassis.
The supplied [rulebook](reference/Meshemerize_Problem_Statement_compressed.pdf)
sets a 220 mm cube envelope and prohibits ready-made mechanisms while allowing
gear assemblies. The drawing uses that supplied envelope as a design reference.

## Starting dimensions

| Quantity | Starting value | Basis |
|---|---:|---|
| Base length × width × thickness | 150 × 100 × 3 mm | Study dimensions; stiffness to assess after mounts and loading are defined |
| Wheel diameter × width | 67 × 20 mm | Earlier team report; confirm current wheels |
| Wheel centre spacing | 130 mm | Study value; actual shaft and hub seating determine it |
| Width over tyres | 150 mm | Derived from the study track and reported tread width |
| Sensing line ahead of axle | 60 mm | Study setting; actual emitter-to-board offset is unknown |
| Proposed sensor adjustment | 45–75 mm ahead of axle | Proposed travel, bracket still to design |
| Optical gap | 3 mm initially | Manual starting point, requires physical testing |
| Base underside above floor | 49 mm | Study value, dependent on motor and support geometry |

All battery, motor, board and caster bounding boxes are **reserved volumes**,
not measurements inferred from perspective photographs. At the defaults the
drawn component reservations span 156 × 150 × 84 mm; at maximum sensor travel
the length is 171 mm. These calculations exclude unfinished mounts, connected
wires, switch/LED hardware and any protruding plugs. They do not establish the
completed robot's envelope or stability.

Any base slots will be generic attachment trials until mounts are measured.
There is no guessed PCB screw pattern. The study deck height leaves room above
the assumed motor body;
final wheel-axis, motor clamp, caster and sensor stack heights must be solved
together. A fitted sensor support and caster spacer remain to be designed.

## Measurements for the next revision

Take square-on photographs with a ruler in the same plane as the feature being
measured, or supply caliper measurements. Record millimetres and mark which end
of each motor faces forward.

| Component | Information needed |
|---|---|
| Wheels | Outside diameter, tread width, hub depth and shaft seating |
| Each motor | Both faces and side; body length/width/height, shaft centre relative to gearbox edges, exposed shaft lengths, mounting lug/hole locations |
| Sensor | Top and underside; PCB length/width, hole centre spacing, optical face below PCB, connector and pot heights |
| Encoder | Disc diameter/thickness, shaft fit, reader close-up and slot size; assembled disc/reader position |
| Driver and ESP32 | Exact board identity, PCB dimensions and holes, underside pins, heatsink height, plugged-in connector clearance |
| Battery | Pack undecided; compare candidate dimensions and mass, intended cells, connector and removal direction |
| Rear support | Caster/skid photograph, overall ground-to-mount height, footprint and mounting pattern |
| Printing | Available bed size, material and practical nozzle/line width |

After the measurements arrive, revise the layout and design the fitted motor
clamps, battery tray, sensor drop bracket, encoder reader mounts and rear-support
stack. Start fabrication with a small motor/shaft or bracket fit coupon, then
export the base and individual mounts. Check wheel rotation, sensor access,
ground clearance and static balance on the assembled rolling chassis.

## Next CAD revision

Update `layout.json` with measured component dimensions and masses first. Then
solve the motor/shaft, wheel, support and sensor heights together, calculate
the assembled centre of mass, and produce a dimensioned drawing and parametric
CAD for review. Keep the battery tray adjustable until rolling tests establish
a suitable load distribution. The original
[adjustable prototype](../src/meshmerize_description/models/hardware_prototype/README.md)
remains available as a study reference.
