#!/usr/bin/env python3
"""Build only the central skeleton; omit all caster and sensor extensions."""
import importlib.util
import json
from pathlib import Path
import shutil

import bpy
import bmesh
from mathutils import Matrix

SCENE='Unified_Core_Skeleton_V3'
NAME=SCENE+'_Body'


def previous():
    path=Path(__file__).with_name('build_braced_skeleton_blender.py')
    spec=importlib.util.spec_from_file_location('core_helpers',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(root_path):
    root=Path(root_path)
    folder=root/'src/meshmerize_description/models/unified_skeleton_v3'
    report=root/'reports/chassis/2026-10-09/unified_skeleton_v3'
    folder.mkdir(parents=True,exist_ok=True)
    report.mkdir(parents=True,exist_ok=True)
    if bpy.data.scenes.get(SCENE):
        raise RuntimeError('Core skeleton V3 already exists; preserve it before rebuilding')
    v2=previous()
    v1=v2.original()
    h=v1.helpers()
    source=json.loads((root/'src/meshmerize_description/models/unified_skeleton_v1/parameters.json').read_text())
    braced=json.loads((root/'src/meshmerize_description/models/unified_skeleton_v2/parameters.json').read_text())
    active=v2.scene(SCENE,camera_position=(180,-210,170),target=(0,0,38),scale=195)
    body=h.prism(NAME,140,120,3,47,3)
    for center,clear in [((-28,0),(54,51)),((38,0),(50,28))]:
        v1.boolean(body,v1.box('Battery_opening',(*clear,8),(*center,48.5)),'DIFFERENCE')
    # Rebuild retained features rather than merely hiding the fused extensions.
    core_features=[row for row in source['features']
                   if row['name'].startswith(('Left_','Right_','AAA_','PP3_'))]
    for row in core_features:
        v1.boolean(body,v1.box(row['name'],row['size_mm'],row['center_mm']),'UNION')
    for label,cx,length,width,floor_z,thickness in [
        ('AAA',-28,58,55,31,3),('PP3',38,54,32,28.5,2.5)]:
        floor=v1.box(label+'_open_floor',(length,width,thickness),(cx,0,floor_z+thickness/2))
        for xx in (cx-length/4,cx+length/4):
            v1.boolean(floor,v1.box('Floor_window',(length/2-8,width-10,8),(xx,0,floor_z+thickness/2)),'DIFFERENCE')
        v1.boolean(body,floor,'UNION')
    gussets=[row for row in braced['gussets'] if row['name'].startswith('Motor_')]
    for row in gussets:
        v1.boolean(body,v2.triangle(row['name'],row['right_triangle_points_mm'],row['thickness_mm'],row['plane'],row['offset_mm']),'UNION')
    for yy in (-29,29):
        v1.boolean(body,v1.box('Encoder_clearance',(36,6,6),(0,yy,48.5)),'DIFFERENCE')
    bm=bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0001)
    for vertex in list(bm.verts):
        if not vertex.link_faces:
            bm.verts.remove(vertex)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(body.data)
    bm.free()
    body.data.materials.append(v2.material('Core_Skeleton_PLA',(.05,.38,.43)))
    body['design']='Central skeleton only: no rear caster arm and no front sensor frame'
    body['right_triangle_gussets']=len(gussets)
    body['caster_extension']=False
    body['sensor_extension']=False
    body['screw_mounts']=False
    assembly=h.mesh_report(body)
    assembly.pop('supports_required_by_geometry',None)
    assert assembly['connected_bodies']==1 and assembly['non_manifold_edges']==0 and assembly['volume_mm3']>0
    assert all(abs(a-b)<.01 for a,b in zip(assembly['size_mm'],[140,120,26.2]))
    # Removal checks: no material outside the central deck or below its core supports.
    assert assembly['bounds_min_mm'][0]>=-70.0001 and assembly['bounds_max_mm'][0]<=70.0001
    assert assembly['bounds_min_mm'][2]>=23.7999
    print_scene=v2.scene(SCENE+'_Print',camera_position=(180,-210,170),target=(0,0,13),scale=195)
    printable=v2.copy_body(body,'Unified_Core_Skeleton_V3_Print')
    printable.matrix_world=Matrix(((1,0,0,0),(0,-1,0,0),(0,0,-1,50),(0,0,0,1))) @ body.matrix_world
    checks=h.mesh_report(printable)
    checks.update(supports_required_by_geometry=True,print_orientation='inverted: top deck against bed',
                  caster_extension=False,sensor_extension=False,no_screw_mounts_or_module_interfaces=True,
                  right_triangle_gussets=len(gussets))
    assert checks['flat_bottom'] and checks['connected_bodies']==1 and checks['non_manifold_edges']==0
    h.export_stl(printable,folder/'unified_skeleton_v3.stl')
    (report/'mesh_validation.json').write_text(json.dumps({'assembly':assembly,'print':checks},indent=2)+'\n')
    parameters={'revision':'unified_skeleton_v3','units':'mm','source_layout':'central core of unified_skeleton_v2',
                'deck_size_mm':[140,120,3],'overall_print_size_mm':checks['size_mm'],'single_printed_body':True,
                'retained':['central deck','open underside motor cradles','two battery baskets','four motor corner gussets'],
                'removed':['rear caster neck, webs, pad and root gussets','front sensor posts, rails, pads and gussets'],
                'caster_extension':False,'sensor_extension':False,'screw_mounts':False,'separate_printed_modules':0,
                'motor_centers_mm':source['motor_centers_mm'],'motor_reference_body_mm':source['motor_reference_body_mm'],
                'battery_internal_clearance_mm':source['battery_internal_clearance_mm'],
                'encoder_clearance':source['encoder_clearance'],'gussets':gussets,
                'balance_and_sensor_clearance_status':'Earlier V2 caster/sensor positioning and balance results do not apply to this core-only geometry.'}
    (folder/'parameters.json').write_text(json.dumps(parameters,indent=2)+'\n')
    shutil.copyfile(root/'src/meshmerize_description/models/unified_skeleton_v2/print_settings.ini',folder/'print_settings.ini')
    bpy.context.window.scene=active
    for obj in active.objects:
        obj.select_set(False)
    body.select_set(True)
    bpy.context.view_layer.objects.active=body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL'
                space.region_3d.view_location=(0,0,38)
                space.region_3d.view_distance=205
                space.region_3d.view_rotation=active.camera.rotation_euler.to_quaternion()
                space.clip_end=3000
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'unified_skeleton_v3.blend'))
    print(json.dumps(checks))


def render(root_path):
    root=Path(root_path)
    report=root/'reports/chassis/2026-10-09/unified_skeleton_v3'
    for suffix,filename in [('', 'core_skeleton.png'),('_Print','print_orientation.png')]:
        active=bpy.data.scenes[SCENE+suffix]
        bpy.context.window.scene=active
        active.render.filepath=str(report/filename)
        bpy.ops.render.render(write_still=True)
    bpy.context.window.scene=bpy.data.scenes[SCENE]
    print('Rendered central skeleton: caster and front sensor extensions physically omitted')
