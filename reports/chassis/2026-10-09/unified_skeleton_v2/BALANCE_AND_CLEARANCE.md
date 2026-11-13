# Balance and sensor-clearance audit

**Conclusion: nominal static balance passes, but physical balance and sensor
clearance during motion are not verified.** The printable mesh and the nominal
collision check do not establish either of these physical properties.

The calculation uses the current V2 STL, its volume centroid, the project
catalog's estimated masses and the component locations in the V2 assembly
reference. It is reproduced by
`src/meshmerize_simulation/scripts/audit_chassis_balance.py`; detailed assumptions
and results are in [the JSON audit](balance_and_clearance_audit.json).

## Static balance

For the pictured AAA pack, one PP3, two motors/wheels, sensor, driver and ESP32,
plus a 15 g tape/wiring/fastener allowance, the estimated centre of mass is about
**12 mm behind the drive axle, 1.4–1.6 mm right of centre and 38 mm above the
floor**. Varying uniformly distributed printed-part mass from 70 g to the
121 g solid-PLA value leaves this estimate inside the three-wheel support
triangle for all 360 sampled caster orientations. The calculated caster load
is about **12–16% of total weight**. These are conditional calculations, not
measurements of the printed or assembled robot.

Two additional PP3-sized masses, totalling 73 g, placed at X=38 mm move the
estimated centre of mass to only 4.5 mm behind the axle and reduce rear-wheel
load to roughly 4.5–5.8%. This is a mechanical sensitivity example, not a battery
power recommendation. The final power pack and its placement must be included
in the actual balance check. Keep heavy items low and slightly behind the axle.

A simplified flat-floor model estimates rear-contact unloading during forward
braking at roughly 3.1 m/s² for the pictured arrangement. This is not a commanded
acceleration limit: wheel inertia, pitch momentum, traction, motor torque and
compliance were not simulated or measured. Smooth starts/stops and physical
rolling checks remain necessary.

The mechanics follow the [MIT centre-of-pressure and contact-force model](https://underactuated.mit.edu/humanoids.html).

## Clearance is the smaller margin

Nominal optical clearance is **3 mm**, with the sensing line **60 mm ahead of
the drive axle**. Rigid rotation about that axle closes the gap after about
2.9° of nose-down pitch at the optical line, 2.8° at the illustrated optical
head's forward edge and 2.6° at the conservative full sensor envelope's forward
edge. Corner braces reduce frame bending; they do not stop the whole robot
pitching forward or maintain the clearance after a mounting-height error.

The rear mounting pad assumes a **35 mm floor-to-top-plate caster height**.
Keeping the other reference dimensions fixed, the calculated effects are:

| Actual caster mounting height | Lowest illustrated optical-edge gap |
|---|---|
| 30 mm | 6.1–7.1 mm |
| 32 mm | 4.9–5.4 mm |
| 35 mm | 3.0 mm |
| 38 mm | 0.6–1.2 mm |
| 40 mm | Ground contact predicted |

Ranges account for caster swivel orientation. A negative calculated gap means
the proposed rigid pose would collide and cannot actually occur without
contact/deformation. The actual caster's radius, trail and mounting height,
actual drive-wheel radius, tyre compression and sensor geometry remain unknown.
Therefore this table is a sensitivity model rather than a fit certificate.

The user subsequently reported an approximate complete caster height of
**30–35 mm**. If this measures to the top of the mounting plate, the existing
V2 pad can be used with a rigid spacer of `35 mm - actual caster height` between
the caster plate and pad. Nominal examples are 5 mm for a 30 mm caster, 2.5 mm
for a 32.5 mm caster and no spacer for a 35 mm caster. This fills the height
shortfall while keeping the rear pad and deck at their intended height; all
sampled caster orientations then recover the reference 3 mm optical gap.
The [follow-up calculation](caster_fit_user_measurement.json) records this
fit approach. It does not establish physical balance or dynamic clearance.

The [RLS-06 manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf)
lists about 3 mm as the optimal sensing distance. Measure from the **optical
faces**, not from the PCB or frame. The V2 illustration places the sensor PCB
against the underside of pads at Z=15 mm; thick foam tape between these pads
and the sensor lowers the sensor and reduces ground clearance.

## Physical checks that settle the question

1. Measure the actual caster from a flat floor to the top of its mounting plate;
   compare against 35 mm before relying on V2. A short caster can be spaced down
   from the rear pad. A tall caster requires a shorter caster or a revised pad
   height; battery placement cannot correct this geometric error.
2. Fit the actual wheels and all components, including the final battery and
   wiring. Keep the heavy pack low and slightly behind the drive axle. Confirm
   the caster stays in contact and the deck is level throughout its swivel.
3. Measure and set the actual optical-face gap near 3 mm. Check the complete
   sensor board, leads and underside clearances as well.
4. Test gentle starts, stops, turns and reverse at low speed, then at intended
   speed. Any rear-wheel lift, sensor contact or movement in taped motor mounts
   requires correction before the next faster test.

V2 contains no front anti-tip guard that contacts the floor before the sensor.
Such a guard would provide an additional contact path, but would need deliberate
placement and validation for optical clearance, friction and snagging.
