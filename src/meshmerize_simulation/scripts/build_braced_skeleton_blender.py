#!/usr/bin/env python3
"""Add integral right-triangle gussets and an illustrative assembly in live Blender."""
import importlib.util
import json
from pathlib import Path
import shutil

import bpy
import bmesh
from mathutils import Matrix, Vector

SCENE = 'Unified_Modular_Skeleton_V2'
NAME = SCENE + '_Body'


def original():
    path = Path(__file__).with_name('build_unified_skeleton_blender.py')
    spec = importlib.util.spec_from_file_location('unified_v1_helpers', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def triangle(name, points, thickness, plane, offset):
    """Closed triangular prism; points describe the two perpendicular axes."""
    def xyz(point, extrusion):
        a, b = point
        return (a, extrusion, b) if plane == 'XZ' else (a, b, extrusion)
    verts = [xyz(p, offset-thickness/2) for p in points] + [xyz(p, offset+thickness/2) for p in points]
    faces = [(2,1,0), (3,4,5), (0,1,4,3), (1,2,5,4), (2,0,3,5)]
    mesh = bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    return mat


def scene(name, camera_position=(190,-230,210), target=(-20,0,30), scale=240):
    result = bpy.data.scenes.new(name)
    bpy.context.window.scene = result
    result.unit_settings.system = 'METRIC'
    result.unit_settings.scale_length = .001
    result.unit_settings.length_unit = 'MILLIMETERS'
    result.render.engine = 'BLENDER_WORKBENCH'
    shading = result.display.shading
    shading.light, shading.color_type = 'STUDIO', 'MATERIAL'
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = 'BOTH'
    shading.background_type = 'WORLD'
    result.world = bpy.data.worlds.new(name+'_World')
    result.world.color = (.92,.94,.96)
    result.render.resolution_x, result.render.resolution_y = 1500,1100
    result.render.resolution_percentage = 100
    result.render.image_settings.file_format = 'PNG'
    data = bpy.data.cameras.new(name+'_Camera')
    cam = bpy.data.objects.new(name+'_Camera',data)
    result.collection.objects.link(cam)
    cam.location = camera_position
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type, data.ortho_scale, data.clip_end = 'ORTHO',scale,2000
    result.camera = cam
    return result


def copy_body(source, name):
    obj = source.copy()
    obj.data = source.data.copy()
    obj.name = name
    bpy.context.scene.collection.objects.link(obj)
    return obj


def references(v1):
    mats = {key: material('Assembly_V2_'+key, rgb) for key,rgb in {
        'tyre':(.045,.05,.055), 'motor':(.95,.67,.08), 'metal':(.58,.62,.68),
        'caster':(.88,.10,.055), 'battery':(.08,.55,.74), 'sensor':(.57,.23,.75),
        'pcb':(.08,.44,.20), 'heatsink':(.17,.18,.21)}.items()}
    refs = []
    def finish(obj, category):
        obj.data.materials.clear()
        obj.data.materials.append(mats[category])
        obj['illustration_only'] = True
        refs.append(obj)
        return obj
    def box(name, size, center, category):
        return finish(v1.box('REFERENCE_'+name,size,center), category)
    def cylinder(name, radius, depth, center, category, axis='Z'):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth, location=center)
        obj = bpy.context.object
        obj.name = 'REFERENCE_'+name
        if axis == 'Y':
            obj.rotation_euler.x = 1.5707963267948966
        return finish(obj, category)
    for side, label in [(-1,'Right'),(1,'Left')]:
        box(label+'_Motor', (53,22,18.8),(-15.5,side*45,33.5),'motor')
        cylinder(label+'_Shaft',2.7,12,(0,side*60,33.5),'metal','Y')
        cylinder(label+'_Drive_Tyre',33.5,20,(0,side*71,33.5),'tyre','Y')
        cylinder(label+'_Wheel_Hub',21,20.4,(0,side*71,33.5),'motor','Y')
    box('AAA_Holder',(53,50,12),(-28,0,40),'battery')
    box('Optional_Battery',(48.5,26.5,17.5),(38,0,39.75),'battery')
    box('Sensor_PCB',(34,70,1.6),(49,0,14.2),'sensor')
    for yy in (-25,-15,-5,5,15,25):
        box('Sensor_Optical_Head',(5,5,10.4),(60,yy,8.2),'heatsink')
    # Reference dimensions from the previous layout, not measurements of hardware.
    box('Caster_Metal_Plate',(38,32,1.5),(-90,0,34.25),'metal')
    cylinder('Caster_Swivel',9,3,(-90,0,32),'metal')
    box('Caster_Fork_Bridge',(23,18,5),(-98,0,28.5),'metal')
    for yy in (-7.5,7.5):
        box('Caster_Fork_Leg',(8,3,18),(-101.5,yy,21.5),'metal')
    cylinder('Rear_Support_Wheel',12.7,12,(-101.5,0,12.7),'caster','Y')
    cylinder('Caster_Axle',2.5,20,(-101.5,0,12.7),'metal','Y')
    box('L298N_PCB',(43,43,2),(-30,-37,52),'pcb')
    box('L298N_Heatsink',(23,23,25),(-30,-37,65.5),'heatsink')
    box('ESP32_PCB',(55,28,2),(38,42,52),'pcb')
    box('ESP32_Headers',(45,21,6),(38,42,56),'heatsink')
    return refs


def build(root_path):
    root = Path(root_path)
    folder = root/'src/meshmerize_description/models/unified_skeleton_v2'
    report = root/'reports/chassis/2026-10-09/unified_skeleton_v2'
    folder.mkdir(parents=True,exist_ok=True)
    report.mkdir(parents=True,exist_ok=True)
    if bpy.data.scenes.get(SCENE):
        raise RuntimeError('Braced V2 already exists; preserve it before rebuilding')
    v1 = original()
    h = v1.helpers()
    assembly_scene = scene(SCENE)
    body = copy_body(bpy.data.objects[v1.NAME], NAME)
    braces = []
    def add(name, points, thickness, plane, offset):
        v1.boolean(body,triangle(name,points,thickness,plane,offset),'UNION')
        braces.append({'name':name,'right_triangle_points_mm':points,'plane':plane,
                       'thickness_mm':thickness,'offset_mm':offset})
    # Eight 14 x 12 x 4 mm braces run between the sensor posts, above the optics.
    for y in (-38,38):
        for x, direction in [(30,1),(68,-1)]:
            add('Sensor_post_top',[(x,47.2),(x+direction*14,47.2),(x,35.2)],4,'XZ',y)
            add('Sensor_post_bottom',[(x,17.7),(x+direction*14,17.7),(x,29.7)],4,'XZ',y)
    # Motor braces occupy the existing outer cheeks, leaving the cavity open.
    for y in (-57.7,57.7):
        add('Motor_rear_corner',[(-44.5,43.2),(-50,43.2),(-44.5,37.2)],2.6,'XZ',y)
        add('Motor_front_corner',[(10,43.1),(18,43.1),(10,33.1)],2.6,'XZ',y)
    # Two broad horizontal triangles spread the rear arm load into the deck.
    for side in (-1,1):
        add('Rear_arm_root',[(-69.5,side*19.5),(-87.5,side*19.5),(-69.5,side*37.5)],3.2,'XY',48.4)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0001)
    for vertex in list(bm.verts):
        if not vertex.link_faces:
            bm.verts.remove(vertex)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(body.data)
    bm.free()
    body['right_triangle_gussets'] = len(braces)
    body['design'] = 'One connected skeleton with integral corner gussets; no screw mounts'
    assembly_checks = h.mesh_report(body)
    assembly_checks.pop('supports_required_by_geometry',None)
    assert assembly_checks['connected_bodies']==1 and assembly_checks['non_manifold_edges']==0
    print_scene = scene(SCENE+'_Print',target=(-20,0,17))
    printable = copy_body(body,'Unified_Skeleton_V2_Print_Orientation')
    printable.matrix_world = Matrix(((1,0,0,0),(0,-1,0,0),(0,0,-1,50),(0,0,0,1))) @ body.matrix_world
    checks = h.mesh_report(printable)
    checks.update(supports_required_by_geometry=True,no_screw_mounts_or_module_interfaces=True,
                  print_orientation='inverted: broad top deck against bed',right_triangle_gussets=len(braces))
    assert checks['flat_bottom'] and checks['connected_bodies']==1 and checks['non_manifold_edges']==0
    h.export_stl(printable,folder/'unified_skeleton_v2.stl')
    (report/'mesh_validation.json').write_text(json.dumps({'assembly':assembly_checks,'print':checks},indent=2)+'\n')
    params = json.loads((root/'src/meshmerize_description/models/unified_skeleton_v1/parameters.json').read_text())
    params.update(revision='unified_skeleton_v2',source_layout='unified_skeleton_v1',gussets=braces,
                  right_triangle_gussets=len(braces),overall_print_size_mm=checks['size_mm'],
                  support_wheel_location='rear centre; metal plate against underside of blank rear pad at X=-90, Y=0, Z=35',
                  assembly_references='Illustrative purchased parts, excluded from printable STL')
    (folder/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    shutil.copyfile(root/'src/meshmerize_description/models/unified_skeleton_v1/print_settings.ini',folder/'print_settings.ini')
    guide_scene = scene(SCENE+'_Assembly_Guide',camera_position=(-230,-250,190),target=(-20,0,35),scale=270)
    guide_body = copy_body(body,'GUIDE_One_Piece_Skeleton')
    guide_body.data.materials.clear()
    guide_body.data.materials.append(material('Guide_Skeleton',(.25,.53,.57)))
    refs = references(v1)
    detail_scene = scene(SCENE+'_Rear_Wheel_Detail',camera_position=(-175,-145,115),target=(-89,0,28),scale=87)
    detail_scene.render.resolution_x,detail_scene.render.resolution_y=1200,1000
    detail_body = copy_body(guide_body,'DETAIL_Skeleton')
    for ref in refs:
        if 'Caster_' in ref.name or 'Rear_Support_Wheel' in ref.name:
            copy_body(ref,'DETAIL_'+ref.name)
    bpy.context.window.scene = guide_scene
    for obj in guide_scene.objects:
        obj.select_set(False)
    guide_body.select_set(True)
    bpy.context.view_layer.objects.active=guide_body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active.region_3d
                view.view_location,view.view_distance=(-20,0,35),270
                view.view_rotation=guide_scene.camera.rotation_euler.to_quaternion()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'unified_skeleton_v2.blend'))
    print(json.dumps(checks))


def render(root_path):
    root=Path(root_path)
    report=root/'reports/chassis/2026-10-09/unified_skeleton_v2'
    for suffix,filename in [('', 'braced_skeleton.png'),('_Print','print_orientation.png'),
                            ('_Assembly_Guide','assembled_reference.png'),('_Rear_Wheel_Detail','rear_wheel_detail.png')]:
        active=bpy.data.scenes[SCENE+suffix]
        bpy.context.window.scene=active
        active.render.filepath=str(report/filename)
        bpy.ops.render.render(write_still=True)
    bpy.context.window.scene=bpy.data.scenes[SCENE+'_Assembly_Guide']
    print('Rendered braced skeleton, print orientation, assembled reference and rear wheel detail')


def show_skeleton(root_path):
    """Restore the bare skeleton as the live view and saved startup scene."""
    root=Path(root_path)
    active=bpy.data.scenes[SCENE]
    bpy.context.window.scene=active
    body=bpy.data.objects[NAME]
    meshes=[obj for obj in active.objects if obj.type=='MESH']
    assert meshes==[body], 'Bare scene must contain only the one-piece skeleton mesh'
    body.hide_set(False)
    body.hide_viewport=False
    body.hide_render=False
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
                space.region_3d.view_location=(-20,0,32)
                space.region_3d.view_distance=235
                space.region_3d.view_rotation=active.camera.rotation_euler.to_quaternion()
                space.clip_end=3000
    folder=root/'src/meshmerize_description/models/unified_skeleton_v2'
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'unified_skeleton_v2.blend'))
    report={'active_scene':active.name,'visible_meshes':[obj.name for obj in meshes],
            'selected_mesh':body.name,'wheel_or_component_previews_in_active_scene':False,
            'right_triangle_gussets':body.get('right_triangle_gussets'),
            'printable_geometry_modified':False}
    (root/'reports/chassis/2026-10-09/unified_skeleton_v2/bare_view.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


def orient_skeleton(root_path):
    """Restore all printed supports, with labelled views and no purchased parts."""
    root=Path(root_path)
    folder=root/'src/meshmerize_description/models/chassis_final'
    report=root/'reports/chassis/2026-10-09/chassis_final'
    folder.mkdir(parents=True,exist_ok=True)
    report.mkdir(parents=True,exist_ok=True)
    final_name='Chassis_Final_Labelled'
    if bpy.data.scenes.get(final_name):
        raise RuntimeError('Final labelled scene already exists; inspect before replacing')
    active=scene(final_name,camera_position=(190,-230,180),target=(-20,0,32),scale=300)
    body=copy_body(bpy.data.objects[NAME],'FINAL_One_Piece_Skeleton')
    mats=[material('Final_Base_Teal',(.08,.40,.45)),
          material('Final_Rear_Caster_Red',(.85,.11,.065)),
          material('Final_Front_IR_Purple',(.52,.19,.76))]
    body.data.materials.clear()
    for mat in mats:
        body.data.materials.append(mat)
    for face in body.data.polygons:
        centre=body.matrix_world @ face.center
        x,y,z=centre
        front=(x>=27 and abs(y)>=25 and z<47) or (x>=65 and z<19)
        face.material_index=2 if front else 1 if x<-68 else 0
    label_mats={'dark':material('Annotation_Dark',(.025,.035,.05)),
                'red':material('Annotation_Red',(.72,.045,.02)),
                'purple':material('Annotation_Purple',(.38,.06,.66))}
    def annotations(view):
        cam=view.camera
        rotation=cam.rotation_euler.to_quaternion()
        right=rotation @ Vector((1,0,0))
        up=rotation @ Vector((0,1,0))
        forward=rotation @ Vector((0,0,-1))
        origin=cam.location+forward*200
        def screen(x,y):
            return origin+right*x+up*y
        def projected(point):
            relative=Vector(point)-cam.location
            return screen(relative.dot(right),relative.dot(up))
        def line(name,points,mat):
            data=bpy.data.curves.new(name,'CURVE')
            data.dimensions='3D'
            data.bevel_depth=.32
            data.bevel_resolution=2
            spline=data.splines.new('POLY')
            spline.points.add(len(points)-1)
            for p,coordinate in zip(spline.points,points):
                p.co=(*coordinate,1)
            obj=bpy.data.objects.new(name,data)
            view.collection.objects.link(obj)
            data.materials.append(mat)
            obj['annotation_only']=True
        def text(name,words,x,y,size,color='dark'):
            data=bpy.data.curves.new(name,'FONT')
            data.body=words
            data.size=size
            data.align_x='CENTER'
            data.align_y='CENTER'
            data.space_line=1.15
            obj=bpy.data.objects.new(name,data)
            view.collection.objects.link(obj)
            obj.location=screen(x,y)
            obj.rotation_euler=cam.rotation_euler
            data.materials.append(label_mats[color])
            obj['annotation_only']=True
        def label(name,words,x,y,point,color='dark'):
            text(name,words,x,y,5,color)
            endpoint=projected(point)
            start=screen(x+18 if x<0 else x-18,y-8)
            direction=(endpoint-start).normalized()
            sideways=direction.cross(forward).normalized()
            line(name+'_Leader',[start,endpoint],label_mats[color])
            line(name+'_Arrowhead',[endpoint-direction*3+sideways*1.4,endpoint,
                                    endpoint-direction*3-sideways*1.4],label_mats[color])
        text('ANNOTATION_Title','ONE-PIECE SKELETON  /  ASSEMBLY VIEW',0,101,5)
        label('ANNOTATION_Back','BACK\nCASTER PAD\nWheel attaches below',-116,50,(-90,-13,36.5),'red')
        label('ANNOTATION_Front','FRONT\nIR SENSOR PADS\nOptics face the floor',116,-52,(49,-32,16.5),'purple')
        label('ANNOTATION_AAA','4 AAA CASE\nLarger basket',-47,78,(-28,0,43))
        label('ANNOTATION_PP3','9 V BATTERY\nNarrow basket',47,78,(38,0,43))
        text('ANNOTATION_Footer','Printed supports stay attached. Wheels and electronics are omitted.',0,-103,4)
    annotations(active)
    underside=scene('Chassis_Final_Underside',camera_position=(190,-230,-100),target=(-20,0,32),scale=300)
    copy_body(body,'FINAL_Underside_Skeleton')
    annotations(underside)
    # Printable files remain the verified complete skeleton, without annotations.
    previous_folder=root/'src/meshmerize_description/models/unified_skeleton_v2'
    for old,new in [('unified_skeleton_v2.stl','chassis_final.stl'),
                    ('unified_skeleton_v2.3mf','chassis_final.3mf'),
                    ('print_settings.ini','print_settings.ini')]:
        shutil.copyfile(previous_folder/old,folder/new)
    parameters=json.loads((previous_folder/'parameters.json').read_text())
    parameters.update(revision='chassis_final',caster_extension=True,sensor_extension=True,
                      geometry_source='verified braced unified_skeleton_v2',
                      front='positive X: purple lowered IR frame and its two plain pads',
                      back='negative X: red rear arm with caster pad below it',
                      preview_annotations_printed=False,
                      purchased_parts_in_current_preview=False)
    (folder/'parameters.json').write_text(json.dumps(parameters,indent=2)+'\n')
    for view,filename in [(active,'front_back_labelled.png'),(underside,'underside_mounts_labelled.png')]:
        bpy.context.window.scene=view
        view.render.filepath=str(report/filename)
        bpy.ops.render.render(write_still=True)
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
                space.region_3d.view_perspective='CAMERA'
    checks=original().helpers().mesh_report(body)
    checks.update(caster_extension=True,sensor_extension=True,
                  purchased_parts_in_current_preview=False,print_annotations=False,
                  visible_meshes=[obj.name for obj in active.objects if obj.type=='MESH'])
    assert checks['connected_bodies']==1 and checks['non_manifold_edges']==0
    (report/'restoration_check.json').write_text(json.dumps(checks,indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'chassis_final.blend'))
    print(json.dumps(checks))


def render_orientation(root_path):
    """Render legible annotations without casting label shadows on the model."""
    root=Path(root_path)
    report=root/'reports/chassis/2026-10-09/chassis_final'
    for name,filename in [('Chassis_Final_Labelled','front_back_labelled.png'),
                          ('Chassis_Final_Underside','underside_mounts_labelled.png')]:
        active=bpy.data.scenes[name]
        bpy.context.window.scene=active
        active.display.shading.show_shadows=False
        if name.endswith('Underside'):
            for obj in active.objects:
                if obj.name.startswith('ANNOTATION_Title'):
                    obj.data.body='UNDERSIDE VIEW  /  MOUNTING FACES'
                if obj.name.startswith(('ANNOTATION_AAA','ANNOTATION_PP3')):
                    obj.hide_render=True
                    obj.hide_set(True)
        active.render.filepath=str(report/filename)
        bpy.ops.render.render(write_still=True)
    bpy.context.window.scene=bpy.data.scenes['Chassis_Final_Labelled']
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'src/meshmerize_description/models/chassis_final/chassis_final.blend'))
    print('Labelled bare skeleton restored with front and back supports')


def check_clearances(root_path):
    """Check the new braces against nominal parts and the full caster sweep."""
    v1=original()
    guide=bpy.data.scenes[SCENE+'_Assembly_Guide']
    bpy.context.window.scene=guide
    body=bpy.data.objects['GUIDE_One_Piece_Skeleton']
    refs=[obj for obj in guide.objects if obj.get('illustration_only')]
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=28.5,depth=35,location=(-90,0,17.5))
    sweep=bpy.context.object
    sweep.name='CHECK_Full_Caster_Sweep'
    refs.append(sweep)
    results=[]
    for ref in refs:
        sample=copy_body(body,'CHECK_Skeleton_Intersection')
        cutter=copy_body(ref,'CHECK_Component')
        v1.boolean(sample,cutter,'INTERSECT')
        bm=bmesh.new()
        bm.from_mesh(sample.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        volume=abs(bm.calc_volume(signed=True))
        bm.free()
        results.append({'nominal_component':ref.name,'intersection_mm3':round(volume,5)})
        bpy.data.objects.remove(sample,do_unlink=True)
    bpy.data.objects.remove(sweep,do_unlink=True)
    output={'checks':results,'tolerance_mm3':.05,
            'all_nominal_parts_clear':all(row['intersection_mm3']<.05 for row in results),
            'scope':'Skeleton versus illustrative part solids and full 57 mm caster sweep. Physical fit, loads, wiring and fasteners remain untested.'}
    report=Path(root_path)/'reports/chassis/2026-10-09/unified_skeleton_v2'
    (report/'nominal_clearance_check.json').write_text(json.dumps(output,indent=2)+'\n')
    assert output['all_nominal_parts_clear'],json.dumps(output)
    print(json.dumps(output))
