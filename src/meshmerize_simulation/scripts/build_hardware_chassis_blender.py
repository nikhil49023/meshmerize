#!/usr/bin/env python3
"""One printable chassis with seats and routing for the available electronics.

Execute in the live Blender session through Blender MCP. Dimensions are nominal
catalogue reservations, not measurements of the user's particular boards.
"""
import importlib.util
import json
from pathlib import Path
import shutil

import bmesh
import bpy
from mathutils import Matrix, Vector

REVISION = 'hardware_chassis_v1'
SCENE = 'Hardware_Chassis_V1'
NAME = SCENE+'_Body'


def load_helpers():
    spec = importlib.util.spec_from_file_location('hardware_helpers', Path(__file__).with_name('build_braced_skeleton_blender.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, module.original()


def paths(root_path):
    root = Path(root_path)
    model = root/'src/meshmerize_description/models'/REVISION
    report = root/'reports/chassis/2026-10-09'/REVISION
    model.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    return root, model, report


def component_layout():
    # Centre Z is for a non-printing fit envelope. Foam/tape separates solder
    # and pins from the plastic. Motor/caster/sensor coordinates retain V2.
    return [
        dict(name='L298N', role='Motor driver', size_mm=[43,43,27], center_mm=[-80.5,-34,64.5], mass_g=28,
             support='Four corner lands around a 33 x 33 mm underside window; 1 mm insulating tape',
             ports='Heatsink points up; screw terminals remain accessible from above and rear/outer edge'),
        dict(name='ESP32', role='Controller', size_mm=[28.5,51.5,13.5], center_mm=[-82,31.5,57.75], mass_g=10.2,
             support='Two short-end bridges; open underside clears long header pins; 1 mm insulating tape',
             ports='USB points toward +Y outer side; antenna end toward -Y, away from driver'),
        dict(name='AAA', role='Four-AAA holder', size_mm=[53,50,12], center_mm=[-28,0,40], mass_g=58,
             support='Low 54 x 51 mm clear basket; strap slots at both ends', ports='Lead can exit upward'),
        dict(name='PP3', role='Rectangular 9 V battery', size_mm=[48.5,26.5,17.5], center_mm=[38,0,39.75], mass_g=36.5,
             support='Low 50 x 28 mm clear basket; transverse strap slots', ports='Clip end faces front through open end wall'),
        dict(name='Wiring_board', role='Breadboard or perfboard', size_mm=[45,35,10], center_mm=[30,40,57], mass_g=15,
             support='Flat deck and tie slots; use 2 mm insulation under exposed solder', ports='Headers accessed from above', optional=True),
        dict(name='Regulator', role='Regulator / spare electronics', size_mm=[40,24,12], center_mm=[40,-35,58], mass_g=8,
             support='Flat deck and tie slots; use 2 mm insulation under exposed solder', ports='Wire exits at either short end', optional=True),
        dict(name='IMU', role='Optional MPU6050 / GY-521', size_mm=[20.5,15.6,3.2], center_mm=[-10,42,53.6], mass_g=2.1,
             support='Small flat seat near drive axle; orient board axes to match firmware', ports='Header faces outward', optional=True),
        dict(name='Aux_sensor', role='Unspecified extra sensor PCB', size_mm=[25,20,10], center_mm=[-10,-43,57], mass_g=5,
             support='Spare flat 25 x 20 mm area; actual sensor not identified', ports='Header faces outward', optional=True),
    ]


def build(root_path):
    root, model, report = paths(root_path)
    if bpy.data.scenes.get(SCENE):
        raise RuntimeError('Hardware chassis already exists; preserve/inspect before rebuilding')
    br, v1 = load_helpers()
    h = v1.helpers()
    active = br.scene(SCENE, camera_position=(200,-250,245), target=(-20,0,35), scale=245)
    body = h.prism(NAME, 175,120,3,47,3,center=(-17.5,0))
    features, slots, braces = [], [], []

    def add(name, size, center):
        v1.boolean(body,v1.box(name,size,center),'UNION')
        features.append(dict(name=name,size_mm=size,center_mm=center))

    def cut(name, size, center):
        v1.boolean(body,v1.box(name,size,center),'DIFFERENCE')

    def slot(name, x, y, sx=5, sy=3.4):
        cut(name,(sx,sy,12),(x,y,48))
        slots.append(dict(name=name,center_xy_mm=[x,y],size_xy_mm=[sx,sy]))

    # Open battery mouths are cut first; retain original motor and sensor frame.
    for center, clear in [((-28,0),(54,51)),((38,0),(50,28))]:
        cut('Battery_insertion_opening',(*clear,8),(*center,48.5))
    old = json.loads((root/'src/meshmerize_description/models/unified_skeleton_v1/parameters.json').read_text())
    for feature in old['features']:
        if not feature['name'].startswith('Caster_'):
            center=list(feature['center_mm'])
            if feature['name']=='Sensor_plain_tape_pad': center[0]=37
            add(feature['name'],feature['size_mm'],center)
    for label,cx,length,width,bottom,thickness in [('AAA',-28,58,55,31,3),('PP3',38,54,32,28.5,2.5)]:
        floor = v1.box(label+'_floor',(length,width,thickness),(cx,0,bottom+thickness/2))
        for xx in (cx-length/4,cx+length/4):
            v1.boolean(floor,v1.box('Floor_window',(length/2-8,width-10,8),(xx,0,bottom+thickness/2)),'DIFFERENCE')
        v1.boolean(body,floor,'UNION')

    # Full rear deck now supports both boards. A central rib replaces side webs
    # so the ESP32's downward pins have clearance beneath its seat.
    add('Caster_central_spine',(52,8,12.2),(-86,0,43.9))
    add('Caster_blank_pad',(42,38,3),(-90,0,36.5))
    add('Caster_rear_cross_web',(3,36,10),(-109.5,0,42.8))
    old_braces = json.loads((root/'src/meshmerize_description/models/unified_skeleton_v2/parameters.json').read_text())['gussets']
    for brace in old_braces:
        if brace['name']=='Rear_arm_root':
            continue
        v1.boolean(body,br.triangle(brace['name'],brace['right_triangle_points_mm'],brace['thickness_mm'],brace['plane'],brace['offset_mm']),'UNION')
        braces.append(brace)
    # Two right-angle gussets join the rear cross-web to the solid edge of deck.
    for y in (-16.5,16.5):
        points=[(-109,47.8),(-101,47.8),(-109,39.8)]
        v1.boolean(body,br.triangle('Rear_caster_corner',points,3,'XZ',y),'UNION')
        braces.append(dict(name='Rear_caster_corner',right_triangle_points_mm=points,plane='XZ',thickness_mm=3,offset_mm=y))

    # Driver saddle removes material under solder and retains corner support.
    cut('L298N_underside_window',(33,33,9),(-80.5,-34,48.5))
    # ESP32 end bridges support the PCB ends; long headers project through the
    # window. There are no screw posts or holes corresponding to board variants.
    cut('ESP32_pin_window',(29.5,48,10),(-82,31.5,48))
    for y in (7.3,55.7):
        add('ESP32_end_bridge',(30.5,3,3),(-82,y,48.5))
    cut('ESP32_USB_edge_exit',(20,6,8),(-82,60,49))

    # PP3 clip/lead exits through the front, rather than hitting a basket wall.
    cut('PP3_clip_exit',(12,28,22),(69,0,42))
    for y in (-29,29):
        cut('Encoder_disc_clearance',(36,6,6),(0,y,48.5))

    # Battery and board retention is by tape or ties. Slot widths are intended
    # for common narrow ties; no fastener pattern is built into the skeleton.
    for x in (-60.5,5.5):
        for y in (-8,8): slot('AAA_end_strap',x,y,3.4,5)
    for x in (23,53):
        for y in (-19.8,19.8): slot('PP3_cross_strap',x,y,5,3.4)
    for x in (-95,-66):
        for y in (-57,-9.9): slot('L298N_tie',x,y,5,2.8)
    for x in (-100,-64):
        for y in (20,43): slot('ESP32_tie',x,y,3.4,5)
    for x in (4.8,55.2):
        for y in (38,51): slot('Wiring_board_tie',x,y,5,3)
    for x in (23,57):
        for y in (-49.8,-20): slot('Regulator_tie',x,y,5,3)
    for y in (32,52): slot('IMU_tie',-10,y,5,2.4)
    for x in (-25.5,5.5): slot('Aux_sensor_tie',x,-43,3.4,5)
    for y in (-33.8,33.8):
        for x in (-34,-24): slot('Motor_retention_tie',x,y,5,3)

    bm=bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0001)
    for vertex in list(bm.verts):
        if not vertex.link_faces: bm.verts.remove(vertex)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(body.data)
    bm.free()
    body['design']='Hardware-aware single skeleton; nominal board seats; tape/tie retention'
    body['screw_mounts']=False
    body['right_triangle_gussets']=len(braces)
    assembly=h.mesh_report(body)
    assembly.pop('supports_required_by_geometry',None)
    (report/'assembly_mesh_diagnostic.json').write_text(json.dumps(assembly,indent=2)+'\n')
    assert assembly['connected_bodies']==1 and assembly['non_manifold_edges']==0 and assembly['volume_mm3']>0

    # Seat colours help users locate components in the bare view. These are only
    # face materials, not separate components or printing requirements.
    mats=[br.material('HW_Base',(.07,.38,.43)),br.material('HW_Caster',(.8,.12,.065)),
          br.material('HW_IR',(.52,.2,.74)),br.material('HW_Driver',(.89,.37,.1)),
          br.material('HW_ESP32',(.12,.49,.83)),br.material('HW_Spare',(.4,.63,.32))]
    body.data.materials.clear()
    for mat in mats: body.data.materials.append(mat)
    for face in body.data.polygons:
        x,y,z=face.center
        front=(x>=27 and abs(y)>=25 and z<47) or (x>=65 and z<19)
        face.material_index=2 if front else 1 if z<47 and x<-67 else 3 if x<-57 and y<-6 and z>=47 else 4 if x<-61 and y>4 and z>=47 else 5 if z>=47 and abs(y)>32 and x>3 else 0

    print_scene=br.scene(SCENE+'_Print',target=(-20,0,17),scale=245)
    printable=br.copy_body(body,SCENE+'_Print_Body')
    printable.matrix_world=Matrix(((1,0,0,0),(0,-1,0,0),(0,0,-1,50),(0,0,0,1))) @ body.matrix_world
    checks=h.mesh_report(printable)
    checks.update(print_orientation='inverted: flat upper deck against bed',supports_required_by_geometry=True)
    assert checks['flat_bottom'] and checks['connected_bodies']==1 and checks['non_manifold_edges']==0
    h.export_stl(printable,model/(REVISION+'.stl'))
    (report/'mesh_validation.json').write_text(json.dumps(dict(assembly=assembly,print=checks),indent=2)+'\n')
    params=dict(revision=REVISION,units='mm',front='+X: lowered IR frame',back='-X: caster pad underneath rear deck',
                single_printed_body=True,screw_mounts=False,right_triangle_gussets=len(braces),
                overall_print_size_mm=checks['size_mm'],deck_size_mm=[175,120,3],deck_center_x_mm=-17.5,
                deck_bottom_above_floor_mm=47,component_layout=component_layout(),retention_slots=slots,
                gussets=braces,features=features,component_dimensions_are_nominal=True,
                motor_centers_mm=[[-15.5,-45,33.5],[-15.5,45,33.5]],motor_reference_body_mm=[53,22,18.8],
                wheel_reference_mm=[67,20,142],battery_internal_clearance_mm={'AAA':[54,51,13],'PP3':[50,28,16]},
                caster_axis_mm=[-90,0],caster_mounting_face_above_floor_mm=35,
                caster_height_user_range_mm=[30,35],rigid_caster_spacer_mm='35 - measured caster height',
                sensor_reference_center_mm=[49,0,9],sensor_pad_underside_mm=15,sensor_gap_target_mm=3,
                sensor_support_pad_centers_mm=[[37,-32,16.5],[37,32,16.5]],
                usb_plug_reservation_mm={'size':[18,20,12],'center':[-82,67.25,55]},
                pp3_clip_reservation_mm={'size':[10,27,17.5],'center':[67.5,0,40]},
                fit_limits=['Actual board variants, motor shape and AAA holder dimensions not measured',
                            'Optional board areas reserve space; they do not imply electrical compatibility',
                            'Actual wiring, sensor optics gap, caster shims and battery straps require bench fit'])
    (model/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    shutil.copyfile(root/'src/meshmerize_description/models/unified_skeleton_v2/print_settings.ini',model/'print_settings.ini')

    # Separate reference assembly: only this scene has purchased part envelopes.
    guide=br.scene(SCENE+'_Reference',camera_position=(200,-250,245),target=(-20,0,35),scale=275)
    br.copy_body(body,SCENE+'_Reference_Skeleton')
    references(v1,br,params)
    # Bare scene remains the startup view as requested; no wheel/board meshes.
    bpy.context.window.scene=active
    show(active,body)
    bpy.ops.wm.save_as_mainfile(filepath=str(model/(REVISION+'.blend')))


def references(v1,br,params):
    objs=[]
    colors={'L298N':(.85,.2,.08),'ESP32':(.09,.12,.18),'AAA':(.05,.51,.68),'PP3':(.65,.65,.69)}
    def solid(name,size,center,rgb=(.15,.51,.23),kind='component'):
        obj=v1.box('HW_REF_'+name,size,center)
        obj.data.materials.append(br.material('HW_REF_MAT_'+name,rgb))
        obj['illustration_only']=True
        obj['check_kind']=kind
        objs.append(obj)
        return obj
    for item in params['component_layout']:
        solid(item['name'],item['size_mm'],item['center_mm'],colors.get(item['name'],(.15,.51,.23)))
    for x in (-94.7,-69.3):
        solid('ESP32_downward_header',[2.5,43,8],[x,31.5,47],(.08,.08,.1),'pins')
    solid('USB_plug',[18,20,12],[-82,67.25,55],(.24,.25,.29),'connector')
    solid('PP3_clip',[10,27,17.5],[67.5,0,40],(.15,.16,.18),'connector')
    for side in (-1,1):
        solid('Motor_'+str(side),[53,22,18.8],[-15.5,side*45,33.5],(.95,.67,.08))
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=33.5,depth=20,location=(0,side*71,33.5),rotation=(1.5707963267948966,0,0))
        obj=bpy.context.object
        obj.name='HW_REF_Wheel_'+str(side)
        obj.data.materials.append(br.material('HW_Tyre_'+str(side),(.055,.06,.065)))
        obj['illustration_only']=True
        obj['check_kind']='component'
        objs.append(obj)
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=16,depth=1.5,location=(0,side*29,33.5),rotation=(1.5707963267948966,0,0))
        obj=bpy.context.object
        obj.name='HW_REF_Encoder_disc_'+str(side)
        obj['illustration_only']=True
        obj['check_kind']='component'
        objs.append(obj)
    solid('Sensor_PCB',[34,70,1.6],[49,0,14.2],(.46,.17,.66))
    for y in (-25,-15,-5,5,15,25): solid('Sensor_optics',[5,5,10.4],[60,y,8.2],(.08,.09,.1))
    # Conservative top-component reservations inferred from the photo. These
    # are layout checks, not measurements of the purchased board.
    for y in (-25,-15,-5,5,15,25): solid('Sensor_adjustment_pot',[8,8,6],[50,y,18],(.12,.29,.65),'sensor_top')
    for y in (-13,13):
        solid('Sensor_connector',[12,22,7],[37,y,18.5],(.8,.82,.84),'sensor_top')
        solid('Sensor_plug_exit',[14,20,9],[25,y,19.5],(.35,.36,.39),'connector')
    solid('Caster_plate',[38,32,1.5],[-90,0,34.25],(.6,.63,.67))
    # Entire swept caster space below the plate, conservative against the body.
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=28.5,depth=35,location=(-90,0,17.5))
    sweep=bpy.context.object
    sweep.name='HW_REF_Caster_sweep'
    sweep['illustration_only']=True
    sweep['check_kind']='sweep'
    sweep.hide_render=True
    sweep.hide_set(True)
    objs.append(sweep)
    # Driver solder projection assumes up to 0.8 mm within the clear window.
    solid('L298N_solder',[32,32,.8],[-80.5,-34,50.6],(.2,.2,.2),'pins')
    return objs


def show(active,body):
    bpy.context.window.scene=active
    for obj in active.objects: obj.select_set(False)
    body.select_set(True)
    bpy.context.view_layer.objects.active=body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL'
                space.region_3d.view_location=(-20,0,32)
                space.region_3d.view_distance=250
                space.region_3d.view_rotation=active.camera.rotation_euler.to_quaternion()
                space.clip_end=3000


def refine_usb(root_path):
    """Apply the USB-envelope clash correction to the live first build."""
    _,model,report=paths(root_path)
    br,v1=load_helpers()
    active=bpy.data.scenes[SCENE]
    bpy.context.window.scene=active
    body=bpy.data.objects[NAME]
    if not body.get('usb_exit_corrected'):
        v1.boolean(body,v1.box('USB_edge_exit',(20,6,8),(-82,60,49)),'DIFFERENCE')
        body['usb_exit_corrected']=True
    for name in (SCENE+'_Print_Body',SCENE+'_Reference_Skeleton'):
        bpy.data.objects[name].data=body.data.copy()
    h=v1.helpers()
    printing=h.mesh_report(bpy.data.objects[SCENE+'_Print_Body'])
    assembly=h.mesh_report(body)
    assembly.pop('supports_required_by_geometry',None)
    printing.update(print_orientation='inverted: flat upper deck against bed',supports_required_by_geometry=True)
    assert printing['connected_bodies']==1 and printing['non_manifold_edges']==0 and printing['flat_bottom']
    h.export_stl(bpy.data.objects[SCENE+'_Print_Body'],model/(REVISION+'.stl'))
    (report/'mesh_validation.json').write_text(json.dumps(dict(assembly=assembly,print=printing),indent=2)+'\n')
    show(active,body)
    bpy.ops.wm.save_as_mainfile(filepath=str(model/(REVISION+'.blend')))


def refine_sensor(root_path):
    """Move the existing sensor pads off the adjustment-pot and connector rows."""
    _,model,report=paths(root_path)
    br,v1=load_helpers()
    body=bpy.data.objects[NAME]
    bpy.context.window.scene=bpy.data.scenes[SCENE]
    if not body.get('sensor_corner_pads'):
        for side in (-1,1):
            # Keep the side rail overlap; subtract only the protruding old pad.
            v1.boolean(body,v1.box('Old_sensor_pad_inner',(12,10,3.2),(49,side*31,16.5)),'DIFFERENCE')
            v1.boolean(body,v1.box('Sensor_corner_pad',(12,12,3),(37,side*32,16.5)),'UNION')
        body['sensor_corner_pads']=True
    for suffix in ('_Print','_Reference','_Layout','_Underside'):
        for obj in bpy.data.scenes[SCENE+suffix].objects:
            if obj.type=='MESH' and not obj.get('illustration_only'): obj.data=body.data.copy()
    h=v1.helpers()
    print_body=bpy.data.objects[SCENE+'_Print_Body']
    assembly,printing=h.mesh_report(body),h.mesh_report(print_body)
    printing.update(print_orientation='inverted: flat upper deck against bed',supports_required_by_geometry=True)
    assert printing['connected_bodies']==1 and printing['non_manifold_edges']==0 and printing['flat_bottom']
    h.export_stl(print_body,model/(REVISION+'.stl'))
    (report/'mesh_validation.json').write_text(json.dumps(dict(assembly=assembly,print=printing),indent=2)+'\n')
    params=json.loads((model/'parameters.json').read_text())
    params['sensor_support_pad_centers_mm']=[[37,-32,16.5],[37,32,16.5]]
    params['sensor_top_component_reservations']='Photo-inferred pots 8 x 8 x 6 mm and connectors 12 x 22 x 7 mm; unmeasured'
    for feature in params['features']:
        if feature['name']=='Sensor_plain_tape_pad': feature['center_mm'][0]=37
    (model/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    # Recreate only the non-printing reference components with the added sensor
    # top-side features; previous meshes are not part of the STL.
    guide=bpy.data.scenes[SCENE+'_Reference']
    bpy.context.window.scene=guide
    for obj in list(guide.objects):
        if obj.get('illustration_only'): bpy.data.objects.remove(obj,do_unlink=True)
    references(v1,br,params)
    bpy.context.window.scene=bpy.data.scenes[SCENE+'_Layout']
    bpy.ops.wm.save_as_mainfile(filepath=str(model/(REVISION+'.blend')))


def labelled_views(br,body):
    """Camera-facing text and leaders, excluded from the printable mesh."""
    if bpy.data.scenes.get(SCENE+'_Layout'): return
    dark=br.material('HW_Label_Dark',(.025,.035,.05))
    red=br.material('HW_Label_Red',(.72,.055,.025))
    purple=br.material('HW_Label_Purple',(.45,.12,.65))
    for suffix,camera,target,scale in [('_Layout',(-20,0,350),(-20,0,30),300),
                                       ('_Underside',(190,-230,-100),(-20,0,32),300)]:
        active=br.scene(SCENE+suffix,camera_position=camera,target=target,scale=scale)
        active.render.resolution_x,active.render.resolution_y=1800,1200
        active.display.shading.show_shadows=False
        br.copy_body(body,SCENE+suffix+'_Skeleton')
        cam=active.camera
        q=cam.rotation_euler.to_quaternion()
        right,up,forward=(q @ Vector(axis) for axis in ((1,0,0),(0,1,0),(0,0,-1)))
        origin=cam.location+forward*180
        def screen(x,y): return origin+right*x+up*y
        def text(name,words,x,y,size=4,color=dark):
            data=bpy.data.curves.new(name,'FONT')
            data.body, data.size=words,size
            data.align_x=data.align_y='CENTER'
            data.space_line=1.1
            obj=bpy.data.objects.new(name,data)
            active.collection.objects.link(obj)
            obj.location=screen(x,y)
            obj.rotation_euler=cam.rotation_euler
            obj.data.materials.append(color)
            obj['annotation_only']=True
        def line(points,color=dark):
            data=bpy.data.curves.new('HW_Annotation_Leader','CURVE')
            data.dimensions='3D'
            data.bevel_depth=.23
            spline=data.splines.new('POLY')
            spline.points.add(len(points)-1)
            for point,co in zip(spline.points,points): point.co=(*co,1)
            obj=bpy.data.objects.new('HW_Annotation_Leader',data)
            active.collection.objects.link(obj)
            data.materials.append(color)
            obj['annotation_only']=True
        def leader(words,x,y,point,color=dark):
            text('HW_Annotation_'+words.split('\n')[0],words,x,y,4.2,color)
            relative=Vector(point)-cam.location
            endpoint=screen(relative.dot(right),relative.dot(up))
            start=screen(x+17 if x<0 else x-17,y-7)
            direction=(endpoint-start).normalized()
            sideways=direction.cross(forward).normalized()
            line([start,endpoint],color)
            line([endpoint-direction*3+sideways*1.3,endpoint,endpoint-direction*3-sideways*1.3],color)
        if suffix=='_Layout':
            text('HW_Title','HARDWARE-AWARE CHASSIS / TOP VIEW',0,87,5.5)
            for item in component_layout():
                x,y,_=item['center_mm']
                names={'L298N':'L298N\nDRIVER','ESP32':'ESP32\nUSB ABOVE','AAA':'4 AAA\nBATTERY CASE','PP3':'9 V\nBATTERY',
                       'Wiring_board':'WIRING BOARD\n45 x 35 mm','Regulator':'REGULATOR / SPARE\n40 x 24 mm',
                       'IMU':'IMU\noptional','Aux_sensor':'EXTRA SENSOR\noptional'}
                text('HW_Label_'+item['name'],names[item['name']],x+20,y,3.6 if item.get('optional') else 4.6)
            leader('BACK\nCASTER BELOW',-125,0,(-90,0,35),red)
            leader('FRONT\nIR BELOW',125,0,(68,0,15),purple)
            text('HW_USB_note','USB cable exits here',-62,73,3.7)
            line([screen(-62,68),screen(-62,58)])
            text('HW_Footer','Motor cradles are below the side rails. Blank caster and IR pads are integral.',0,-78,3.7)
            text('HW_Footer2','Colours and labels show placement only; print one skeleton. Board sizes are nominal.',0,-88,3.5)
        else:
            text('HW_Title','UNDERSIDE / MOTORS, CASTER AND IR SUPPORTS',0,88,5)
            leader('BACK\nCASTER PAD\nmetal plate below',-123,48,(-90,-13,35),red)
            leader('FRONT\nIR PADS\noptics face floor',123,-43,(37,-32,15),purple)
            leader('MOTOR CRADLES\nshafts point outward',-85,-68,(-30,-45,33.5))
            text('HW_Footer','Tape/tie retention, 14 triangular braces, no screw bosses. Wheels are omitted.',0,-91,3.5)


def check_clearances(root_path):
    _,_,report=paths(root_path)
    br,v1=load_helpers()
    bpy.context.window.scene=bpy.data.scenes[SCENE+'_Reference']
    body=bpy.data.objects[SCENE+'_Reference_Skeleton']
    results=[]
    for ref in list(bpy.context.scene.objects):
        if not ref.get('illustration_only'): continue
        sample=br.copy_body(body,'HW_CHECK_Intersection')
        cutter=br.copy_body(ref,'HW_CHECK_Component')
        cutter.hide_set(False)
        v1.boolean(sample,cutter,'INTERSECT')
        bm=bmesh.new()
        bm.from_mesh(sample.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        volume=abs(bm.calc_volume(signed=True))
        bm.free()
        results.append(dict(component=ref.name,kind=ref.get('check_kind'),intersection_mm3=round(volume,5)))
        bpy.data.objects.remove(sample,do_unlink=True)
    output=dict(checks=results,tolerance_mm3=.05,all_nominal_parts_clear=all(x['intersection_mm3']<.05 for x in results),
                physical_fit_test=False,scope='Printed skeleton against nominal electronics, downward pins, USB, battery clip, motors, encoder discs, sensor and caster sweep')
    (report/'nominal_clearance_check.json').write_text(json.dumps(output,indent=2)+'\n')
    bpy.context.window.scene=bpy.data.scenes[SCENE]
    assert output['all_nominal_parts_clear'],json.dumps(output)


def render(root_path):
    _,model,report=paths(root_path)
    br,_=load_helpers()
    bpy.context.window.scene=bpy.data.scenes[SCENE]
    for suffix in ('_Layout','_Underside'):
        previous=bpy.data.scenes.get(SCENE+suffix)
        if previous:
            for obj in list(previous.objects): bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.scenes.remove(previous)
    # Exact booleans can leave an empty material slot. Use a fixed palette in
    # every copied preview; no material changes alter the printable triangles.
    for suffix in ('', '_Print', '_Reference', '_Layout', '_Underside'):
        active=bpy.data.scenes.get(SCENE+suffix)
        if not active: continue
        for obj in active.objects:
            if obj.type!='MESH' or obj.get('illustration_only'): continue
            obj.data.materials.clear()
            for name in ('HW_Base','HW_Caster','HW_IR','HW_Driver','HW_ESP32','HW_Spare'):
                obj.data.materials.append(bpy.data.materials[name])
    labelled_views(br,bpy.data.objects[NAME])
    for name,filename in [(SCENE,'bare_skeleton.png'),(SCENE+'_Print','print_orientation.png'),(SCENE+'_Reference','component_reference.png'),
                          (SCENE+'_Layout','hardware_layout.png'),(SCENE+'_Underside','mounts_underside.png')]:
        active=bpy.data.scenes[name]
        bpy.context.window.scene=active
        active.render.filepath=str(report/filename)
        bpy.ops.render.render(write_still=True)
    active=bpy.data.scenes[SCENE+'_Layout']
    bpy.context.window.scene=active
    show(active,bpy.data.objects[SCENE+'_Layout_Skeleton'])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'
    (report/'startup_view.json').write_text(json.dumps(dict(active_scene=active.name,
        visible_meshes=[obj.name for obj in active.objects if obj.type=='MESH'],
        purchased_parts_in_active_scene=False,printed_annotation_text=False),indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(model/(REVISION+'.blend')))
