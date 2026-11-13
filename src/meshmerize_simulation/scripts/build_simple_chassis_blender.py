#!/usr/bin/env python3
"""One-piece support-free chassis, constructed in the live Blender MCP session.

Coordinates and binary STL are millimetres. X points forward from the axle,
Y points left. The printable object rests on Z=0. Prior scenes are preserved.
"""
import json
import math
from pathlib import Path
import struct

import bpy
import bmesh
from mathutils import Vector

SCENE = 'Simple_Chassis_V1_Print'
BASE = 'Simple_Chassis_V1_Base'
THICKNESS = 3.2


def prism(name, length, width, radius, bottom, height, center=(0, 0)):
    points = []
    for cx, cy, start in [(length/2-radius, width/2-radius, 0),
                           (-length/2+radius, width/2-radius, 90),
                           (-length/2+radius, -width/2+radius, 180),
                           (length/2-radius, -width/2+radius, 270)]:
        for step in range(9):
            angle = math.radians(start + step * 90/8)
            points.append((center[0]+cx+radius*math.cos(angle), center[1]+cy+radius*math.sin(angle)))
    count = len(points)
    vertices = [(x, y, bottom) for x, y in points] + [(x, y, bottom+height) for x, y in points]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
    faces += [(i, (i+1)%count, (i+1)%count+count, i+count) for i in range(count)]
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def cut(base, cutter):
    bpy.context.view_layer.objects.active = base
    base.select_set(True)
    mod = base.modifiers.new('Through_cut', 'BOOLEAN')
    mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def mesh_report(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    volume = bm.calc_volume(signed=True)
    non_manifold = sum(not edge.is_manifold for edge in bm.edges)
    unseen = set(bm.verts)
    bodies = 0
    while unseen:
        bodies += 1
        pending = [unseen.pop()]
        while pending:
            for edge in pending.pop().link_edges:
                for vertex in edge.verts:
                    if vertex in unseen:
                        unseen.remove(vertex)
                        pending.append(vertex)
    bm.to_mesh(obj.data)
    bm.free()
    bounds = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    minimum = [min(v[i] for v in bounds) for i in range(3)]
    maximum = [max(v[i] for v in bounds) for i in range(3)]
    return {'bounds_min_mm': minimum, 'bounds_max_mm': maximum,
            'size_mm': [round(maximum[i]-minimum[i], 4) for i in range(3)],
            'volume_mm3': round(volume, 2), 'solid_PLA_mass_g': round(volume*1.24/1000, 2),
            'non_manifold_edges': non_manifold, 'connected_bodies': bodies,
            'flat_bottom': abs(minimum[2]) < .0001,
            'supports_required_by_geometry': False,
            'physical_fit_or_load_test': False}


def export_stl(obj, path):
    mesh = obj.data
    mesh.calc_loop_triangles()
    with path.open('wb') as stream:
        stream.write(b'MAZE one-piece chassis; coordinates in millimetres'.ljust(80, b' '))
        stream.write(struct.pack('<I', len(mesh.loop_triangles)))
        for triangle in mesh.loop_triangles:
            vertices = [obj.matrix_world @ mesh.vertices[i].co for i in triangle.vertices]
            normal = (vertices[1]-vertices[0]).cross(vertices[2]-vertices[0]).normalized()
            values = list(normal)
            for vertex in vertices:
                values.extend(vertex)
            stream.write(struct.pack('<12fH', *values, 0))


def set_camera(scene):
    data = bpy.data.cameras.new('Simple_Chassis_Camera')
    camera = bpy.data.objects.new('Simple_Chassis_Camera', data)
    scene.collection.objects.link(camera)
    camera.location = (195, -220, 225)
    target = Vector((-20, 0, 0))
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
    data.type, data.ortho_scale, data.clip_end = 'ORTHO', 240, 2000
    scene.camera = camera
    return camera


def build(root_path):
    root = Path(root_path)
    model = root / 'src/meshmerize_description/models/simple_chassis_v1'
    report = root / 'reports/chassis/2026-10-09/simple_v1'
    model.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    # Never remove or overwrite a user's previous scene.
    if bpy.data.scenes.get(SCENE):
        raise RuntimeError('Simple chassis scene already exists; inspect before rebuilding')
    scene = bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .001
    scene.unit_settings.length_unit = 'MILLIMETERS'
    base = prism(BASE, 180, 112, 6, 0, THICKNESS, (-20, 0))
    windows = []
    for y in (-34, 34):
        windows.append({'center_mm': [-78, y], 'size_mm': [40, 20], 'radius_mm': 3})
        cut(base, prism('Rear_window', 40, 20, 3, -1, THICKNESS+2, (-78, y)))
    for y in (-29, 29):
        windows.append({'center_mm': [31, y], 'size_mm': [22, 26], 'radius_mm': 3})
        cut(base, prism('Front_window', 22, 26, 3, -1, THICKNESS+2, (31, y)))
    slots = []
    # Motor straps return through these slots and wrap around the outer edge.
    for x in (-30, -8):
        for y in (-29, 29):
            slots.append({'purpose': 'motor_tie', 'center_mm': [x, y], 'size_mm': [7, 3.6]})
    for x in (-49, -16):
        for y in (-27, 27):
            slots.append({'purpose': 'battery_tie', 'center_mm': [x, y], 'size_mm': [7, 3.6]})
    for y in (-30, 30):
        slots.append({'purpose': 'sensor_drop_attachment', 'center_mm': [49, y], 'size_mm': [9, 3.6]})
    for item in slots:
        length, width = item['size_mm']
        cut(base, prism(item['purpose'], length, width, width/2, -1, THICKNESS+2, item['center_mm']))
    # Triangulate explicitly so the exported STL and measured mesh are identical.
    bpy.context.view_layer.objects.active = base
    triangulate = base.modifiers.new('Export_triangles', 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=triangulate.name)
    material = bpy.data.materials.new('Simple_Chassis_PLA')
    material.diffuse_color = (.06, .32, .36, 1)
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (.06, .32, .36, 1)
    shader.inputs['Roughness'].default_value = .7
    base.data.materials.append(material)
    base['print_units'] = 'mm'
    base['print_orientation'] = 'broad flat underside on bed'
    base['mounting'] = 'motor straps / tape; drill solid lands for screws as needed'
    checks = mesh_report(base)
    assert checks['non_manifold_edges'] == 0 and checks['connected_bodies'] == 1
    assert checks['volume_mm3'] > 0 and checks['size_mm'] == [180.0, 112.0, 3.2]
    export_stl(base, model / 'simple_chassis_v1.stl')
    parameters = {'revision': 'simple_v1', 'units': 'mm', 'axes': 'X forward from axle; Y left; print Z=0 at bed',
                  'base_size_mm': [180, 112, THICKNESS], 'base_center_xy_mm': [-20, 0],
                  'drive_axle_x_mm': 0, 'motor_reference_centers_xy_mm': [[-15.5, -45], [-15.5, 45]],
                  'motor_reference_body_mm': [53, 22, 18.8], 'motor_lands_x_mm': [-48, 14],
                  'wheel_reference_mm': {'diameter': 67, 'width': 20, 'center_track': 142},
                  'battery_reference_center_xy_mm': [-28, 0], 'caster_reference_axis_xy_mm': [-88, 0],
                  'caster_drill_land_mm': {'x': [-106, -64], 'y': [-21, 21]},
                  'sensor_attachment_xy_mm': [[49, -30], [49, 30]],
                  'sensor_reference_optical_line_x_mm': 60, 'sensor_gap_target_mm': 3,
                  'windows': windows, 'slots': slots,
                  'unknowns': ['actual motor body / hub seating', 'caster spacer stack', 'sensor PCB-to-optical-face height', 'battery final choice'],
                  'assembly_note': 'Base only: mount motors underneath, electronics above; use rigid shims/spacers for caster and low sensor.'}
    (model / 'parameters.json').write_text(json.dumps(parameters, indent=2)+'\n')
    (report / 'mesh_validation.json').write_text(json.dumps(checks, indent=2)+'\n')
    camera = set_camera(scene)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = 'BOTH'
    scene.display.shading.background_type = 'WORLD'
    scene.world = bpy.data.worlds.new('Simple_Chassis_World')
    scene.world.color = (.12, .14, .17)
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    for obj in scene.objects:
        obj.select_set(False)
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_location = (-20, 0, 0)
                region.view_distance = 230
                region.view_rotation = camera.rotation_euler.to_quaternion()
                area.spaces.active.clip_end = 3000
    bpy.ops.wm.save_as_mainfile(filepath=str(model / 'simple_chassis_v1.blend'))
    print(json.dumps({'model': str(model), 'checks': checks}))


def render(root_path):
    root = Path(root_path)
    report = root / 'reports/chassis/2026-10-09/simple_v1'
    scene = bpy.data.scenes[SCENE]
    bpy.context.window.scene = scene
    scene.render.filepath = str(report / 'base_perspective.png')
    bpy.ops.render.render(write_still=True)
    camera = scene.camera
    previous_location, previous_rotation = camera.location.copy(), camera.rotation_euler.copy()
    camera.location = (-20, 0, 250)
    camera.rotation_euler = (0, 0, 0)
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1000
    scene.render.filepath = str(report / 'base_top.png')
    bpy.ops.render.render(write_still=True)
    camera.location, camera.rotation_euler = previous_location, previous_rotation
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    print('Rendered base_perspective.png and base_top.png')
