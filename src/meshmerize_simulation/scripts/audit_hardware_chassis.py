#!/usr/bin/env python3
"""Check board placement and conditional balance for the hardware-aware chassis."""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[3]
MODEL=ROOT/'src/meshmerize_description/models/hardware_chassis_v1'
REPORT=ROOT/'reports/chassis/2026-10-09/hardware_chassis_v1'


def main():
    params=json.loads((MODEL/'parameters.json').read_text())
    mesh=trimesh.load_mesh(MODEL/'hardware_chassis_v1.stl',process=True)
    c=mesh.center_mass
    skeleton_center=[float(c[0]),float(-c[1]),float(50-c[2])]
    rows=params['component_layout']
    clashes=[]
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            ca,cb=np.array(a['center_mm']),np.array(b['center_mm'])
            sa,sb=np.array(a['size_mm']),np.array(b['size_mm'])
            overlap=np.minimum(ca+sa/2,cb+sb/2)-np.maximum(ca-sa/2,cb-sb/2)
            if np.all(overlap>1e-6): clashes.append([a['name'],b['name'],float(np.prod(overlap))])
    assert not clashes,clashes
    catalogue=json.loads((ROOT/'src/meshmerize_description/models/modular_chassis_v1/parameters.json').read_text())
    spec=importlib.util.spec_from_file_location('balance_geometry',Path(__file__).with_name('audit_chassis_balance.py'))
    mechanics=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mechanics)
    common=[
        dict(name='motor_L',mass_g=catalogue['motor']['mass_each_g'],center_mm=[-15.5,45,33.5]),
        dict(name='motor_R',mass_g=catalogue['motor']['mass_each_g'],center_mm=[-15.5,-45,33.5]),
        dict(name='drive_wheel_L',mass_g=catalogue['wheels']['mass_each_g'],center_mm=[0,71,33.5]),
        dict(name='drive_wheel_R',mass_g=catalogue['wheels']['mass_each_g'],center_mm=[0,-71,33.5]),
        dict(name='IR_sensor',mass_g=catalogue['sensor']['mass_g'],center_mm=[49,0,9]),
        dict(name='caster',mass_g=catalogue['caster']['mass_g'],center_mm=[-96,0,20]),
        dict(name='tape_wiring_allowance',mass_g=15,center_mm=[0,0,50]),
    ]
    cases=[]
    for label,print_mass,optional,extra in [('90g_core_hardware',90,False,[]),
            ('110g_core_hardware',110,False,[]),('110g_with_optional_boards',110,True,[]),
            ('solid_density_with_optional_boards',mesh.volume*.00124,True,[]),
            ('110g_with_optional_and_50g_front_payload',110,True,[dict(name='unidentified_front_payload',mass_g=50,center_mm=[49,0,55])])]:
        components=common+[dict(name=r['name'],mass_g=r['mass_g'],center_mm=r['center_mm']) for r in rows if optional or not r.get('optional')]+extra
        components+=[dict(name='printed_skeleton',mass_g=print_mass,center_mm=skeleton_center)]
        mass=sum(r['mass_g'] for r in components)
        com=np.sum([np.array(r['center_mm'])*r['mass_g'] for r in components],axis=0)/mass
        reactions=[mechanics.reactions(com,math.radians(phi)) for phi in range(360)]
        minimum=min(float(np.min(r)) for r in reactions)
        cases.append(dict(case=label,estimated_mass_g=round(mass,2),estimated_com_mm=com.round(3).tolist(),
                          all_360_caster_orientations_statically_inside_support_triangle=minimum>0,
                          minimum_any_wheel_load_fraction=round(minimum,4),
                          caster_load_fraction_range=[round(min(float(r[2]) for r in reactions),4),round(max(float(r[2]) for r in reactions),4)]))
    assert all(case['all_360_caster_orientations_statically_inside_support_triangle'] for case in cases)
    result=dict(status='Nominal placement and conditional static calculation; physical assembly untested',
                component_envelope_pair_clashes=clashes,skeleton_centroid_mm=skeleton_center,
                static_cases=cases,sensor_level_gap_mm=3,
                sensor_front_edge_pitch_contact_deg=round(math.degrees(mechanics.root_between(lambda t:mechanics.height_at_pitch(62.5,3,t),0,math.radians(10))),3),
                caster_spacers=[dict(measured_caster_height_mm=h,rigid_spacer_mm=35-h) for h in (30,32.5,35)],
                assumptions=['Board sizes and masses are nominal; regulator and extra sensor masses are placeholders.',
                             'Uniform effective printed density approximates centre of mass; slicer infill/walls change it.',
                             'Equal 67 mm drive wheels, level ground and a 35 mm effective caster height after rigid shim.',
                             'Caster trail 11.5 mm, track 142 mm; no flex, wire snagging, acceleration or impacts modelled.',
                             'Static support margin does not guarantee the IR sensor cannot touch during motion.'])
    (REPORT/'layout_and_balance_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
