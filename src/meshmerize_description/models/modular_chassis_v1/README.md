# Modular chassis V1

18 printable component-mounting modules with M3 screws/captive nuts, plus a
separate M3 fit coupon. Use `modular_chassis_v1.blend` for the assembled chassis
and `modular_chassis_v1_exploded.blend` for the exploded structure.

STLs are in millimetres under `stl_prototypes/`. Print the fit coupon and one
motor pod/clamp first. Each part fits a 200 mm bed; review overhangs and supports
in your slicer. Physical fit has not yet been tested.

Read `ASSEMBLY_GUIDE.md` in the packaged archive or the workspace's
[assembly guide](../../../../docs/MODULAR_CHASSIS_V1.md).
`parameters.json` records supplied dimensions and nominal poses;
`parts_manifest.json` records part dimensions and screw interfaces;
`fasteners.csv` records hardware counts.

The native viewport hides purchased-component envelopes so the physical chassis
and fasteners are clear. Reveal `MV1_components` objects to inspect fit references.
The motor overall length and specified face offsets differ in the catalog;
the removable clamp follows the supplied 53 mm face-to-face body coordinates.
