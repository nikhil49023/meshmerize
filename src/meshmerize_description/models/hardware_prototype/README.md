# Adjustable hardware prototype

`prototype.scad` is a layout and universal slotted base, **not a final fitted chassis**.
It preserves the existing imported robot model. Defaults use the reported 67 mm
wheel diameter and 20 mm tread width. The 130 mm wheel track, 150 × 100 × 3 mm
base and 60 mm sensor offset are study dimensions, not measurements.

Open the file in OpenSCAD; use `part="layout"` for the assembly preview.
Export `part="base"` and `part="sensor_slide"` only after checking physical
motor clearance, shaft alignment, caster mounting and sensor board dimensions.
The layout intentionally has no guessed motor/sensor screw pattern. Attach
components with measured clamps/straps; screws and an adjustable standoff are
needed to attach the sensor slide. This assembly is not a rigid fitted motor mount.

The sensor carrier is a generic 18 mm fore/aft × 60 mm lateral strip. Its fit to the actual RLS board
is unknown. Change its dimensions after measurement. Mount optical emitters
roughly 3 mm above the track initially, then test 2–6 mm. Height is measured at
the emitter, not the PCB underside. Account for wheel radius, axle-to-base
height and standoff length; the preview does not resolve those dimensions.

`part="gauges"` exports five 20 × 10 mm gauge blocks of heights 2, 3, 4, 5 and
6 mm. `generate_height_gauges.py` produces these standalone STL files without
requiring OpenSCAD. They are appropriate first print trials; measure the printed
heights in the lab. These are reference blocks, not precision calibrated gauges.

Keep the battery near the axle and low, with its centre of mass inside the
two-wheel/caster support triangle. Check wheel loading, caster drag and stability
under braking on the rolling rig. Final motor mounts must resist gearbox movement
and axle misalignment; use measured mounting geometry before the final print.

Outside wheel width is `wheel_track + wheel_width`. Choose the narrowest track
that actually accommodates the gearboxes, wheel clearance and stable support.
Do not assume the illustrated 130 mm fits your motors. Keep the existing tyres.

OpenSCAD export examples, after dimensional checks:

```bash
openscad -D 'part="base"' -o /tmp/prototype_base.stl prototype.scad
openscad -D 'part="sensor_slide"' -o /tmp/sensor_slide.stl prototype.scad
```

OpenSCAD is not installed in the current environment. Source and layout are
provided; final-base STL export awaits actual measurements and CAD rendering.
