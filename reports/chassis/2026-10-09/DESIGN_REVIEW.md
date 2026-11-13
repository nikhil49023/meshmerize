# Component-based chassis and performance review

Reviewed 9 October 2026 against
[component specifications](../../../docs/COMPONENT_SPECIFICATIONS.md),
[circuit specification](../../../docs/HARDWARE_CIRCUIT_SCHEMATIC.md),
[chassis brief](../../../docs/CHASSIS_DESIGN.md) and the current mission firmware.
This is a review of the proposed architecture. The component catalog contains
no assembled CAD, component centre coordinates or rolling measurements, so it
does not define a final centre of mass, inertia tensor or measured speed.

## Opinion

Retain two matched motors, the 67 mm tyres and an adjustable front sensor.
Use a ribbed custom base, positive motor location, removable clamps and an
adjustable low battery tray. Resolve the supply architecture and support side
before freezing the base outline. These changes address voltage loss, wheel
clearance and dynamic balance directly. A lighter plate alone cannot recover
the performance lost in an inefficient motor driver or a sagging supply.

The catalog's mass rows sum correctly to **402.8 g**. Treat this as its listed
budget, rather than an independently measured assembled mass. The catalog
calls the specifications verified but provides no measurement provenance;
its alternative motor ratios (1:48 or 1:120), approximate battery capabilities
and absent shaft-centre/hole coordinates still need resolution for fitted CAD.

## Findings affecting the final layout

1. **The current plate and earlier track conflict.** The catalog gives a
   140 × 120 × 3 mm plate. A 130 mm wheel-centre spacing with 20 mm-wide tyres
   leaves only 110 mm between the tyres. A full 120 mm plate between the wheels
   requires at least 140 mm track with zero lateral clearance. For example,
   150 mm track leaves 5 mm per side and gives 170 mm width over tyres. This is
   an illustrative fit, not the measured shaft/hub assembly. A narrower waist or
   wheel cutouts can preserve a smaller track. A plate completely above the
   wheels is another geometric possibility, but increases mass height.

2. **Front support changes the balance requirement.** The catalog lists a
   30 g front omniwheel; our earlier brief assumed a rear support. With rear
   support, place the assembled centre of mass slightly behind the axle. With
   front support, it must be slightly ahead. Its gravity projection must stay
   inside the actual support polygon. Choose the support side deliberately;
   positioning the centre of mass behind the axle with only a front support
   can make the unsupported rear tip down. A rear support is my starting choice
   to leave the sensor/front approach clear, subject to rolling-drag tests of
   the actual omniwheel. The part's roller geometry and mounting orientation
   determine its behaviour; its name alone does not establish low drag.

3. **The battery tray is the strongest mass-position adjustment.** The two
   listed batteries total 94.5 g, or **23.46%** of the listed all-up mass. Keep
   them low, near the drive axle and arrange all components to balance lateral
   mass. A 20 mm shift of both batteries moves the complete robot's centre of
   mass by approximately **4.69 mm**, if all other masses stay fixed. This is
   useful adjustment authority without adding ballast. Secure the tray after
   tuning and retain the same onboard mass during the match.

4. **Mass reduction has a modest, useful role.** Removing 20–30 g from the
   listed 65 g chassis saves **4.97–7.45%** of total mass. At unchanged force,
   translational acceleration improves, but wheel/gear inertia and motor
   characteristics also matter. It does not give the same percentage increase
   in no-load top speed. Use perimeter/local ribs and mounting bosses rather
   than indiscriminately thinning the whole plate. Include motor alignment,
   clamp security and sensor deflection in the structural checks.

5. **The sensor needs a fitted height stack.** Use the catalog's 70 mm lateral
   × 34 mm fore/aft board dimensions for planning, but still measure emitter
   location, optical-face offset, hole centres and connector clearance. The
   [SmartElex manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf)
   gives an approximately 3 mm optimal optical gap. Keep a stiff, adjustable
   bracket; nominal wheel diameter and PCB height alone cannot set that gap.

6. **Feedback hardware is absent from the new budget.** Encoder discs/readers,
   their brackets and wiring have no rows in the catalog or connections in the
   new schematic. Reserve space at both shafts and include their actual mass.
   The current mission firmware requires measured quadrature counts. Its
   driver still uses DIR/PWM, while the schematic supplies EN/IN1/IN2 to a raw
   L298. Schematic GPIO 23/27 for right motor direction also overlap the current
   mission's right encoder pins. This integration remains unresolved; the
   schematic does not establish that the mission can run on the listed hardware.

## Supply issues to resolve before selecting the chassis hardware

The catalog treats the L298 loss as a fixed 1.8–2.0 V. Its actual bridge loss
depends on current; the manufacturer's electrical characteristics show separate
source/sink saturation losses and current-dependent total drop. Measure motor
terminal voltage during loaded motion. See the
[ST L298 datasheet](https://www.st.com/resource/en/datasheet/l298.pdf).

The circuit document's motor wiring diagram says to leave the board's 5 V
regulator enabled and power the RLS-06 from it, while motor input is four AAA
cells, nominally 6 V. A 78M05-type regulator needs input headroom: ST specifies
its 5 V part under input conditions starting at 7 V and gives approximately
2 V typical dropout. Therefore a stable 5 V rail cannot be assumed from this
6 V input. The schematic also refers to a separate regulator from VIN without
identifying or budgeting it, and does not clearly provide a verified L298 logic
rail. See the [ST L78M datasheet](https://www.st.com/resource/en/datasheet/l78m.pdf).
Use a properly specified regulated sensor/logic supply and confirm the actual
module's regulator/jumper arrangement before connecting it.

The 9 V PP3 is not established as suitable by the catalog's capacity alone.
If both the listed roughly 50–90 mA ESP32 load and 100 mA sensor are supplied
through linear regulators from it, their combined input current is already
roughly 150–190 mA before other loads. A switching converter changes that
input-current calculation. Verify the actual board's input circuit; a generic
30-pin board cannot inherit a 5–12 V VIN rating merely from its ESP32 module.
[Espressif's DevKitC reference](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html)
documents 5 V/3.3 V supply options for that specific reference board, not this
unidentified 30-pin board.

The motor catalog gives up to approximately 1 A stall current per motor.
Starting both motors can require substantially more than their no-load current.
The AAA pack's catalog capacity and claimed surge figures are not a substitute
for simultaneous-start, depleted-pack and holder-contact measurements. Reserve
space for the qualified supply/regulator arrangement before making fitted trays.

My first electrical improvement is a lower-loss dual MOSFET bridge sized for
measured current and thermal conditions. As one candidate, the
[TI DRV8833](https://www.ti.com/product/DRV8833) supports low-voltage dual-motor
operation. Its current capability depends on package and cooling, so select
the actual module from its specifications rather than a generic "2 A" label.
Changing the driver also requires the correct firmware interface. Retain the
existing motors for initial commissioning; faster gearing is a later option
if measured route times require it.

## Conditional speed and turn calculations

For wheel diameter D in metres and **sustained loaded wheel RPM** n:

```text
v = pi * D * n / 60
t90 = pi * B / (4 * v)
T_example = 6.755 / v + 16 * t90
```

Here B is wheel-centre track in metres. The turn equation assumes constant,
equal and opposite wheel speeds during a stationary 90-degree pivot, with no
slip. The example is the workspace's 6.755 m sample route with 16 quarter turns;
it is not the unknown competition route. All table rows exclude acceleration,
braking, support drag, line corrections, probing/clearing overhead, sensor
confirmation and handling. Pivot wheel speed may differ from straight speed.

| Loaded wheel RPM scenario | Speed, 67 mm tyres | Ideal 90-degree pivot, 150 mm track | Example route ideal sum |
|---|---:|---:|---:|
| 30 | 0.105 m/s | 1.119 s | 82.10 s |
| 35 | 0.123 m/s | 0.959 s | 70.37 s |
| 40 | 0.140 m/s | 0.840 s | 61.57 s |
| 45 | 0.158 m/s | 0.746 s | 54.73 s |
| 50 | 0.175 m/s | 0.672 s | 49.26 s |
| 60 | 0.210 m/s | 0.560 s | 41.05 s |

The 60 RPM label is not evidence of 60 RPM under load. If it means 60 RPM at
6 V **no load**, a rough proportional-voltage illustration gives:

| Assumed pack voltage | Assumed bridge loss | Motor voltage | Illustrated no-load RPM | Illustrated no-load speed |
|---|---:|---:|---:|---:|
| 6.0 V | 2.0 V | 4.0 V | 40 | 0.140 m/s |
| 5.2 V | 2.0 V | 3.2 V | 32 | 0.112 m/s |

These voltage points and the fixed 2 V loss are illustrative, not measurements
or a guaranteed RPM prediction. Gearbox friction and winding resistance make
the proportional model approximate; rolling load lowers speed further. Do not
use either row as a sustained loaded RPM forecast or substitute it into the
route table as a measured result. A lower-loss driver and qualified supply can
bring motor voltage closer to its intended operating voltage, but cannot prove
loaded RPM or justify overvolting an unidentified motor.

Shrinking track from 150 to 140 mm cuts ideal pivot time by **6.67%**, with no
change to this straight-speed equation. At 40 loaded RPM over sixteen pivots,
the ideal saving is **0.90 s**. However 140 mm track leaves no side clearance
for a full 120 mm plate, so the corresponding narrower/cutout geometry would
need a fit check. Reduced yaw inertia can improve settling as well, but requires
actual mass positions to quantify.

## Practical next revision

1. Confirm the actual motor model/rating and measure each wheel's RPM and motor
   terminal voltage with both motors running, then repeat rolling on the intended
   power system. Match the two motors from the available set.
2. Resolve the 5 V rail and driver losses; include the real regulator, encoders,
   fasteners and wire mass in the budget.
3. Select front or rear support and record its ground-to-mount geometry. Check
   clearance with actual wheel hubs and shaft seating before choosing track.
4. Assign each component a measured centre coordinate. Calculate assembled
   centre of mass and yaw inertia, including the batteries and wheels. Tune the
   sliding tray using individual wheel/support scale readings and braking tests.
5. Produce the fitted ribbed base, clamps and sensor bracket; test clearance and
   rigidity with a fit coupon and assembled rolling chassis. Recalculate timing
   from measured straight/pivot speeds and actual route lengths.

The accompanying [calculation snapshot](estimates.json) records source hashes,
inputs and unrounded results. This review makes no prediction of qualification,
dry-exploration time or a fixed percentage lap-time gain.

## Subsequent support-photo clarification

The later photograph supplied on 9 October identifies the support as a
**plate-mounted swivel caster**, replacing the catalog's earlier omniwheel
classification. The original mass/size entries remain catalog values; they
cannot be measured from this photo. Caster reorientation and swivel resistance
must be tested before estimating additional pivot/settling time. Account for
the full swivel envelope and the moving ground-contact point in the fitted
layout. The calculation snapshot retains the sources as they existed for the
initial review; its ideal timing assumptions are unchanged.
