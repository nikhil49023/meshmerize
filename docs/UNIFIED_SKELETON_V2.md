# Braced one-piece chassis: assembly and printing

**Geometry source for [the current labelled full skeleton](FINAL_CHASSIS.md).**
The current package restores the caster and sensor supports while showing only
printed parts. This skeleton includes **14 integral
right-angle triangular gussets**: eight at the top/bottom front-frame corners,
four at the outer motor-support corners and two at the rear extension's root.
There are still no screw bosses, nut pockets, separate brackets or module joints.
These braces add material at the joints; their load capacity has not been tested.

**Balance and sensor clearance are conditional.** The estimated pictured layout
balances at rest, but the sensor's 3 mm gap closes with only about 2.6–2.9° of
nose-down tilt. The caster must match the assumed 35 mm mounting height; a
38 mm reference caster leaves only about 0.6–1.2 mm of optical clearance. See
the [balance and clearance audit](../reports/chassis/2026-10-09/unified_skeleton_v2/BALANCE_AND_CLEARANCE.md).
Measure the actual hardware before relying on these nominal dimensions.

![Where the parts go](../reports/chassis/2026-10-09/unified_skeleton_v2/assembly_placement_guide.png)

- [Printable STL](../src/meshmerize_description/models/unified_skeleton_v2/unified_skeleton_v2.stl)
- [Slicer 3MF](../src/meshmerize_description/models/unified_skeleton_v2/unified_skeleton_v2.3mf)
- [Blender model with assembly reference](../src/meshmerize_description/models/unified_skeleton_v2/unified_skeleton_v2.blend)
- [Assembled reference view](../reports/chassis/2026-10-09/unified_skeleton_v2/assembled_reference.png)
- [Close-up of rear wheel placement](../reports/chassis/2026-10-09/unified_skeleton_v2/rear_wheel_detail.png)
- [Printable placement diagram PDF](../reports/chassis/2026-10-09/unified_skeleton_v2/assembly_placement_guide.pdf)

## Where to place the omni-directional support wheel

The plate-mounted wheel in the supplied photograph is a swivel caster. It goes
**at the rear, centred between the drive wheels, underneath the projecting rear
pad**. The opposite end, with the low rectangular frame, is the front sensor end.

Hold the caster's **flat metal plate against the underside of the blank plastic
pad**. The fork and wheel point downward. Attach the stationary plate to the
pad; leave the swivel joint, fork and wheel free to move. If using screws, mark
the purchased plate's actual holes on the blank pad and drill them. The model
does not contain predetermined holes or screw mounts. Keep attachment hardware
clear of the fork's full rotation.

The reference swivel axis is X=-90 mm, Y=0, and the pad's underside is 35 mm above
the nominal floor. That height is inherited from the earlier component layout.
After fitting the two large drive wheels, check that all three wheels touch the
same flat floor and the deck is level. If the actual caster is shorter, a spacer
between its plate and the pad lowers it. A taller caster needs a lower-height
unit or a revised pad height; verify this before fastening it. A 57 mm diameter
reference swivel area is reserved beneath the rear pad.

The team subsequently reported an approximate caster height of **30–35 mm**.
Provided this is measured from the floor to the **top of the metal plate**, V2
can retain its existing rear pad using a **0–5 mm rigid spacer** between the
plate and pad. The spacer fills the shortfall to the nominal 35 mm height:

| Actual complete caster height | Spacer thickness |
|---|---|
| 30 mm | 5 mm |
| 32.5 mm | 2.5 mm |
| 35 mm | None |

Use a firm, securely retained spacer rather than compressible foam. Without
the spacer, a 30 mm caster tilts the nose upward and the nominal optical gap
increases to roughly 6–7 mm. With the correct spacer the nominal deck is level
and the optical gap returns to 3 mm. Check the real assembled gap and wheel
contacts before running. This confirms a fit approach, not protection against
dynamic tipping. The nominal calculation is recorded in
[the caster-fit report](../reports/chassis/2026-10-09/unified_skeleton_v2/caster_fit_user_measurement.json).

## The other components

1. **Two motors:** fit into the open underside cradles beside the battery bays.
   Their output shafts point outward to the large left/right wheels. Use firm
   shims for a loose fit and tape/ties for retention. Nominal motor bodies are
   53 × 22 × 18.8 mm; actual shapes and hub seating must be checked.
2. **Batteries:** the two open central baskets receive the packs from above.
   Retain them with tape/straps. The pictured pack shapes show mechanical
   placement and do not select the electrical power arrangement.
3. **ESP32 and motor driver:** tape onto the upper deck using insulating pads.
   Keep the heatsink exposed, USB accessible and battery insertion possible.
4. **Line sensor:** attach below the two plain pads on the low front frame, with
   the optical faces pointing at the floor. Shim it to about 3 mm optical gap
   on the real assembled robot. Keep tape and supports clear of the optics.
   Thick foam tape between the pads and PCB lowers the sensor and reduces this
   gap; a higher sensor position requires changing its mounting height.

The Blender file opens on the **bare braced skeleton**. Purchased parts are
illustrative solids in separate assembly-reference scenes, and are excluded
from the printable STL. Other scenes show the print orientation, assembled
reference and rear-wheel close-up.

## Print and checks

The print remains **182 × 120 × 35 mm**. The STL is already inverted so the broad
top deck rests on the print bed; keep the exported orientation and 100% scale.
Starting settings: PLA, 0.4 mm nozzle, 0.28 mm layers, four walls, three top/bottom
layers and 20% infill. **Enable supports everywhere**, including supports that
start on the model. Select the actual printer profile before creating G-code.

The generic profile sliced without reported warnings: **about 6 h 54 min and
113 g including supports**. Those estimates depend on the printer profile.
The STL is watertight, has consistent winding and is one connected body.
Nominal geometry checks do not establish real hardware fit, support removal,
structural strength or rolling performance.

Reproduce in the existing live Blender session containing V1:

```bash
python3 scripts/run_simple_chassis_mcp.py unify_brace
python3 scripts/run_simple_chassis_mcp.py unify_brace_render
python3 scripts/run_simple_chassis_mcp.py unify_brace_check
python3 scripts/run_simple_chassis_mcp.py unify_brace_show
```

The builder preserves V1 and refuses to overwrite an existing V2 scene.
