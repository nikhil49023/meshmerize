#!/usr/bin/env python3
"""Earlier modular layout rebuilt as one screw-free, open, printed skeleton."""
import importlib.util
import json
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

SCENE = 'Unified_Modular_Skeleton_V1'
NAME = 'Unified_Modular_Skeleton_V1_Body'


def helpers():
    path = Path(__file__).with_name('build_simple_chassis_blender.py')
    spec = importlib.util.spec_from_file_location('skeleton_helpers', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def box(name, size, center):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def boolean(body, tool, operation):
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = body
    mod = body.modifiers.new(operation, 'BOOLEAN')
    mod.operation, mod.solver, mod.object = operation, 'EXACT', tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def build(root_path):
    root = Path(root_path)
    model = root / 'src/meshmerize_description/models/unified_skeleton_v1'
    report = root / 'reports/chassis/2026-10-09/unified_skeleton_v1'
    model.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    if bpy.data.scenes.get(SCENE):
        raise RuntimeError('Unified skeleton already exists; preserve it before rebuilding')
    scene = bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = scene
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    scene.unit_settings.length_unit = 'MILLIMETERS'
    h = helpers()
    body = h.prism(NAME, 140, 120, 3, 47, 3)
    # Original two lowered battery bays, with unobstructed insertion from above.
    for center, clear in [((-28, 0), (54, 51)), ((38, 0), (50, 28))]:
        boolean(body, box('Battery_opening', (*clear, 8), (*center, 48.5)), 'DIFFERENCE')
    features = []
    def add(name, size, center):
        boolean(body, box(name, size, center), 'UNION')
        features.append({'name': name, 'size_mm': size, 'center_mm': center})
    # Fixed open-bottom motor locators. The axle region stays open, including
    # the inboard encoder-disc reservation. Tape/ties replace lower clamps.
    for side, label in [(1, 'Left'), (-1, 'Right')]:
        y = side * 45
        add(label+'_motor_roof', (70, 28, 4.2), (-15.5, y, 45.1))
        for yy in (side*32.3, side*57.7):
            add(label+'_rear_motor_cheek', (24.8, 2.6, 19.4), (-30.4, yy, 33.5))
        add(label+'_rear_motor_stop', (2.6, 28, 19.4), (-44.1, y, 33.5))
        add(label+'_front_outer_locator', (5, 2.6, 19.4), (10, side*57.7, 33.5))
    # Low baskets use only plain walls and open floors, without ears, bosses,
    # screw columns, nut pockets or holder-specific mounting patterns.
    for label, cx, length, width, floor_z, thickness in [
        ('AAA', -28, 58, 55, 31, 3), ('PP3', 38, 54, 32, 28.5, 2.5)]:
        floor = box(label+'_open_floor', (length, width, thickness), (cx, 0, floor_z+thickness/2))
        for xx in (cx-length/4, cx+length/4):
            boolean(floor, box('Floor_lightening_window', (length/2-8, width-10, 8), (xx, 0, floor_z+thickness/2)), 'DIFFERENCE')
        boolean(body, floor, 'UNION')
        wall_bottom = floor_z+thickness-.2
        height = 47.2-wall_bottom
        for yy in (-width/2+1, width/2-1):
            add(label+'_side_wall', (length, 2, height), (cx, yy, wall_bottom+height/2))
        for xx in (cx-length/2+1, cx+length/2-1):
            add(label+'_end_wall', (2, width, height), (xx, 0, wall_bottom+height/2))
    # Fixed front U-frame in the same low sensor location as modular V1.
    # No rear crossbar across the battery bay; board pads remain accessible.
    for side in (-1, 1):
        for xx in (30, 68):
            add('Sensor_drop_post', (4, 4, 32.2), (xx, side*38, 33.9))
        add('Sensor_side_rail', (42, 4, 3), (49, side*38, 16.5))
        add('Sensor_plain_tape_pad', (12, 12, 3), (49, side*32, 16.5))
    add('Sensor_front_crossbar', (4, 80, 3), (68, 0, 16.5))
    # Original rear caster position / mounting height, now a welded extension.
    # Both ends remain open so any slicer support inside the neck is removable.
    add('Caster_top_neck', (52, 40, 3), (-86, 0, 48.5))
    for yy in (-18.5, 18.5):
        add('Caster_side_web', (52, 3, 12.2), (-86, yy, 43.9))
    add('Caster_plain_mounting_pad', (42, 38, 3), (-90, 0, 36.5))
    # Cut after fusing the supports so their roofs also respect the clearance.
    for y in (-29, 29):
        boolean(body, box('Encoder_clearance', (36, 6, 6), (0, y, 48.5)), 'DIFFERENCE')
    bpy.context.view_layer.objects.active = body
    triangulate = body.modifiers.new('STL_triangles', 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=triangulate.name)
    body['design'] = 'Original modular layout, one connected skeleton; tape/tie retention'
    body['screw_mounts'] = False
    body['motor_cavity_nominal_mm'] = [54.8, 22.8, 19.4]
    assembly = h.mesh_report(body)
    assembly.pop('supports_required_by_geometry', None)
    assert assembly['connected_bodies'] == 1 and assembly['non_manifold_edges'] == 0 and assembly['volume_mm3'] > 0
    # A separate print scene holds the same body turned upside down, top deck
    # on the bed. Export only that one object, never the reference components.
    print_scene = bpy.data.scenes.new(SCENE+'_Print')
    print_scene.unit_settings.system, print_scene.unit_settings.scale_length = 'METRIC', .001
    print_scene.unit_settings.length_unit = 'MILLIMETERS'
    print_body = body.copy()
    print_body.data = body.data.copy()
    print_body.name = 'Unified_Skeleton_Print_Orientation'
    print_scene.collection.objects.link(print_body)
    print_body.matrix_world = Matrix(((1,0,0,0), (0,-1,0,0), (0,0,-1,50), (0,0,0,1))) @ body.matrix_world
    print_checks = h.mesh_report(print_body)
    print_checks['supports_required_by_geometry'] = True
    print_checks['print_orientation'] = 'inverted: broad top deck against bed'
    print_checks['no_screw_mounts_or_module_interfaces'] = True
    assert print_checks['flat_bottom'] and print_checks['connected_bodies'] == 1
    h.export_stl(print_body, model/'unified_skeleton_v1.stl')
    (report/'mesh_validation.json').write_text(json.dumps({'assembly': assembly, 'print': print_checks}, indent=2)+'\n')
    parameters = {'revision': 'unified_skeleton_v1', 'source_layout': 'modular_chassis_v1', 'units': 'mm',
                  'deck_size_mm': [140, 120, 3], 'deck_bottom_above_floor_mm': 47,
                  'overall_print_size_mm': print_checks['size_mm'], 'single_printed_body': True,
                  'motor_centers_mm': [[-15.5,-45,33.5], [-15.5,45,33.5]],
                  'motor_reference_body_mm': [53,22,18.8], 'wheel_reference_mm': [67,20,142],
                  'motor_retention': 'Open bottom; tape/ties, no separate clamps or screw bosses',
                  'encoder_clearance': '36 × 6 mm openings at X=0, Y=±29; no screw holes',
                  'battery_internal_clearance_mm': {'AAA': [54,51,13], 'PP3': [50,28,16]},
                  'sensor_reference_center_mm': [49,0,9], 'sensor_optical_line_x_mm': 60,
                  'sensor_pad_underside_mm': 15, 'sensor_gap_target_mm': 3,
                  'caster_axis_mm': [-90,0], 'caster_mounting_face_above_floor_mm': 35,
                  'electronics': 'Tape onto the existing top frame using insulating pads; no board-specific supports',
                  'screw_mounts': False, 'nut_pockets': False, 'separate_printed_modules': 0,
                  'features': features,
                  'fit_notes': ['Motor shape and hub seating must be tried against real parts', 'Shim/tape sensor to set actual optical gap', 'Mark/drill the caster pad only if needed for its real plate']}
    (model/'parameters.json').write_text(json.dumps(parameters, indent=2)+'\n')
    material = bpy.data.materials.new('Unified_Skeleton_PLA')
    material.diffuse_color = (.05,.38,.43,1)
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (.05,.38,.43,1)
    shader.inputs['Roughness'].default_value = .6
    for obj in (body, print_body):
        obj.data.materials.clear()
        obj.data.materials.append(material)
    for active_scene in (scene, print_scene):
        camera_data = bpy.data.cameras.new(active_scene.name+'_Camera')
        camera = bpy.data.objects.new(active_scene.name+'_Camera', camera_data)
        active_scene.collection.objects.link(camera)
        camera.location = (190,-230,210)
        target = Vector((-20,0,30 if active_scene == scene else 17))
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera_data.type, camera_data.ortho_scale, camera_data.clip_end = 'ORTHO', 240, 2000
        active_scene.camera = camera
        try:
            active_scene.render.engine = 'BLENDER_WORKBENCH'
        except TypeError as error:
            raise RuntimeError(f'Workbench is unavailable: {error}')
        active_scene.display.shading.light = 'STUDIO'
        active_scene.display.shading.color_type = 'MATERIAL'
        active_scene.display.shading.show_shadows = True
        active_scene.display.shading.show_cavity = True
        active_scene.display.shading.cavity_type = 'BOTH'
        active_scene.render.resolution_x, active_scene.render.resolution_y = 1500,1100
        active_scene.render.resolution_percentage = 100
        active_scene.render.image_settings.file_format = 'PNG'
    bpy.context.window.scene = scene
    for obj in scene.objects:
        obj.select_set(False)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_location, region.view_distance = (-20,0,32), 235
                region.view_rotation = scene.camera.rotation_euler.to_quaternion()
                area.spaces.active.clip_end = 3000
    bpy.ops.wm.save_as_mainfile(filepath=str(model/'unified_skeleton_v1.blend'))
    print(json.dumps({'one_connected_skeleton': True, 'print': print_checks}))


def refine(root_path):
    """Apply the encoder clearances to the already-built first revision."""
    root = Path(root_path)
    model = root/'src/meshmerize_description/models/unified_skeleton_v1'
    report = root/'reports/chassis/2026-10-09/unified_skeleton_v1'
    bpy.context.window.scene = bpy.data.scenes[SCENE]
    body = bpy.data.objects[NAME]
    for y in (-29,29):
        boolean(body, box('Encoder_clearance', (36,6,6), (0,y,48.5)), 'DIFFERENCE')
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
    bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=.0001)
    for vertex in list(bm.verts):
        if not vertex.link_faces:
            bm.verts.remove(vertex)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(body.data)
    bm.free()
    h = helpers()
    print_body = bpy.data.objects['Unified_Skeleton_Print_Orientation']
    print_body.data = body.data.copy()
    assembly, printing = h.mesh_report(body), h.mesh_report(print_body)
    (report/'refinement_diagnostic.json').write_text(json.dumps(printing,indent=2)+'\n')
    assembly.pop('supports_required_by_geometry', None)
    printing.update(supports_required_by_geometry=True, print_orientation='inverted: broad top deck against bed',
                    no_screw_mounts_or_module_interfaces=True)
    assert printing['connected_bodies'] == 1 and printing['non_manifold_edges'] == 0 and printing['flat_bottom']
    h.export_stl(print_body, model/'unified_skeleton_v1.stl')
    (report/'mesh_validation.json').write_text(json.dumps({'assembly':assembly,'print':printing},indent=2)+'\n')
    params = json.loads((model/'parameters.json').read_text())
    params['encoder_clearance'] = '36 × 6 mm openings at X=0, Y=±29; no screw holes'
    (model/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(model/'unified_skeleton_v1.blend'))
    print(json.dumps(printing))


def render(root_path):
    root = Path(root_path)
    report = root/'reports/chassis/2026-10-09/unified_skeleton_v1'
    for suffix, filename in [('', 'skeleton_assembly.png'), ('_Print', 'print_orientation.png')]:
        scene = bpy.data.scenes[SCENE+suffix]
        bpy.context.window.scene = scene
        scene.render.filepath = str(report/filename)
        bpy.ops.render.render(write_still=True)
    bpy.context.window.scene = bpy.data.scenes[SCENE]
    print('Rendered unified assembly and inverted print orientation')
