# Central skeleton V3

**Preserved core-only version. Use [the current full skeleton](FINAL_CHASSIS.md)
for the restored caster and IR supports.** This is the central body from the earlier
modular layout, rebuilt as **one connected printed skeleton** measuring
**140 × 120 × 26.2 mm**.

Retained: the central deck, open underside motor cradles, two battery baskets
and four right-angle triangular braces at the motor-support corners.

Removed from the actual mesh: the complete rear caster arm, mounting pad and
arm braces, and the complete lowered front IR sensor frame, posts, rails,
tape pads and frame braces. No wheels, electronic components, screw bosses or
separate mounting modules are in the current core scene or print export.

![Central skeleton](../reports/chassis/2026-10-09/unified_skeleton_v3/core_skeleton.png)

- [Printable STL](../src/meshmerize_description/models/unified_skeleton_v3/unified_skeleton_v3.stl)
- [Slicer 3MF](../src/meshmerize_description/models/unified_skeleton_v3/unified_skeleton_v3.3mf)
- [Blender model](../src/meshmerize_description/models/unified_skeleton_v3/unified_skeleton_v3.blend)
- [Print orientation](../reports/chassis/2026-10-09/unified_skeleton_v3/print_orientation.png)

The Blender file opens on the bare central skeleton. The STL is already inverted
with the broad top deck against the bed. Import at 100% scale and keep that
orientation. Starting profile: PLA, 0.4 mm nozzle, 0.28 mm layers, four walls,
three top/bottom layers, 20% infill and **supports everywhere**. Select the actual
printer profile before producing G-code.

Motor reference bodies remain 53 × 22 × 18.8 mm. The basket clearances remain
54 × 51 mm and 50 × 28 mm. The team confirmed one four-AAA battery case and one
rectangular 9 V battery:

| Basket | Selected physical pack | Clear footprint |
|---|---|---|
| Larger, nearly square basket | Four-AAA case | 54 × 51 mm |
| Smaller, narrow basket | Rectangular 9 V / PP3 | 50 × 28 mm |

These are open-top baskets. The earlier reference AAA holder measures
53 × 50 × 12 mm and the PP3 measures 48.5 × 26.5 × 17.5 mm. The real AAA case
must be compared against the clear footprint because case shapes vary. Retain
the packs using tape/straps, leaving room for their leads and battery clip.
These dimensions describe physical accommodation and do not establish an
electrical power configuration.

Additional sensor types and sizes are not yet specified. The upper deck remains
plain for small add-ons using insulating pads and tape/ties. Sensor placement
also depends on the direction and clearance each sensor needs; no dedicated
sensor mounts or extensions have been added.

Real components can be retained with tape/ties and firm shims as needed.
Caster and sensor attachment are left for the team's
assembly. The earlier V2 balance and optical-gap calculations assumed the
removed supports, and do not describe this core-only geometry.

The geometry check establishes one connected body with zero non-manifold
edges. Physical component fit and loading have not been tested. Previous
versions remain preserved separately.

Independent STL checks confirm watertightness, consistent winding and one body.
The generic profile sliced with no reported warnings: **about 4 h 42 min and
81 g including supports**. Your actual printer profile will change the estimates.

Build through the live Blender MCP:

```bash
python3 scripts/run_simple_chassis_mcp.py unify_core
python3 scripts/run_simple_chassis_mcp.py unify_core_render
```
