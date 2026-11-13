# Chassis audit before the first P1S print

Audited 10 October 2026. Current model: `hardware_chassis_v1`. Intended wiring:
**soldered wires with compact connectors**, confirmed by the user.

**Verdict: the nominal chassis is printable, but a complete, neatly wired robot
has not passed fit or integration checks. Resolve the cable exits and confirm the
actual hardware before treating this as the finished chassis.** The firmware and
older circuit study also disagree; printing cannot resolve those electrical issues.

## What passes

| Check | Fresh result | Limit |
|---|---|---|
| STL topology | Watertight, consistent winding, one connected body, 2,522 triangles | Does not establish strength or physical fit |
| Print dimensions | 182 × 120 × 35 mm | Exported orientation is deck against bed; retain 100% scale |
| P1S bed fit | 186 × 124 mm including a nominal 2 mm brim | Bambu Studio must still slice for the installed nozzle, plate and filament |
| STL/3MF consistency | Recentered vertices, dimensions, triangle counts and volumes agree | Existing 3MF has a generic 200 mm Marlin profile, with empty start/end code |
| Nominal component clearance | All 38 existing hardware envelopes clear the skeleton | Envelopes are design assumptions; soldered leads, real plugs and retention were omitted |
| Board/battery layout | No overlaps among the eight nominal layout boxes | Does not cover plugs, access tools or wire loops |
| Assembled bounding envelope | Approximately **191 × 162 × 78 mm**, including the nominal caster sweep and battery clip | Excludes loose wires, switches, unspecified encoder readers and actual part variations |
| Conditional static balance | Five modelled mass cases remain inside the support triangle for 360 caster orientations | This is a fresh calculation, not a vibration, acceleration or load test |
| Existing slicing evidence | Current STL SHA-256 matches the STL used for the prior successful generic slice | No new P1S slice or physical print has been performed |

The P1S nominal build volume is 256 × 256 × 256 mm. [Bambu specification](https://bambulab.com/en-us/p1p)
The nominal assembled envelope also fits the 220 mm cube in the supplied
[competition PDF](../../../../docs/reference/Meshemerize_Problem_Statement_compressed.pdf).
This checks that supplied size requirement only; it does not confirm current
event amendments or complete competition compliance.

## Findings that matter before a full print

### 1. Motor lead exits are missing from the fit model

The nominal motor rear face is at X = −42 mm. The printed rear stop's inner face
is at X = −42.8 mm: **only 0.8 mm of rear clearance**. A test reservation of
4 × 10 × 5 mm behind each motor intersects its stop by approximately **130 mm³**.

This is a sensitivity test, not a measurement of the photographed motor terminals.
If the leads leave the rear of the motor, the existing stop does not accommodate
that tested solder/heatshrink envelope. Photograph/measure the terminals with the
intended leads attached; add a local relief and a separate strain-relief tie point
while retaining the motor's locating surfaces. Pre-wire motors before securing
them in the cradles.

The nominal motor-to-roof gap is **0.1 mm**. Treat the roof as a mounting contact
and fit-check one cradle with the real motor; it has little dimensional tolerance.

### 2. A bundled sensor harness has no verified passage to the deck

The tested route leaves the low sensor area, runs below the front deck, then
rises through the wiring-board tie slot at **X = 55.2, Y = 38 mm**. That slot is
**5 × 3 mm**. A straight **2 mm wire clears** the skeleton. A **4 mm round bundle
intersects the slot**, approximately **6.89 mm³** in the Boolean test.

Six analogue signals plus supply and ground require at least eight conductors.
Individual wires may be threaded and grouped afterward, but the tight retention
slot should not be counted as a confirmed cable gland. A compact connector may
need to be installed after threading, or pass through a larger opening.

For a cleaner removable harness, consider a dedicated opening around
**X = 59, Y = 30 mm**, with **10 × 6 mm as a starting reservation**. Measure the
connector, wire bundle, heatshrink and bend first. This candidate opening is
shown in the plan only; it has not been cut into the STL or structurally checked.
Use a smooth exit and an adjacent anchor so movement loads the anchor rather
than the sensor's solder joints. Leave access to all six potentiometers.

### 3. The ESP32 underside must be checked with the chosen connection

The existing fit model covers bare downward pins, not attached connectors.
At the nominal pin-row locations, a **3 mm-wide, 11 mm-deep** reservation clears
the skeleton and has approximately **0.55 mm lateral window clearance**.
A **4 mm-wide** housing has only **0.05 mm lateral clearance**. Increasing depth
to **14 mm below the nominal PCB underside** produces collisions with the
caster-pad region: approximately 36 and 20.7 mm³ for the two rows.

For soldered wiring, keep the solder/heatshrink compact and route leads above
the deck where possible. Confirm where the leads emerge from the actual board;
do not assume they can pass upward through the PCB or through an occupied tie
slot. Retention must avoid GPIO connections, reset/boot buttons, the antenna end
and USB plug. The top view alone does not prove connector access.

### 4. The actual parts and battery choice remain unconfirmed

The AAA basket has **0.5 mm clearance per side** for the nominal 53 × 50 mm
holder; the PP3 opening has **0.75 mm per side** for the nominal battery. These
are modest allowances before print error, labels, case seams and straps.
The original inventory records the battery as undecided. The two baskets
therefore accommodate an assumed power arrangement, not a selected working
supply. Measure the selected battery and regulator before committing to their
mounts.

The wheel inner face is nominally **1 mm** from the chassis; the encoder disc
is approximately **0.75 mm** from the AAA side wall. Confirm wheel-hub seating,
disc runout and motor retention with the actual parts. The disc alone is not an
encoder: **reader bodies, reader mounts and their wires are still unspecified**.
The mission firmware requires two-channel quadrature feedback on each wheel.

### 5. Sensor height and caster mounting need adjustment during assembly

The nominal optical gap is **3 mm**. The fresh rigid-body calculation puts
front-optics contact at approximately **2.784° nose-down pitch**. This is a small
motion margin; real tyre compression, flex and caster height change it.
The sensor pads provide a fixed location with tape/spacing adjustment, rather
than a positive adjustable clamp. Measure the board's component-side shape and
optical face with the real wheels fitted.

The blank caster pad has no measured mounting-hole pattern. A caster with an
actual floor-to-plate height between 30 and 35 mm requires a rigid spacer of
**35 mm minus that measured height**. Check the chosen fasteners and nuts against
the underside, spine and caster sweep. A zero-volume nominal sweep check does
not verify a real caster with its bolts and cables.

## Electrical and firmware compatibility

| Issue | Evidence | Required resolution |
|---|---|---|
| Raw L298 control mismatch | Mission `motor()` drives one DIR and one PWM per motor; L298 uses enable and two inputs per bridge | Implement and bench-test the appropriate backend or a verified interface; do not treat the existing mission pin map as a raw L298 wiring plan |
| Conflicting GPIO assignments | Circuit study assigns GPIO23/27 to L298 IN3/IN4; mission firmware assigns them to right encoder A/B | Agree one pin allocation and update the schematic and firmware together |
| Unsafe power assumption in the circuit study | It proposes supplying the sensor from the driver's 5 V terminal with its regulator jumper on, using a nominal 6 V motor pack | Verify the actual module and use a regulated logic rail with sufficient headroom; a 78M05-type 5 V regulator is specified with input starting around 7 V |
| Unverified ESP32 VIN assumption | Circuit study assumes any 30-pin module accepts 9 V directly | Verify the exact module; the official DevKitC guide specifies USB, 5 V header or 3.3 V header supply options, not generic 9 V VIN operation |
| Geometry/configuration mismatch | CAD wheel track is 142 mm; mission uses 153.4 mm. CAD optical line is 60 mm ahead of axle; controller default is 110 mm | Measure the assembled robot and explicitly configure both values; do not alter them solely to match nominal CAD |
| Optional IMU is enabled in firmware | `USE_IMU=true`; readiness requires an initialized IMU | Fit and verify the intended IMU, or deliberately configure and validate operation without it |
| Encoder readiness is incomplete | `WIRING_VERIFIED=false`, encoder counts are zero, reader hardware unspecified | Select/install readers, verify phase ordering, measure counts and complete bench validation before mission use |

The L298 input arrangement, separate logic supply and bridge losses are documented
in the [ST datasheet](https://www.st.com/resource/en/datasheet/l298.pdf).
The regulator headroom concern follows the
[L78M05 specifications](https://www.st.com/resource/en/datasheet/l78m.pdf), conditional
on the actual board using that regulator. The exact ESP32 clone is not established
by the [official DevKitC guide](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html);
its supply options cannot justify a blanket 9 V input claim for the photographed
board. The RLS-06 supply and starting optical distance come from its
[manufacturer manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf).

## Clean wiring arrangement

![Proposed wiring routes and measured-model restrictions](wiring_routes.png)

The plotted blue signal trunk and orange power trunk have 3 mm diameters in the
check and run at **Z = 54 mm**, above the 50 mm deck. They clear the printed
skeleton and nominal board/battery boxes. The smallest sampled box clearance is
1 mm for the power trunk beside the driver. The purple sensor route is below
the deck until it rises through the tested tie slot. These are **trunk routes**,
not completed terminal-to-terminal wiring: bends, joints, connector insertion
and service loops still need fitting.

- Run the motor supply and motor pairs on the driver/regulator side (−Y).
  Keep motor-current wiring off the signal/perfboard and return it directly to
  the driver/supply connection. Keep the driver's heatsink and screw terminals
  exposed.
- Run the sensor harness along the controller/divider-board side (+Y), with a
  nearby ground return. Keep it away from motor leads, encoder discs, wheel hubs
  and the caster. Anchor before the low sensor and at the deck exit.
- Put the six ADC dividers near the ESP32 rather than distributing loose
  resistors through the harness. Measure sensor outputs and verify loading and
  ADC settling; the proposed 10 kΩ/10 kΩ divider is a bench starting point.
- Bond grounds at an intentional distribution point. Separate positive supplies
  sharing ground are not electrically isolated. Do not join regulator outputs.
- Use one small keyed connector per serviceable subsystem and short labelled
  leads: left motor, right motor, sensor, encoders, regulated logic and battery.
  Place connector bodies in free space above the deck. Choose wire size and
  connector current ratings from measured simultaneous motor load.
- Leave short, anchored service loops so the ESP32 can be programmed, batteries
  removed and sensor adjusted without pulling solder pads. Loops stay above the
  deck and outside moving-part envelopes.
- Place START/CAL controls and the visible red LED on a secured board or measured
  control bracket. Their dedicated mounts and the power-switch mount are not in
  this STL. The spare/wiring area is a reservation, not proof that a complete
  divider/control circuit fits.

## Recommended next work

1. Measure one wired motor, the selected battery/holder, ESP32 connection stack,
   sensor plug and caster. Confirm the encoder reader choice and switch location.
2. Revise the **motor terminal reliefs, sensor harness exit and nearby anchors**
   using those measurements. Preserve locating surfaces, deck edges and braces;
   recheck the revised geometry and wire reservations.
3. Fit-check one motor cradle, battery opening and cable passage with small
   coupons or a partial print before the complete body.
4. Slice the final revision in Bambu Studio using the actual P1S/nozzle, plate
   and identified filament. Inspect support removal inside the baskets and under
   the sensor/caster structure. The older generic inspection G-code is not a
   P1S job.
5. Dry-fit, secure and route the real hardware, then verify sensor gap, caster
   swivel, wheel/disc clearance, rail voltages, motor startup sag and driver
   temperature on the bench. Resolve the mission backend and geometry settings
   before running the robot.

## Evidence and reproduction

- [Machine-readable audit](preprint_audit.json)
- [Exact Blender Boolean checks and wire scenarios](blender_clearance.json)
- [Fresh conditional balance calculation](layout_and_balance_audit.json)
- [Blender execution log](blender_audit.log)
- [Editable vector routing plan](wiring_routes.svg)

From the workspace root:

```bash
python3 src/meshmerize_simulation/scripts/audit_chassis_preprint.py \
  --report reports/chassis/2026-10-10/preprint_audit
```

The script loads Blender in a separate background process and does not save the
source model. STL, 3MF and BLEND hashes were unchanged after the audit. No CAD or
firmware revision, physical print, strength certification, electrical acceptance
or complete competition-readiness claim is implied by these results.
