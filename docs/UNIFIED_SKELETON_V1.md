# Earlier modular chassis, rebuilt as one skeleton

**Superseded by [the braced V2 with placement diagrams](UNIFIED_SKELETON_V2.md).**
This preserved version retains the earlier layout's
motor supports, two lowered battery baskets, low front sensor frame and rear
caster extension, joined into **one connected printed body**. There are no
screw bosses, nut pockets, PCB standoffs, removable clamps or module interfaces.
Purchased parts attach using tape/ties; drill the blank surfaces only if needed.

- [Printable STL](../src/meshmerize_description/models/unified_skeleton_v1/unified_skeleton_v1.stl)
- [Editable 3MF](../src/meshmerize_description/models/unified_skeleton_v1/unified_skeleton_v1.3mf)
- [Native Blender model](../src/meshmerize_description/models/unified_skeleton_v1/unified_skeleton_v1.blend)
- [Assembly preview](../reports/chassis/2026-10-09/unified_skeleton_v1/skeleton_assembly.png)
- [Print orientation preview](../reports/chassis/2026-10-09/unified_skeleton_v1/print_orientation.png)

## Print

The print measures **182 × 120 × 35 mm**. The STL is already inverted, with the
broad top deck against the bed and the motor locators/baskets/sensor frame
growing upward. **Do not turn the STL upright for printing.** Import at 100% scale.
A 200 × 200 mm bed accommodates the model and the supplied 2 mm brim.

Starting profile: PLA, 0.4 mm nozzle, **0.28 mm layers**, four walls, three top
and bottom layers, 20% infill. **Enable supports on the model as well as the bed**
for the battery-floor bars, sensor-frame bridges and caster pad. The included
generic profile uses snug supports with a 0.2 mm contact gap. Use your actual
printer's PLA temperatures, machine settings and start/end code. Remove supports
through the open baskets and frame. G-code in the inspection report is not a
printer-specific deliverable.

The supplied generic profile sliced successfully with no reported warnings:
**about 6 h 30 min and 111 g of PLA including supports**. Your printer profile
will change those estimates. The exported STL is watertight and contains one
connected body; these checks do not establish the fit of the physical parts.

## Fit the components

1. Push the motors into their **open underside cradles**, with their output
   shafts at the common axle line. The rear stops and side cheeks locate the
   bodies; tape/ties retain them. There are no separate lower clamps. The shaft
   areas remain open, including inboard encoder clearances. Nominal bodies are
   53 × 22 × 18.8 mm; use firm shims if the real motors are smaller. Fit the real
   hubs and verify wheel clearance before securing the motors.
2. Insert the AAA holder and rectangular battery into their open baskets from
   above and tape/strap them. The battery positions are retained for layout
   flexibility; they do not prescribe a final electrical power arrangement.
3. Tape the ESP32, driver and other electronics above the side frame using
   insulating pads. Keep pins clear of plastic, USB accessible and the heatsink
   exposed. The top frame replaces the previous separate electronics carriers.
4. Tape the line sensor **below the two plain pads on the front U-frame**. The
   sensing line is nominally 60 mm ahead of the axle. Fit/shim it until its
   optical faces are about 3 mm above the real floor. Leave optics unobstructed.
5. Attach the caster beneath the blank rear pad. Its nominal mounting face is
   35 mm above the floor, at X=-90 mm, matching the earlier layout. Mark/drill
   from its actual plate if screws are needed; none are predefined in the model.

Assembly coordinates retain X forward from the axle, Y left, Z above the floor.
The main deck is 140 × 120 × 3 mm, with underside at Z=47 mm. Nominal motor
centres are at Y=±45 mm; the previous 67 × 20 mm wheels have a reference centre
track of 142 mm. Confirm these against actual hub seating. The STL's Z=0 instead
means the print bed. Both assembly and print scenes are in the Blender file.

The earlier modular and flat-base models remain preserved. Geometry and slicing
checks establish one watertight connected body and printable toolpaths; physical
motor fit, support removal, sensor gap and a rolling test still need checking.

Rebuild using the existing live Blender MCP:

```bash
python3 scripts/run_simple_chassis_mcp.py unify
python3 scripts/run_simple_chassis_mcp.py unify_render
```

The builder creates a separate scene and refuses to overwrite an existing
unified scene. Source is in `src/meshmerize_simulation/scripts/`; model resources
are installed by `meshmerize_description`'s existing models-directory rule.
