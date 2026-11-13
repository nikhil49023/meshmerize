# Current chassis: front and back

**Superseded electronics layout:** use the newer
[hardware-aware chassis](HARDWARE_AWARE_CHASSIS.md) for the current build. The
restored support geometry described below is retained as the previous revision.

The `chassis_final` files contain the previous complete one-piece braced skeleton,
including its rear caster support and low front IR support. Wheels, batteries,
boards and sensor bodies are omitted from the current preview. All 14 corner
gussets remain. There are no predetermined screw holes, screw bosses or separate
printed modules.

![Front and back labelled](../reports/chassis/2026-10-09/chassis_final/front_back_labelled.png)

In this view, **back is upper left** and **front is lower right**:

| Part of skeleton | Where the purchased part attaches |
|---|---|
| **Red rear extension** | Caster's flat metal plate against the **underside of the rear pad**; wheel and swivel fork point down |
| **Purple lowered front frame** | IR board below its **two plain pads**, with optical faces pointing toward the floor |
| Larger central basket | Four-AAA holder; clear footprint **54 × 51 mm** |
| Narrow central basket | Rectangular 9 V battery; clear footprint **50 × 28 mm** |
| Side cradles under the deck | Two motors, with shafts pointing outward to the drive wheels |

The [underside view](../reports/chassis/2026-10-09/chassis_final/underside_mounts_labelled.png)
shows the actual floor-facing caster pad and IR pads. The labels and colours
are explanatory; the STL/3MF contain only one connected printed skeleton, with
no annotation text or arrows. The Blender file opens on the labelled bare view.

- [Printable STL](../src/meshmerize_description/models/chassis_final/chassis_final.stl)
- [Slicer 3MF](../src/meshmerize_description/models/chassis_final/chassis_final.3mf)
- [Blender model](../src/meshmerize_description/models/chassis_final/chassis_final.blend)

The caster pad is blank so you can mark/drill the real plate's holes later.
The assumed floor-to-plate height is **35 mm**. For the reported **30–35 mm**
caster, use a rigid spacer of `35 mm - actual caster height` between its metal
plate and the pad: 5 mm at 30 mm, 2.5 mm at 32.5 mm, none at 35 mm. Keep the fork
free to swivel and verify the deck is level with the real drive wheels.

The nominal IR optical gap is 3 mm with the earlier reference sensor and 67 mm
drive wheels. Check the real gap; foam between the PCB and pads lowers the
sensor. The [balance/clearance audit](../reports/chassis/2026-10-09/unified_skeleton_v2/BALANCE_AND_CLEARANCE.md)
and [caster-fit calculation](../reports/chassis/2026-10-09/unified_skeleton_v2/caster_fit_user_measurement.json)
apply to this restored V2 geometry and remain conditional on the actual parts.

Print size: **182 × 120 × 35 mm**. The STL is already inverted with the broad
deck against the print bed. Keep the exported orientation and 100% scale.
Starting profile: PLA, 0.4 mm nozzle, 0.28 mm layers, four walls, 20% infill,
**supports everywhere**. Select the actual printer profile before generating
G-code. The unchanged verified geometry's generic estimate is **6 h 54 min,
113 g including supports**. Actual printer settings affect the estimate.

The final STL and 3MF match the previously verified complete V2 exports exactly.
The STL is watertight, has consistent winding and contains one body. Physical
attachment, balance, clearance under motion and strength remain untested.

V3 is retained separately as the earlier core-only export; it lacks both
printed supports and is not the current full chassis.
