#!/usr/bin/env python3
"""Parametric modular fit prototype. Import in Blender; call the stages in order.

Geometry uses millimetres; purchased components are catalog envelopes. Existing
scenes are preserved: init() creates a separate scene and named collections.
"""
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

P = {}
ROOT = None
OUT = None
COL = {}
PRINTED = []
COMPONENTS = []
INTERFACES = []
MATERIALS = {}


def material(name, color, metallic=0):
    m = bpy.data.materials.new('MV1_' + name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Metallic'].default_value = metallic
    bs.inputs['Roughness'].default_value = .35 if metallic else .55
    MATERIALS[name] = m
    return m


def move_collection(obj, key):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL[key].objects.link(obj)


def box(name, size, center, mat=None, collection='work'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    move_collection(obj, collection)
    if mat:
        obj.data.materials.append(MATERIALS[mat])
    return obj


def cylinder(name, radius, depth, center, axis='Z', vertices=48, mat=None, collection='work'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=center)
    obj = bpy.context.object
    obj.name = name
    if axis == 'Y':
        obj.rotation_euler[0] = math.pi / 2
    elif axis == 'X':
        obj.rotation_euler[1] = math.pi / 2
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    move_collection(obj, collection)
    if mat:
        obj.data.materials.append(MATERIALS[mat])
    return obj


def boolean(obj, other, operation='DIFFERENCE'):
    # Newly linked object copies need evaluated transforms before a boolean.
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(operation, 'BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = other
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(other, do_unlink=True)


def union(name, pieces, mat='base'):
    obj = pieces[0]
    for piece in pieces[1:]:
        boolean(obj, piece, 'UNION')
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(MATERIALS[mat])
    move_collection(obj, 'printed')
    obj['role'] = 'printed_fit_prototype'
    obj['revision'] = P['revision']
    PRINTED.append(obj)
    return obj


def cut_box(obj, size, center):
    boolean(obj, box('cut', size, center))


def hole(obj, xy, z=45, depth=120, diameter=None):
    boolean(obj, cylinder('M3_clearance', (diameter or P['fasteners']['clearance_diameter']) / 2, depth, (*xy, z)))


def nut_pocket(obj, xy, center_z):
    f = P['fasteners']
    cutter = cylinder('nut_pocket', f['nut_pocket_across_flats'] / math.sqrt(3), f['nut_pocket_depth'], (*xy, center_z), vertices=6)
    boolean(obj, cutter)


def slot(obj, start, end, diameter=3.4, depth=12, axis='Z'):
    # Capsules parallel to X, or vertical Z with a Y-axis bore.
    a, b = Vector(start), Vector(end)
    mid = (a + b) / 2
    if axis == 'Z':
        size=(abs(b.x-a.x),diameter,depth) if abs(b.x-a.x)>abs(b.y-a.y) else (diameter,abs(b.y-a.y),depth)
        pieces = [box('slot', size, mid),
                  cylinder('slot_end', diameter/2, depth, a), cylinder('slot_end', diameter/2, depth, b)]
    else:
        pieces = [box('slot', (diameter, depth, abs(b.z-a.z)), mid),
                  cylinder('slot_end', diameter/2, depth, a, axis='Y'), cylinder('slot_end', diameter/2, depth, b, axis='Y')]
    for cutter in pieces:
        boolean(obj, cutter)


def fastener(name, xy, bearing_z, length, nut_z, upward=False):
    sign = 1 if upward else -1
    cylinder(name + '_screw', 1.5, length, (*xy, bearing_z + sign * length/2), mat='metal', collection='hardware')
    cylinder(name + '_head', 2.75, 3, (*xy, bearing_z - sign*1.5), mat='metal', collection='hardware')
    cylinder(name + '_nut', 5.5/math.sqrt(3), 2.4, (*xy, nut_z), vertices=6, mat='metal', collection='hardware')
    INTERFACES.append({'name': name, 'xy_mm': list(xy), 'bearing_z_mm': bearing_z, 'nut_center_z_mm': nut_z, 'screw': f'M3x{length}', 'direction': 'up' if upward else 'down'})


def component(name, spec, mat):
    obj = box(name, spec['envelope'], spec['center'], mat, 'components')
    obj['role'] = 'catalog_envelope'
    obj['mass_g'] = spec['mass_g']
    COMPONENTS.append(obj)
    return obj


def init(model_dir, output_dir):
    global ROOT, OUT, P
    ROOT, OUT = Path(model_dir), Path(output_dir)
    P = json.loads((ROOT / 'parameters.json').read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (ROOT / 'stl_prototypes').mkdir(exist_ok=True)
    old_scenes=[s for s in bpy.data.scenes if s.name.startswith('Modular_Chassis_V1') and s.get('construction_units')=='mm']
    scene = bpy.data.scenes.new('Modular_Chassis_V1')
    bpy.context.window.scene = scene
    for old in old_scenes:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(old)
    for collection in list(bpy.data.collections):
        if collection.name.startswith('MV1_') and not collection.objects:
            bpy.data.collections.remove(collection)
    scene.name='Modular_Chassis_V1'
    PRINTED.clear();COMPONENTS.clear();INTERFACES.clear();COL.clear();MATERIALS.clear()
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .001
    scene.unit_settings.length_unit = 'MILLIMETERS'
    for key in ('printed', 'components', 'hardware', 'reservations', 'annotations', 'work', 'studio'):
        c = bpy.data.collections.new('MV1_' + key)
        scene.collection.children.link(c)
        COL[key] = c
    for name, color, metal in [('base', (.08,.22,.30),0), ('mount', (.04,.55,.55),0), ('tray', (.94,.35,.12),0), ('yellow', (1,.68,.015),0), ('rubber', (.025,.03,.04),0), ('pcb', (.025,.13,.08),0), ('red', (.55,.025,.03),0), ('blue', (.02,.19,.48),0), ('metal', (.5,.56,.62),.8), ('battery', (.15,.17,.21),0), ('reserve', (.15,.37,.65),0), ('white', (.72,.79,.83),0)]:
        material(name, color, metal)
    scene['fit_release'] = False
    scene['construction_units'] = 'mm'
    print('Created separate scene; original scenes preserved.')


def build_base():
    z = P['base']['bottom_z']
    pieces = [box('plate', (140,120,3), (0,0,z+1.5))]
    for y in (-56,56):
        pieces.append(box('rail', (112,4,5), (0,y,52.5)))
    for x in (-67,67):
        pieces.append(box('end_rib', (4,100,5), (x,0,52.5)))
    pieces.append(box('web_rib', (5,42,2), (6,0,51)))
    for xy in [(-53,-56),(-23,-56),(18,56),(35,56),(-48,56),(-23,56),(24,-56),(35,-56),(6,-13),(6,13)]:
        pieces.append(box('integral_carrier_pedestal',(7.6,7.6,6.2),(*xy,52.9)))
    for xy in [(-61,-47),(-61,47),(25,-35),(25,35),(-63,-22),(-63,22)]:
        pieces.append(box('base_nut_boss',(8,8,3.2),(*xy,51.4)))
    obj = union('01_Ribbed_Base', pieces)
    cut_box(obj, (59,56,30), (-28,0,47))
    cut_box(obj, (55,33,30), (38,0,47))
    for y in (-31,31):
        cut_box(obj, (38,14,30), (0,y,47))
    for y in (-43,43):
        cut_box(obj,(25,15,30),(-32.5,y,47))
    for y in (-30,30):
        cut_box(obj,(30,6,30),(37,y,47))
    # Hardware/access holes also registered by each mating module below.
    for y in (-34,34,-61,61):
        for x in (-39,6):
            hole(obj, (x,y), diameter=6.4)
    print('Base with battery drop windows, encoder reliefs and local ribs.')


def build_motors():
    base = PRINTED[0]
    for side, label in [(1,'Left'),(-1,'Right')]:
        y = side*47
        pod = union('02_'+label+'_Motor_Pod', [
            box('roof', (95,34,3.7), (-17.5,y,45.15)),
            box('rear_flange',(8,34,4),(-61,y,45)),
            box('front_flange',(10,34,4),(25,y,45)),
            box('wall', (70.8,2.4,19.9), (-20,side*34,34.05)),
            box('wall', (70.8,2.4,19.9), (-20,side*61,34.05)),
            *[box('screw_column',(7,7,22.2),(xx,yy,35.2)) for xx,yy in [(-39,side*34),(-39,side*61),(6,side*34)]]], 'mount')
        cut_box(pod,(53.8,22.8,19.6),(-15.5,y,33.5))
        cut_box(pod, (20,50,9), (0,y,33.5))
        cut_box(pod,(69,25,120),(-.5,side*72.5,40))
        # Carrier screw heads sit between the motor roof and the base. Install
        # carriers before pods; these reliefs make the assembled heads clear.
        access=[(-48,56),(-23,56),(18,56)] if side==1 else [(-53,-56),(-23,-56),(24,-56)]
        for xy in access:hole(pod,xy,z=45,depth=10,diameter=6.4)
        for x in (-61,25):
            anchor_y=y if x==-61 else side*35
            hole(pod, (x,anchor_y));hole(base,(x,anchor_y));nut_pocket(base,(x,anchor_y),51.7)
            fastener(label+'_pod_'+str(x),(x,anchor_y),43,12,51.7,True)
        clamp = union('03_'+label+'_Lower_Clamp', [
            box('strap', (8,34,3), (-39,y,22.6)),
            box('strap', (8,30,3), (6,side*45,22.6)),
            box('link', (53,2,3), (-16.5,side*31,22.6)),
            box('link', (53,2,3), (-16.5,side*59,22.6))], 'mount')
        for x,yy in [(-39,side*34),(-39,side*61),(6,side*34)]:
            hole(pod,(x,yy));hole(clamp,(x,yy));nut_pocket(pod,(x,yy),45.8)
            fastener(label+'_clamp_'+str(x)+'_'+str(yy),(x,yy),21.1,30,45.8,True)
        component(label+'_BO_motor', {'envelope':P['motor']['body_envelope'], 'center':[-15.5,y,33.5], 'mass_g':28.5}, 'yellow')
        cylinder(label+'_shaft',2.7,39,(0,y,33.5),'Y',mat='metal',collection='components')
        wheel = cylinder(label+'_Tyre',33.5,20,(0,side*71,33.5),'Y',mat='rubber',collection='components')
        wheel['mass_g'] = 36
        wheel['role'] = 'catalog_envelope'
        COMPONENTS.append(wheel)
        cylinder(label+'_Hub',25,20.4,(0,side*71,33.5),'Y',mat='yellow',collection='components')
        cylinder(label+'_Axle_cap',7,21,(0,side*71,33.5),'Y',mat='yellow',collection='components')
        enc = cylinder(label+'_ENCODER_KEEP_OUT',16,1.5,(0,side*29,33.5),'Y',mat='reserve',collection='reservations')
        enc.display_type = 'WIRE'
        enc.hide_render = True
        enc['role'] = 'unmeasured_reservation'
    print('Two screw-mounted pods, removable lower clamps and encoder reservations.')


def build_trays():
    base = PRINTED[0]
    for key, label, outer, floor_z, ear_data in [
        ('aaa','04_AAA_Drop_Tray',(57.8,54.8),30,[(-63,0),(7,0)]),
        ('pp3','05_PP3_Drop_Tray',(52.3,30.3),28.5,[(38,-22),(38,22)])]:
        spec=P['batteries'][key]; x,y,_=spec['center']; length,width=outer
        floor_t=4 if key=='aaa' else 2.5
        pieces=[box('floor',(length,width,floor_t),(x,y,floor_z+floor_t/2))]
        height=53-(floor_z+floor_t)
        for xx in (x-length/2+.75,x+length/2-.75):
            pieces.append(box('wall',(1.5,width,height+.2),(xx,y,floor_z+floor_t-.1+height/2)))
        for yy in (-width/2+.75,width/2-.75):
            pieces.append(box('wall',(length,1.5,height+.2),(x,yy,floor_z+floor_t-.1+height/2)))
        if key=='aaa':
            pieces.extend([box('ear',(13,10,3),(-62,0,51.5)),box('ear',(11,10,3),(5.5,0,51.5))])
        else:
            for yy in (-22,22):
                pieces.append(box('ear',(12,18,3),(38,yy,51.5)))
        obj=union(label,pieces,'tray')
        # Open floors retain perimeter and cross strips supporting the battery cases.
        for xx in (x-length/4,x+length/4):
            cut_box(obj,(length/2-8,width-10,10),(xx,0,floor_z+floor_t/2))
        if key=='aaa':
            for xx in (x-17.5,x+17.5):
                boolean(obj,box('holder_mount_rail',(8,width,4),(xx,0,32)),'UNION')
                hole(obj,(xx,0));nut_pocket(obj,(xx,0),31.3)
                fastener('AAA_holder_'+str(xx),(xx,0),36,8,31.3)
        for xy in ear_data:
            hole(obj,xy);nut_pocket(obj,xy,51.7);hole(base,xy)
            fastener(label+str(xy),xy,47,8,51.7,True)
        for xx in (x-15,x+15):
            cut_box(obj,(5,width+4,4),(xx,0,46))
        component(key.upper()+'_Battery',spec,'battery')
    print('Two low drop trays; strap slots and replaceable M3 interfaces.')


def build_electronics():
    base = PRINTED[0]
    definitions=[
        ('driver','06_Driver_Carrier',(47,58),[-38,-30],[(-53,-56),(-23,-56)],'red'),
        ('esp32','07_ESP32_Carrier',(56,34),[40,32],[(18,56),(35,56)],'pcb'),
        ('passive','08_Passive_Carrier',(39,49),[-35,28],[(-48,56),(-23,56)],'white'),
        ('imu','09_IMU_Carrier',(26,22),[6,0],[(6,-13),(6,13)],'pcb'),
        ('regulator_reservation','10_Regulator_Carrier',(44,28),[38,-27],[(24,-56),(35,-56)],'blue')]
    for key,name,size,center,anchors,mat in definitions:
        cx,cy=center;lx,ly=size
        pieces=[box('carrier',(lx,ly,2),(cx,cy,57))]
        for ax,ay in anchors:
            if abs(ay-cy)>ly/2:
                # Connect outside attachment ears to the tray, overlapping its edge.
                end=cy+math.copysign(ly/2-2,ay-cy)
                pieces.append(box('arm',(9,abs(ay-end)+9,2),(ax,(ay+end)/2,57)))
        # Low edge lips locate envelopes; real PCB holes remain parameters.
        for yy in (cy-ly/2+1,cy+ly/2-1):
            pieces.append(box('edge_lip',(lx,2,3),(cx,yy,59.5)))
        spec=P['electronics'][key]
        board_l,board_w,_=spec['envelope']
        rail_x=[cx-board_l/2+3,cx+board_l/2-3]
        for xx in rail_x:
            pieces.append(box('PCB_support_rail',(6,min(ly,board_w+8),2),(xx,cy,59)))
        obj=union(name,pieces,'mount')
        # Open two bays while retaining a central beam, border and attachment feet.
        if key!='imu':
            for xx in (cx-lx/4,cx+lx/4):
                cut_box(obj,(lx/2-7,ly-10,2),(xx,cy,57))
        for xx in rail_x:
            half=max(2,board_w/2-3)
            slot(obj,(xx,cy-half,58),(xx,cy+half,58),depth=14)
        obj['PCB_mounting']='Slotted support rails at z=60; actual hole spacing gates fitted carrier release'
        for xy in anchors:
            hole(obj,xy);hole(base,xy);nut_pocket(base,xy,55.6)
            boolean(obj,cylinder('open_carrier_nut_entry',6.4/math.sqrt(3),10,(*xy,60.4),vertices=6))
            fastener(name+str(xy),xy,47,12,55.6,True)
        if key=='driver':
            for xx in (cx-18.5,cx+18.5):
                for yy in (cy-18.5,cy+18.5):
                    boolean(obj,box('nut_base',(9,9,4),(xx,yy,58)),'UNION')
                    boolean(obj,cylinder('driver_standoff',3.5,10,(xx,yy,63)),'UNION')
                    hole(obj,(xx,yy));nut_pocket(obj,(xx,yy),57.3)
                    fastener('L298_board_'+str((xx,yy)),(xx,yy),70,16,57.3)
        elif key=='imu':
            for xx in (cx-7.5,cx+7.5):
                boolean(obj,box('imu_nut_base',(8,8,4),(xx,cy,58)),'UNION')
                hole(obj,(xx,cy));nut_pocket(obj,(xx,cy),57.3)
                fastener('IMU_board_'+str(xx),(xx,cy),61.6,8,57.3)
        elif key=='esp32':
            for yy in (cy-12.7,cy+12.7):
                cut_box(obj,(39,3,5),(cx,yy,59))
            for xx in (cx-20,cx+20):
                for yy in (cy-16,cy+16):
                    cut_box(obj,(4,2.4,9),(xx,yy,58))
        elif key in ('passive','regulator_reservation'):
            for xx in (cx-10,cx+10):
                for yy in (cy-ly/2+3,cy+ly/2-3):
                    cut_box(obj,(4,2,9),(xx,yy,58))
        # Standoff foundations can intrude on neighbouring carrier nut entries;
        # open the insertion path after every union, not before those unions.
        for xy in anchors:
            boolean(obj,cylinder('final_nut_entry',6.4/math.sqrt(3),10,(*xy,60.4),vertices=6))
        obj['nut_entry_clear']=True
        if key=='regulator_reservation':
            obj=box('REGULATOR_RESERVED_VOLUME',spec['envelope'],spec['center'],'reserve','reservations')
            obj.display_type='WIRE';obj.hide_render=True;obj['role']='unselected_component'
        else:
            obj=component(key.upper(),spec,mat)
            # The underside is elevated 2 mm for solder. Clip/spacer fit is gated.
    print('Five independent carrier interfaces; regulator space remains reserved.')


def build_sensor_caster():
    base=PRINTED[0]
    for side,label in [(1,'Left'),(-1,'Right')]:
        boom=union('11_'+label+'_Sensor_Boom',[
            box('top_flange',(45,12,3),(47.5,side*46,51.5)),
            box('outboard_bridge',(16,24,3),(65,side*55,51.5)),
            box('drop_leg',(16,6,32.4),(65,side*64,34))], 'mount')
        slot(boom,(30,side*46,51.5),(65,side*46,51.5),depth=10)
        for xx in (40,50):
            hole(base,(xx,side*46));fastener(label+'_sensor_top_'+str(xx),(xx,side*46),47,10,54.7,True)
            washer=cylinder(label+'_sensor_washer_'+str(xx),3.5,.5,(xx,side*46,53.25),mat='metal',collection='hardware')
            boolean(washer,cylinder('washer_bore',1.7,2,(xx,side*46,53.25)))
        # Loose nuts above the slotted flange allow fore/aft adjustment.
        for xx in (61,69):
            slot(boom,(xx,side*64,20),(xx,side*64,32),depth=14,axis='Y')
    frame=union('12_Sensor_Frame',[
        box('lateral_rail',(42,4,3),(49,-38,16.5)),box('lateral_rail',(42,4,3),(49,38,16.5)),
        box('cross_rail',(4,80,3),(30,0,16.5)),box('cross_rail',(4,80,3),(68,0,16.5)),
        box('outrigger',(16,24,3),(65,-48,16.5)),box('outrigger',(16,24,3),(65,48,16.5)),
        box('tab',(16,6,13.4),(65,-58,24.5)),box('tab',(16,6,13.4),(65,58,24.5))],'mount')
    for side in (-1,1):
        for xx in (61,69):
            boolean(frame,cylinder('M3_cross_bore',1.7,15,(xx,side*58,24),'Y'))
            boolean(frame,cylinder('nut',5.8/math.sqrt(3),2.6,(xx,side*56.3,24),'Y',vertices=6))
            cylinder('Sensor_height_screw',1.5,16,(xx,side*59,24),'Y',mat='metal',collection='hardware')
            cylinder('Sensor_height_head',2.75,3,(xx,side*68.5,24),'Y',mat='metal',collection='hardware')
            cylinder('Sensor_height_nut',5.5/math.sqrt(3),2.4,(xx,side*56.3,24),'Y',vertices=6,mat='metal',collection='hardware')
    # Replaceable hole sliders hang the board below the open optical frame.
    for side,label in [(1,'Left'),(-1,'Right')]:
        slider=union('13_'+label+'_Sensor_Hole_Slider',[
            box('slider',(12,18,3),(49,side*32,19.5))], 'tray')
        # Separate part: rests above the frame, slot pattern is explicitly provisional.
        hole(slider,(49,side*30));nut_pocket(slider,(49,side*30),19.7)
        hole(slider,(49,side*38))
        hole(frame,(49,side*38));nut_pocket(frame,(49,side*38),16.3)
        fastener(label+'_sensor_slider',(49,side*38),21,8,16.3)
        fastener(label+'_RLS06_board',(49,side*30),15,8,19.7,True)
        slider['board_hole_spacing_mm']=60
    component('RLS06_Envelope',P['sensor'],'pcb')
    # Rear bracket sits below the base and above the complete nominal caster sweep.
    caster_x=P['caster']['axis_x']
    pieces=[box('caster_plate',(55,40,3),(caster_x,0,36.5)),box('cross_bridge',(10,60,3),(-71,0,39.5))]
    for side in (-1,1):
        pieces.append(box('upright',(8,8,3.2),(-71,side*22,42.5)))
        pieces.append(box('ear',(12,12,3),(-63,side*22,45.5)))
        pieces.append(box('caster_bridge_bed_foot',(18,12,3),(-66,side*24,36.5)))
        pieces.append(box('caster_ear_pillar',(12,12,9.2),(-63,side*22,39.6)))
    bracket=union('14_Rear_Caster_Bracket',pieces,'mount')
    for side in (-1,1):
        xy=(-63,side*22);hole(bracket,xy);hole(base,xy)
        boolean(base,cylinder('caster_nut_open_entry',5.8/math.sqrt(3),6,(*xy,53.4),vertices=6))
        fastener('caster_base_'+str(side),xy,35,20,51.7,True)
    for xx in (caster_x-15,caster_x+15):
        for yy in (-12,12):
            hole(bracket,(xx,yy))
            hole(bracket,(xx,yy),z=40,depth=4,diameter=6.4)
            fastener('caster_plate_'+str((xx,yy)),(xx,yy),38,8,32.2)
    caster=box('CASTER_Catalog_Envelope',(45,35,35),(caster_x,0,17.5),collection='reservations')
    caster.hide_render=True;caster.display_type='WIRE'
    caster['mass_g']=30;caster['role']='catalog_envelope'
    COMPONENTS.append(caster)
    # Illustrative caster, not dimensions extracted from the photo.
    cylinder('Caster_Wheel',12.7,12,(caster_x-11.5,0,12.7),'Y',mat='white',collection='components')
    box('Caster_Fork',(22,17,9),(caster_x-5,0,27),'metal','components')
    cylinder('Caster_Swivel',9,3,(caster_x,0,32),mat='metal',collection='components')
    box('Caster_Top_Plate',(38,32,1.5),(caster_x,0,34.25),'metal','components')
    sweep=cylinder('CASTER_FULL_SWEEP_KEEP_OUT',28.5,35,(caster_x,0,17.5),mat='reserve',collection='reservations')
    sweep.display_type='WIRE';sweep.hide_render=True;sweep['role']='unmeasured_reservation'
    print('Slotted sensor booms/frame, hole sliders and separate caster bracket.')


def finish_geometry():
    base=PRINTED[0]
    # Cut only rib reliefs with simple cutters; touching entire mating parts can
    # produce degenerate faces in exact booleans at the deck mating planes.
    cut_box(base,(9,12,8),(7,0,54))
    cut_box(base,(15,12,8),(-63,0,54))
    for yy in (-46,46):
        cut_box(base,(10,14,8),(67,yy,54))
    for yy in (-56,56):
        cut_box(base,(42,15,8),(62.5,yy,54))
    for name,side in [('07_ESP32_Carrier',1),('10_Regulator_Carrier',-1)]:
        carrier=next(o for o in PRINTED if o.name==name)
        for xx in (40,50):hole(carrier,(xx,side*46),z=55.5,depth=5,diameter=4.4)
    clear_fastener_recesses()
    refine_assembly()
    for obj in PRINTED:
        bm=bmesh.new();bm.from_mesh(obj.data)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0005)
        bmesh.ops.dissolve_degenerate(bm,dist=.0005,edges=list(bm.edges))
        wires=[e for e in bm.edges if e.is_wire]
        if wires:bmesh.ops.delete(bm,geom=wires,context='EDGES')
        boundary=[e for e in bm.edges if e.is_boundary]
        if boundary:bmesh.ops.holes_fill(bm,edges=boundary,sides=3)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(obj.data);bm.free();obj.data.update()
    print('Finished printed solids and rib clearance reliefs.')


def clear_fastener_recesses():
    print('Underside caster screws need no top-side head recesses.')


def replace_fastener(name, xy, bearing, length, nut_z, upward):
    for obj in list(COL['hardware'].objects):
        if obj.name in (name+'_screw',name+'_head',name+'_nut'):
            bpy.data.objects.remove(obj,do_unlink=True)
    INTERFACES[:]=[i for i in INTERFACES if i['name']!=name]
    fastener(name,xy,bearing,length,nut_z,upward)


def refine_assembly():
    """Tag purchased hardware clearly; geometry corrections live in build stages."""
    for obj in PRINTED:
        if 'Carrier' in obj.name and not obj.get('nut_entry_clear'):
            for row in INTERFACES:
                if row['name'].startswith(obj.name+'('):
                    boolean(obj,cylinder('final_nut_entry',6.4/math.sqrt(3),10,(*row['xy_mm'],60.4),vertices=6))
            obj['nut_entry_clear']=True
    for row in list(INTERFACES):
        if 'Drop_Tray' in row['name'] and row['screw']=='M3x6':
            replace_fastener(row['name'],row['xy_mm'],47,8,51.7,True)
    for obj in COL['hardware'].objects:
        obj['role']='PURCHASED_METAL_HARDWARE_NOT_FOR_PRINTING'
        obj['printable']=False
        if '_head' in obj.name:obj['drive']='2.5 mm Allen socket; illustrative envelope'
        if '_screw' in obj.name:obj['thread']='M3 x 0.5; thread not modelled'
    for obj in PRINTED:obj['printable']=True
    bpy.context.scene['assembly_revision']='1.3'
    print('Assembly revision 1.3: purchased hardware explicitly excluded from printable parts.')


def intersection_volume(a,b):
    la,ha=bounds(a);lb,hb=bounds(b)
    if min(min(ha[j],hb[j])-max(la[j],lb[j]) for j in range(3))<=.001:return 0
    obj=a.copy();obj.data=a.data.copy();COL['work'].objects.link(obj)
    cutter=b.copy();cutter.data=b.data.copy();COL['work'].objects.link(cutter)
    boolean(obj,cutter,'INTERSECT')
    bm=bmesh.new();bm.from_mesh(obj.data);volume=abs(bm.calc_volume(signed=True));bm.free()
    pts=[v.co for v in obj.data.vertices]
    spans=[max(v[j] for v in pts)-min(v[j] for v in pts) for j in range(3)] if pts else [0,0,0]
    bpy.data.objects.remove(obj,do_unlink=True)
    return volume if min(spans)>.001 else 0


def check_assembly_access():
    """Check bit access in a feasible assembly sequence and nut insertion sweeps."""
    bpy.context.view_layer.update()
    tool_rows=[];nut_rows=[];engagement=[]
    # Carriers/trays first, then pre-clamped motor pods. Printed-only tool checks.
    for head in [o for o in COL['hardware'].objects if '_head' in o.name]:
        base_name=head.name.rsplit('_head',1)[0]
        lo,hi=bounds(head)
        is_cross=base_name.startswith('Sensor_height')
        if is_cross:
            sign=1 if head.location.y>0 else -1;axis='Y';direction=Vector((0,sign,0))
            start=Vector((head.location.x,hi[1]+.1 if sign>0 else lo[1]-.1,head.location.z))
        else:
            row=next(i for i in INTERFACES if i['name']==base_name)
            sign=-1 if row['direction']=='up' else 1;axis='Z';direction=Vector((0,0,sign))
            start=Vector((head.location.x,head.location.y,hi[2]+.1 if sign>0 else lo[2]-.1))
        tool=cylinder('HEX_DRIVER_ACCESS',3,45,start+direction*22.5,axis)
        collisions=[p.name for p in PRINTED if intersection_volume(tool,p)>.01]
        bpy.data.objects.remove(tool,do_unlink=True)
        removed=[]
        if base_name.startswith('AAA_holder_'):
            removed=[p for p in collisions if 'AAA_Drop_Tray' not in p]
        elif '_sensor_slider' in base_name:
            removed=[p for p in collisions if 'Sensor_Frame' not in p and 'Sensor_Hole_Slider' not in p]
        elif '_Carrier' in base_name or 'Drop_Tray' in base_name:
            removed=[p for p in collisions if 'Motor_Pod' in p or 'Lower_Clamp' in p]
            if 'Drop_Tray' in base_name:removed.extend(p for p in collisions if 'Rear_Caster' in p)
        remaining=[p for p in collisions if p not in removed]
        tool_rows.append({'screw':base_name,'driver_diameter_mm':6,'straight_access_length_mm':45,'blocked_in_complete_assembly_by':collisions,'install_before':removed,'assembly_sequence_obstructions':remaining})
    for nut in [o for o in COL['hardware'].objects if '_nut' in o.name]:
        name=nut.name.rsplit('_nut',1)[0]
        if name.startswith('Sensor_height'):
            owners=[p for p in PRINTED if 'Sensor_Frame' in p.name]
            direction=Vector((0,-1 if nut.location.y>0 else 1,0))
        elif name.startswith('caster_plate_'):
            nut_rows.append({'nut':name,'basis':'purchased caster plate; loose nut, physical fork access check required'});continue
        elif name.startswith('caster_base_'):
            owners=[PRINTED[0]];direction=Vector((0,0,1))
        elif '_pod_' in name:
            owners=[PRINTED[0]];direction=Vector((0,0,1))
        elif '_clamp_' in name:
            owners=[p for p in PRINTED if 'Motor_Pod' in p.name and name.split('_clamp_')[0] in p.name];direction=Vector((0,0,1))
        elif name.startswith('AAA_holder_'):
            owners=[p for p in PRINTED if 'AAA_Drop_Tray' in p.name];direction=Vector((0,0,-1))
        elif name.startswith('L298_board_') or name.startswith('IMU_board_'):
            owners=[p for p in PRINTED if ('Driver_Carrier' if name.startswith('L298') else 'IMU_Carrier') in p.name];direction=Vector((0,0,-1))
        elif '_sensor_slider' in name:
            owners=[p for p in PRINTED if 'Sensor_Frame' in p.name];direction=Vector((0,0,-1))
        elif '_RLS06_board' in name:
            owners=[p for p in PRINTED if 'Sensor_Hole_Slider' in p.name and name.split('_RLS06')[0] in p.name];direction=Vector((0,0,1))
        elif '_sensor_top_' in name:
            nut_rows.append({'nut':name,'basis':'loose M3 nut over sensor flange; direct access from above'});continue
        else:
            owner_name=name.split('(')[0]
            owners=[p for p in PRINTED if p.name==owner_name]
            if 'Carrier' in owner_name:owners.append(PRINTED[0])
            direction=Vector((0,0,1))
        failures=[]
        # Continuous sweep of a 2.4 mm thick hex nut through 14 mm insertion.
        moving=cylinder('NUT_INSERTION_SWEEP',5.5/math.sqrt(3),16.4,nut.location+direction*7,'Y' if direction.y else 'Z',vertices=6)
        for p in owners:
            vol=intersection_volume(moving,p)
            if vol>.01:failures.append({'part':p.name,'volume_mm3':vol})
        bpy.data.objects.remove(moving,do_unlink=True)
        nut_rows.append({'nut':name,'insertion_direction':list(direction),'receiving_parts':[p.name for p in owners],'insertion_sweep_collisions':failures})
    for row in INTERFACES:
        sign=1 if row['direction']=='up' else -1
        length=int(row['screw'].split('x')[1]);tip=row['bearing_z_mm']+sign*length
        far=row['nut_center_z_mm']+sign*1.2
        engagement.append({'screw':row['name'],'length_mm':length,'thread_past_nut_mm':round(sign*(tip-far),3),'full_nominal_nut_engagement':sign*(tip-far)>=-.001})
    hardware_clashes=[]
    for hardware in [o for o in COL['hardware'].objects if '_screw' in o.name or '_nut' in o.name]:
        for p in PRINTED:
            volume=intersection_volume(hardware,p)
            if volume>.01:hardware_clashes.append({'hardware':hardware.name,'part':p.name,'volume_mm3':volume})
    result={'tool_access':tool_rows,'nut_insertion':nut_rows,'thread_engagement':engagement,'hardware_solid_intersections':hardware_clashes,'assembly_tool_access_pass':all(not r['assembly_sequence_obstructions'] for r in tool_rows),'nut_insertion_pass':all(not r.get('insertion_sweep_collisions') for r in nut_rows),'nominal_full_thread_engagement_pass':all(r['full_nominal_nut_engagement'] for r in engagement),'hardware_solid_clearance_pass':not hardware_clashes,'scope':'printed solid checks only; 6 mm bit shaft over 45 mm, continuous M3 nut insertion; real PCB profiles, driver handle and manufactured tolerances require fit test'}
    (OUT/'assembly_access_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k.endswith('_pass')}))


def make_print_layout():
    """Separate printable-only scene, one correctly oriented part per 200 mm bed."""
    from mathutils import Euler
    original=bpy.context.window.scene
    name='Modular_Chassis_V1_Print_Layout'
    old=bpy.data.scenes.get(name)
    if old:
        for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.scenes.remove(old)
    layout=bpy.data.scenes.new(name);layout.unit_settings.system='METRIC';layout.unit_settings.scale_length=.001
    layout['purpose']='PRINTED PARTS ONLY. One 200 mm reference bed per part; not a single printer plate.'
    rows=[]
    for i,obj in enumerate(PRINTED):
        copy=obj.copy();copy.data=obj.data.copy();layout.collection.objects.link(copy);copy.hide_set(False)
        rotation=Euler((math.pi,0,0) if 'Motor_Pod' in obj.name or 'Sensor_Boom' in obj.name else (0,0,0)).to_matrix()
        verts=[rotation@(obj.matrix_world@v.co) for v in obj.data.vertices]
        low=Vector(tuple(min(v[j] for v in verts) for j in range(3)));high=Vector(tuple(max(v[j] for v in verts) for j in range(3)))
        offset=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z));bed=Vector((i%4*220,i//4*235,0))
        copy.matrix_world.identity()
        for v,point in zip(copy.data.vertices,verts):v.co=point-offset+bed
        copy['role']='PRINTABLE_PART';copy['printable']=True
        text=bpy.data.curves.new('print_label','FONT');text.body=obj.name;text.size=8
        label=bpy.data.objects.new('LABEL_'+obj.name,text);layout.collection.objects.link(label);label.location=(bed.x-100,bed.y-112,0);label['printable']=False
        rows.append({'part':obj.name,'export_orientation':'flat motor roof/flange down' if 'Motor_Pod' in obj.name or 'Sensor_Boom' in obj.name else 'flat bottom down','supports':'tray mounting ears require removable supports' if 'Drop_Tray' in obj.name else 'small nut/slot bridges; inspect slicer preview','bed_mm':[200,200]})
    (ROOT/'print_plan.json').write_text(json.dumps(rows,indent=2)+'\n')
    bpy.context.window.scene=layout
    from mathutils import Quaternion
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                r=area.spaces.active.region_3d
                r.view_perspective='ORTHO';r.view_location=Vector((330,470,0));r.view_distance=1350
                r.view_rotation=Quaternion((1,0,0,0))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'modular_chassis_v1_print_layout.blend'))
    bpy.context.window.scene=original
    print('Saved a separate printable-only layout; no screws, nuts or component envelopes.')


def write_stl(obj,path,print_rotation=(0,0,0)):
    # Explicit mm STL with local bed placement, no implicit exporter unit conversion.
    from mathutils import Euler
    obj.data.calc_loop_triangles()
    rot=Euler(print_rotation).to_matrix()
    verts=[rot @ (obj.matrix_world @ v.co) for v in obj.data.vertices]
    low=Vector(tuple(min(v[i] for v in verts) for i in range(3)))
    high=Vector(tuple(max(v[i] for v in verts) for i in range(3)))
    offset=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    with path.open('wb') as f:
        f.write(b'CATALOG FIT PROTOTYPE - units mm'.ljust(80,b' '))
        f.write(struct.pack('<I',len(obj.data.loop_triangles)))
        for tri in obj.data.loop_triangles:
            a,b,c=[verts[i]-offset for i in tri.vertices]
            normal=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))
    return list(high-low)


def bounds(obj):
    points=[obj.matrix_world @ Vector(v) for v in obj.bound_box]
    return [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]


def export_validate():
    bpy.context.view_layer.update()
    parts=[]
    mass_rows=[]
    density=P['printing']['pla_density_g_cm3']/1000
    for obj in PRINTED:
        bm=bmesh.new();bm.from_mesh(obj.data)
        volume=abs(bm.calc_volume(signed=True))
        nonmanifold=sum(not e.is_manifold for e in bm.edges)
        bm.free()
        rotation=(math.pi,0,0) if 'Motor_Pod' in obj.name or 'Sensor_Boom' in obj.name else (0,0,0)
        size=write_stl(obj,ROOT/'stl_prototypes'/f'{obj.name}.stl',rotation)
        lo,hi=bounds(obj)
        center=[(lo[i]+hi[i])/2 for i in range(3)]
        # Use the actual mesh volume centroid, not the bounding box centre.
        mesh=obj.data;mesh.calc_loop_triangles();weighted=Vector((0,0,0));total=0
        for tri in mesh.loop_triangles:
            a,b,c=[obj.matrix_world @ mesh.vertices[i].co for i in tri.vertices]
            vol=a.dot(b.cross(c))/6;total+=vol;weighted+=vol*(a+b+c)/4
        if abs(total)>1e-8:center=list(weighted/total)
        row={'part':obj.name,'volume_mm3':volume,'non_manifold_edges':nonmanifold,'print_bounds_mm':size,'print_rotation_euler_rad':list(rotation),'assembly_bounds_mm':[lo,hi],'solid_PLA_mass_g':volume*density,'volume_centroid_mm':center}
        parts.append(row);mass_rows.append({'name':obj.name,'mass_g':volume*density,'center_mm':center,'basis':'solid PLA upper-density model'})
    for obj in COMPONENTS:
        mass_rows.append({'name':obj.name,'mass_g':obj['mass_g'],'center_mm':list(obj.location),'basis':'catalog mass and envelope centre'})
    # Hardware catalog mass has no measured spatial distribution.
    mass_rows.append({'name':'hardware_budget','mass_g':15,'center_mm':[0,0,47],'basis':'catalog total; location approximation'})
    mass=sum(r['mass_g'] for r in mass_rows)
    com=[sum(r['mass_g']*r['center_mm'][i] for r in mass_rows)/mass for i in range(3)]
    # Orbital lower bound only: component self-inertias and moving caster geometry excluded.
    yaw_orbital=sum(r['mass_g']/1000*((r['center_mm'][0]/1000)**2+(r['center_mm'][1]/1000)**2) for r in mass_rows)
    loaded_speed=[{'loaded_wheel_rpm':n,'speed_m_s':math.pi*.067*n/60,'ideal_90deg_pivot_s':math.pi*.142/(4*(math.pi*.067*n/60))} for n in (30,40,50,60)]
    payload_clashes=[]
    for i,a in enumerate(COMPONENTS):
        if a.name=='CASTER_Catalog_Envelope':continue
        la,ha=bounds(a)
        for b in COMPONENTS[i+1:]:
            if b.name=='CASTER_Catalog_Envelope':continue
            lb,hb=bounds(b)
            overlaps=[min(ha[j],hb[j])-max(la[j],lb[j]) for j in range(3)]
            if min(overlaps)>.001:payload_clashes.append({'a':a.name,'b':b.name,'box_overlap_mm':overlaps})
    checks={'all_print_meshes_manifold':all(r['non_manifold_edges']==0 for r in parts),'each_part_fits_200mm_bed':all(max(r['print_bounds_mm'][:2])<=200 for r in parts),'catalog_payload_box_clashes':payload_clashes,'guarded_envelope_nominal_mm':[205,162,100],'guarded_envelope_max_sensor_mm':[205,162,100],'rulebook_limit_mm':[220,220,220],'fit_release':False,'excluded_from_clearance_certification':['physical confirmation of supplied patterns','connected leads/USB/PP3 clips','regulator and encoders','START and LED hardware','motor length ambiguity and sensor optical vertical offset']}
    report={'revision':P['revision'],'parts':parts,'mass_rows':mass_rows,'solid_PLA_model_total_mass_g':mass,'solid_PLA_printed_mass_g':sum(r['solid_PLA_mass_g'] for r in parts),'approximate_CoM_mm':com,'orbital_yaw_inertia_about_drive_axle_kg_m2':yaw_orbital,'inertia_status':'orbital term only; not full rigid-body inertia','nominal_rear_load_fraction':-com[0]/101.5,'checks':checks,'conditional_speed':loaded_speed,'missing_mass':['regulated supply','encoder readers/discs','mounting spacers not in catalog','actual wiring mass reconciliation']}
    (OUT/'geometry_report.json').write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'parts_manifest.json').write_text(json.dumps({'status':P['status'],'parts':parts,'interfaces':INTERFACES},indent=2)+'\n')
    (ROOT/'parameters.used.json').write_text(json.dumps(P,indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'modular_chassis_v1.blend'))
    print(json.dumps({'parts':len(parts),'printed_solid_mass_g':report['solid_PLA_printed_mass_g'],'all_up_model_g':mass,'CoM_mm':com,'checks':checks}))


def check_assembly_intersections():
    """Positive-volume solid intersections, excluding intended hardware fits.

    Purchased envelopes may touch carrier lips; tolerate < 0.01 mm3 only.
    Reservations are checked separately and never counted as purchased mass.
    """
    bpy.context.view_layer.update()
    collisions=[]
    pairs=[]
    for i,a in enumerate(PRINTED):
        for b in PRINTED[i+1:]+COMPONENTS:
            if b.name=='CASTER_Catalog_Envelope':continue
            la,ha=bounds(a);lb,hb=bounds(b)
            if min(min(ha[j],hb[j])-max(la[j],lb[j]) for j in range(3))>.001:
                pairs.append((a,b,'printed or catalog'))
        for b in COL['reservations'].objects:
            if 'ENCODER_KEEP_OUT' not in b.name and 'FULL_SWEEP_KEEP_OUT' not in b.name:continue
            la,ha=bounds(a);lb,hb=bounds(b)
            if min(min(ha[j],hb[j])-max(la[j],lb[j]) for j in range(3))>.001:
                pairs.append((a,b,'unmeasured reservation'))
    for a,b,basis in pairs:
        obj=a.copy();obj.data=a.data.copy();COL['work'].objects.link(obj)
        cutter=b.copy();cutter.data=b.data.copy();COL['work'].objects.link(cutter)
        boolean(obj,cutter,'INTERSECT')
        bm=bmesh.new();bm.from_mesh(obj.data);volume=abs(bm.calc_volume(signed=True));bm.free()
        bpy.data.objects.remove(obj,do_unlink=True)
        if volume>.01:collisions.append({'a':a.name,'b':b.name,'volume_mm3':volume,'basis':basis})
    result={'positive_volume_intersections':collisions,'broad_phase_pairs_checked':len(pairs),'volume_tolerance_mm3':.01,'excluded':'fasteners, installed leads, real component profiles; caster generic box is not rotating geometry'}
    (OUT/'assembly_intersections.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return result


def check_screw_head_clearance():
    bpy.context.view_layer.update()
    failures=[];count=0
    heads=[o for o in COL['hardware'].objects if '_head' in o.name]
    for a in heads:
        la,ha=bounds(a)
        for b in PRINTED:
            lb,hb=bounds(b)
            if min(min(ha[j],hb[j])-max(la[j],lb[j]) for j in range(3))<=.001:continue
            count+=1
            obj=a.copy();obj.data=a.data.copy();COL['work'].objects.link(obj)
            cutter=b.copy();cutter.data=b.data.copy();COL['work'].objects.link(cutter)
            boolean(obj,cutter,'INTERSECT')
            bm=bmesh.new();bm.from_mesh(obj.data);volume=abs(bm.calc_volume(signed=True));bm.free()
            points=[v.co for v in obj.data.vertices]
            spans=[max(v[j] for v in points)-min(v[j] for v in points) for j in range(3)] if points else [0,0,0]
            bpy.data.objects.remove(obj,do_unlink=True)
            # Coplanar contact can leave an open plane with a spurious tetrahedral
            # volume; a genuine solid penetration has extent in all three axes.
            if volume>.01 and min(spans)>.001:failures.append({'head':a.name,'printed_part':b.name,'volume_mm3':volume,'intersection_spans_mm':spans})
    result={'head_count':len(heads),'positive_intersections':failures,'broad_phase_pairs_checked':count,'scope':'screw head against printed solids; shaft/hole engagement and real component geometry excluded'}
    (OUT/'screw_head_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));return result


def check_adjustment_range():
    booms=[o for o in PRINTED if 'Sensor_Boom' in o.name]
    low_parts=[o for o in PRINTED if 'Sensor_Frame' in o.name or 'Sensor_Hole_Slider' in o.name]
    sensor=next(o for o in COMPONENTS if o.name=='RLS06_Envelope')
    moving_hardware=[o for o in COL['hardware'].objects if o.name.startswith('Sensor_height') or '_sensor_slider_' in o.name or '_RLS06_board_' in o.name]
    original={o.name:o.location.copy() for o in booms+low_parts+[sensor]+moving_hardware}
    results=[]
    for optical_x,gap in [(45,2),(45,6),(70,2),(70,6)]:
        dx=optical_x-60;dz=gap-3
        for obj in booms:obj.location=original[obj.name]+Vector((dx,0,0))
        for obj in low_parts+[sensor]:obj.location=original[obj.name]+Vector((dx,0,dz))
        for obj in moving_hardware:obj.location=original[obj.name]+Vector((dx,0,dz))
        result=check_assembly_intersections()
        head_result=check_screw_head_clearance()
        results.append({'optical_line_x_mm':optical_x,'optical_gap_mm':gap,'positive_volume_intersections':result['positive_volume_intersections'],'screw_head_intersections':head_result['positive_intersections']})
    for obj in booms+low_parts+[sensor]+moving_hardware:obj.location=original[obj.name]
    nominal=check_assembly_intersections()
    check_screw_head_clearance()
    result={'extreme_settings':results,'nominal':nominal,'all_settings_clear':all(not r['positive_volume_intersections'] and not r['screw_head_intersections'] for r in results),'scope':'printed solids, purchased catalog envelopes, encoder/caster reservations and screw heads; wiring and real component profiles excluded'}
    (OUT/'sensor_adjustment_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


def make_fit_coupon():
    coupon=box('M3_Fit_Coupon',(70,30,6),(0,0,3))
    values=[]
    for x,diameter,af in [(-24,3.2,5.6),(0,3.4,5.8),(24,3.6,6.0)]:
        hole(coupon,(x,-7),z=3,depth=12,diameter=diameter)
        hole(coupon,(x,7),z=3,depth=12,diameter=diameter)
        boolean(coupon,cylinder('nut',af/math.sqrt(3),2.8,(x,7,4.8),vertices=6))
        values.append({'x_mm':x,'hole_diameter_mm':diameter,'nut_pocket_AF_mm':af})
    bm=bmesh.new();bm.from_mesh(coupon.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(coupon.data);bm.free()
    size=write_stl(coupon,ROOT/'stl_prototypes'/'M3_Fit_Coupon.stl')
    (ROOT/'fit_coupon.json').write_text(json.dumps({'not_part_of_robot':True,'bounds_mm':size,'test_stations':values},indent=2)+'\n')
    bpy.data.objects.remove(coupon,do_unlink=True)
    print('Separate M3 fit coupon exported; excluded from assembled mass.')


def check_usb_clearance():
    keep=bpy.data.objects.get('USB_INSERTION_KEEP_OUT')
    if keep is None:
        keep=box('USB_INSERTION_KEEP_OUT',(15,20,14),(73.25,32,66.75),'reserve','reservations')
        keep.display_type='WIRE';keep.hide_render=True;keep['role']='15 mm cable insertion reservation'
    failures=[]
    lo,hi=bounds(keep)
    for part in PRINTED:
        lp,hp=bounds(part)
        if min(min(hi[j],hp[j])-max(lo[j],lp[j]) for j in range(3))<=.001:continue
        obj=part.copy();obj.data=part.data.copy();COL['work'].objects.link(obj)
        cutter=keep.copy();cutter.data=keep.data.copy();COL['work'].objects.link(cutter)
        boolean(obj,cutter,'INTERSECT')
        bm=bmesh.new();bm.from_mesh(obj.data);volume=abs(bm.calc_volume(signed=True));bm.free()
        bpy.data.objects.remove(obj,do_unlink=True)
        if volume>.01:failures.append({'part':part.name,'volume_mm3':volume})
    result={'insertion_length_mm':15,'reserved_bounds_mm':[lo,hi],'positive_printed_intersections':failures,'scope':'nominal rectangular plug clearance; actual cable dimensions and USB orientation require fit check'}
    (OUT/'usb_clearance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


def show_chassis():
    for key in ('components','reservations','studio','hardware'):
        for obj in COL[key].objects:obj.hide_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID';space.shading.color_type='MATERIAL'
                space.region_3d.view_perspective='ORTHO'
                space.region_3d.view_location=Vector((-17,0,40))
                space.region_3d.view_distance=265
    bpy.context.scene['viewport_mode']='PRINTED PARTS ONLY; purchased M3 hardware and component references hidden in viewport'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'modular_chassis_v1.blend'))
    print('Blender shows printable chassis parts only; purchased hardware and component references are hidden in the viewport.')


def point_camera(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def render_views():
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1500;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
    world=bpy.data.worlds.new('MV1_Studio_World');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.18,.23,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.65
    scene.world=world
    floor=box('Studio_floor',(1800,1800,1),(0,0,-2),'white','studio')
    for name,loc,energy,size in [('Key',(150,-220,380),1800000,250),('Fill',(-180,160,260),1100000,220),('Rim',(-160,-180,190),750000,180)]:
        data=bpy.data.lights.new('MV1_'+name,'AREA');data.energy=energy;data.shape='DISK';data.size=size
        obj=bpy.data.objects.new('MV1_'+name,data);COL['studio'].objects.link(obj);obj.location=loc;point_camera(obj,(-10,0,35))
    cam_data=bpy.data.cameras.new('MV1_Camera');cam=bpy.data.objects.new('MV1_Camera',cam_data)
    COL['studio'].objects.link(cam);cam_data.type='ORTHO';cam_data.ortho_scale=285;scene.camera=cam
    cam.location=(235,-295,235);point_camera(cam,(-13,0,31))
    scene.render.filepath=str(OUT/'assembly.png');bpy.ops.render.render(write_still=True)
    cam.location=(-14,0,400);point_camera(cam,(-14,0,0));cam_data.ortho_scale=265
    scene.render.filepath=str(OUT/'top.png');bpy.ops.render.render(write_still=True)
    saved=[]
    for obj in list(COL['components'].objects)+list(COL['hardware'].objects):
        saved.append((obj,obj.hide_render));obj.hide_render=True
    cam.location=(235,-295,235);point_camera(cam,(-13,0,31));cam_data.ortho_scale=285
    scene.render.filepath=str(OUT/'printed_structure.png');bpy.ops.render.render(write_still=True)
    for obj,hidden in saved:obj.hide_render=hidden
    # Exploded view with a recoverable second .blend file.
    originals={obj.name:obj.location.copy() for obj in bpy.context.scene.objects}
    for obj in PRINTED:
        if 'Carrier' in obj.name:obj.location.z+=70
        elif 'Tray' in obj.name:obj.location.z+=28
        elif 'Sensor' in obj.name:obj.location.x+=32
        elif 'Caster' in obj.name:obj.location.x-=25
        elif 'Pod' in obj.name or 'Clamp' in obj.name:obj.location.y+=math.copysign(25,obj.location.y);obj.location.z-=8
    for obj in COL['components'].objects:obj.hide_render=True
    for obj in COL['hardware'].objects:obj.hide_render=True
    cam_data.ortho_scale=390;cam.location=(285,-340,300);point_camera(cam,(-15,0,65))
    scene.render.filepath=str(OUT/'exploded.png');bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'modular_chassis_v1_exploded.blend'))
    for obj in bpy.context.scene.objects:obj.location=originals[obj.name]
    for obj,hidden in saved:obj.hide_render=hidden
    cam.location=(235,-295,235);point_camera(cam,(-13,0,31));cam_data.ortho_scale=285
    # Framing in the native viewport.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_distance=280
                area.spaces.active.region_3d.view_location=Vector((-10,0,35))
                area.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                area.spaces.active.clip_end=10000
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'modular_chassis_v1.blend'))
    print('Saved assembly, top, printed structure and exploded views.')
