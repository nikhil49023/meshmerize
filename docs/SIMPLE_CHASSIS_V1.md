# Simple chassis V1 — urgent single-base build

This flat-base interpretation was superseded by the requested
[unified version of the earlier modular layout](UNIFIED_SKELETON_V1.md).
Use that version for the current build. These files are preserved as an alternative.

Print **one part**: [simple_chassis_v1.stl](../src/meshmerize_description/models/simple_chassis_v1/simple_chassis_v1.stl).
The [3MF](../src/meshmerize_description/models/simple_chassis_v1/simple_chassis_v1.3mf) records millimetre units;
the [Blender file](../src/meshmerize_description/models/simple_chassis_v1/simple_chassis_v1.blend) is editable.
The [mounting drawing](../src/meshmerize_description/models/simple_chassis_v1/mounting_layout.pdf)
shows front, axle and attachment areas. This design replaces the modular assembly
for the urgent build; the earlier files are preserved.

## Print now

- Base: **180 × 112 × 3.2 mm**, with rounded corners, four material-saving windows,
  a broad solid motor belt and ten strap / mounting slots.
- Place the **broad flat underside on the bed**, at 100% scale. Verify the imported
  dimensions before slicing. No support is required by this geometry.
- Starting profile: PLA, 0.4 mm nozzle, 0.2 mm layers, four walls, four top/bottom
  layers, 20% rectilinear infill. Use the actual printer's PLA temperatures,
  acceleration, start/end code and normal reliable speeds. A 2 mm brim is optional.
- A 200 × 200 mm bed accommodates this orientation. The part itself requires
  180 × 112 mm; include the brim and your printer's margins when checking fit.
- Do not scale the STL to fit a smaller bed: scaling also changes mounting
  clearances. The native builder keeps the dimensions editable.

## Attach the parts

Coordinates are millimetres: X forward from the wheel axle, Y left. The plate
extends from X=-110 to +70 and Y=-56 to +56. The STL's Z=0 is the print bed,
not the assembled robot's floor.

1. **Motors underneath the solid middle belt.** Align both output shafts on the
   X=0 axle line, and keep them parallel. The illustrative BO bodies are centred
   at X=-15.5, Y=±45. Use two cable ties per motor through its inner slots at
   X=-30/-8, Y=±29, wrapping around the outer plate edge and below the motor.
   A thin firm pad takes up uneven body shapes. Tape can assist positioning;
   ties or screws must keep each motor from twisting under torque. Drill actual
   motor screw positions into the solid land if preferred. Do not obstruct shafts.
2. **Wheels outside the plate.** With the previous 67 × 20 mm wheels and a nominal
   142 mm centre track, the plate has 5 mm lateral clearance from each inner tyre
   face. This is a layout assumption: seat the actual hubs and turn the wheels
   by hand before powering. Move motors inward / outward as their actual shafts
   allow. Measure the resulting wheel track for the firmware later.
3. **Caster under the solid rear centre.** Suggested swivel axis: X=-88, Y=0.
   Keep mounting screws in the blank rear land, approximately X=-106..-64,
   Y=-21..+21. Mark and drill from the real metal mounting plate. Use rigid
   spacers / washers to make the chassis level. The earlier nominal 35 mm caster
   height and ~43 mm plate underside imply about 8 mm of spacer; adjust this
   after fitting the motors. Confirm full caster swivel and floor clearance.
4. **Battery above the middle, slightly behind the axle.** Start around X=-28,
   Y=0. Battery strap slots are at X=-49/-16, Y=±27. Shift the pack along the
   solid area as needed. Keep both wheels and the rear caster in contact with
   the floor; the robot must not tip forward when released.
5. **ESP32 and driver above the front frame.** Use insulating spacers or firm
   foam pads on the solid rails, with tape/ties clear of pins, USB and the
   heatsink. The windows also provide wire access. No PCB hole pattern is assumed.
6. **Sensor below the front, close to the floor.** The two 9 × 3.6 mm front slots
   are centred at X=49, Y=±30. They accept M3 screws with washers or ties for a
   simple drop mount. Long screws with rigid spacers, or a stiff bent strip fixed
   to the plate, can carry the sensor. Adjust the drop until the **optical faces**
   are about 3 mm above the actual floor. A sensor taped at deck height will not
   read the track reliably. Keep tape off the optics and adjustment pots.

The base deliberately leaves motor contours, PCB patterns, battery type and the
sensor/caster spacer stacks to direct fitting. It contains no fitted clamps or
fixed-height sensor tower. Screws added later should use washers; support the
plastic while drilling and keep holes clear of slot ends and thin edges.

## Delivered checks and reproduction

The live Blender MCP build creates a separate scene and preserves the previous
models. Geometry checks and independent inspection of the exported STL confirm
one connected watertight body, consistent winding, positive volume and the
specified dimensions. The solid-PLA volume corresponds to about 68.2 g;
actual slicer mass depends on the profile. These are geometry checks, not a
physical load or rolling test. The complete assembled envelope depends on
hub seating, attachments and wiring.

From the workspace root, with Blender's existing MCP listener active:

```bash
python3 scripts/run_simple_chassis_mcp.py build
python3 scripts/run_simple_chassis_mcp.py render
python3 src/meshmerize_simulation/scripts/validate_simple_chassis.py
```

The builder refuses to overwrite an existing simple-chassis scene. Inspection
and renders are saved in `reports/chassis/2026-10-09/simple_v1/`; model resources
are in `src/meshmerize_description/models/simple_chassis_v1/`.
