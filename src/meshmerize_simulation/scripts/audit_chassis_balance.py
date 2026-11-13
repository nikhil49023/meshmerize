#!/usr/bin/env python3
"""Conditional static balance and rigid-body clearance audit, not a motion simulation."""
import copy
import json
import math
from pathlib import Path

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[3]
REPORT=ROOT/'reports/chassis/2026-10-09/unified_skeleton_v2'
G=9.80665
AXLE_Z=33.5
TRACK=142
CASTER_AXIS_X=-90
TRAIL=11.5
PAD_Z=35
CASTER_RADIUS=12.7
SENSOR_Z=3
SENSOR_LINE_X=60
SENSOR_LOW_FRONT_X=62.5


def root_between(fn,lo,hi):
    assert fn(lo)*fn(hi)<=0
    for _ in range(70):
        mid=(lo+hi)/2
        if fn(lo)*fn(mid)<=0:
            hi=mid
        else:
            lo=mid
    return (lo+hi)/2


def height_at_pitch(x,z,angle,drive_radius=AXLE_Z):
    return drive_radius+(z-AXLE_Z)*math.cos(angle)-x*math.sin(angle)


def caster_pose_angle(height,phi,drive_radius=AXLE_Z):
    wheel_x=CASTER_AXIS_X-TRAIL*math.cos(phi)
    wheel_z=PAD_Z-height+CASTER_RADIUS
    def gap(angle):
        projected_radius=CASTER_RADIUS*math.sqrt(1-(math.sin(angle)*math.sin(phi))**2)
        return height_at_pitch(wheel_x,wheel_z,angle,drive_radius)-projected_radius
    return root_between(gap,math.radians(-12),math.radians(12))


def reactions(com,phi,acceleration_x=0,acceleration_y=0):
    cx=CASTER_AXIS_X-TRAIL*math.cos(phi)
    cy=-TRAIL*math.sin(phi)
    # Point-contact, level-floor model with constant height and angular momentum.
    effective=np.array(com[:2])-com[2]*np.array([acceleration_x,acceleration_y])/G
    matrix=np.array([[1,1,1],[0,0,cx],[-TRACK/2,TRACK/2,cy]])
    return np.linalg.solve(matrix,[1,*effective])


def main():
    mesh=trimesh.load_mesh(ROOT/'src/meshmerize_description/models/unified_skeleton_v2/unified_skeleton_v2.stl',process=True)
    c=mesh.center_mass
    skeleton_center=[float(c[0]),float(-c[1]),float(50-c[2])]
    solid_mass=float(mesh.volume)*.00124
    catalog=json.loads((ROOT/'src/meshmerize_description/models/modular_chassis_v1/parameters.json').read_text())
    # Current V2 positions; component centres/masses are estimates, not measured.
    components=[
        {'name':'left_motor','mass_g':catalog['motor']['mass_each_g'],'center_mm':[-15.5,45,33.5]},
        {'name':'right_motor','mass_g':catalog['motor']['mass_each_g'],'center_mm':[-15.5,-45,33.5]},
        {'name':'left_drive_wheel_including_hub','mass_g':catalog['wheels']['mass_each_g'],'center_mm':[0,71,33.5]},
        {'name':'right_drive_wheel_including_hub','mass_g':catalog['wheels']['mass_each_g'],'center_mm':[0,-71,33.5]},
        {'name':'AAA_pack_including_holder','mass_g':catalog['batteries']['aaa']['mass_g'],'center_mm':[-28,0,40]},
        {'name':'PP3_pack','mass_g':catalog['batteries']['pp3']['mass_g'],'center_mm':[38,0,39.75]},
        {'name':'L298N','mass_g':catalog['electronics']['driver']['mass_g'],'center_mm':[-30,-37,60]},
        {'name':'ESP32','mass_g':catalog['electronics']['esp32']['mass_g'],'center_mm':[38,42,55]},
        {'name':'RLS06','mass_g':catalog['sensor']['mass_g'],'center_mm':[49,0,9]},
        {'name':'caster','mass_g':catalog['caster']['mass_g'],'center_mm':[-96,0,20]},
        {'name':'tape_wires_fasteners_allowance','mass_g':15,'center_mm':[0,0,50]},
    ]
    cases=[]
    for name,part_mass,extra in [
        ('70g_print_illustrative',70,[]),('90g_print_illustrative',90,[]),
        ('110g_print_illustrative',110,[]),('solid_PLA_upper_density',solid_mass,[]),
        ('90g_print_plus_two_extra_PP3_at_front',90,[{'name':'extra_front_batteries','mass_g':73,'center_mm':[38,0,50]}]),
        ('90g_print_plus_100g_unknown_front_payload',90,[{'name':'unknown_front_payload','mass_g':100,'center_mm':[49,0,55]}]),
    ]:
        rows=copy.deepcopy(components)+extra+[{'name':'skeleton_uniform_effective_density','mass_g':part_mass,'center_mm':skeleton_center}]
        mass=sum(row['mass_g'] for row in rows)
        com=[sum(row['mass_g']*row['center_mm'][i] for row in rows)/mass for i in range(3)]
        samples=[reactions(com,math.radians(phi)) for phi in range(360)]
        cases.append({'case':name,'estimated_mass_g':round(mass,3),'estimated_com_mm':[round(v,3) for v in com],
                      'static_all_360_caster_orientations_inside_support_triangle':bool(min(float(np.min(s)) for s in samples)>0),
                      'caster_static_load_fraction_range':[round(min(float(s[2]) for s in samples),4),round(max(float(s[2]) for s in samples),4)],
                      'minimum_any_wheel_load_fraction':round(min(float(np.min(s)) for s in samples),4),
                      'ideal_forward_deceleration_caster_unloading_m_s2':round(-G*com[0]/com[2],3) if com[0]<0 else 0,
                      'basis':'uniform effective skeleton density; catalog masses and estimated centres; level point contacts'})
    mismatch=[]
    for h in (30,32,35,38,40):
        angles=[caster_pose_angle(h,math.radians(phi)) for phi in range(0,360,5)]
        gaps=[height_at_pitch(SENSOR_LOW_FRONT_X,SENSOR_Z,angle) for angle in angles]
        mismatch.append({'actual_caster_mounting_height_mm':h,'nose_down_pitch_deg_range':[round(math.degrees(min(angles)),3),round(math.degrees(max(angles)),3)],
                         'lowest_optical_front_edge_gap_mm_range':[round(min(gaps),3),round(max(gaps),3)]})
    pitch_contact={}
    for label,x in [('optical_line',SENSOR_LINE_X),('illustrated_optical_front_edge',SENSOR_LOW_FRONT_X),('conservative_full_sensor_envelope_front',66)]:
        angle=root_between(lambda t:height_at_pitch(x,SENSOR_Z,t),0,math.radians(10))
        pitch_contact[label]={'x_mm':x,'nose_down_contact_angle_deg':round(math.degrees(angle),3)}
    result={'status':'conditional calculation; physical balance and clearance are NOT verified',
            'coordinate_system':'X forward from axle, Y left, Z above nominal level floor',
            'skeleton_volume_centroid_mm':skeleton_center,'solid_PLA_skeleton_mass_g':solid_mass,
            'component_assumptions':components,'static_cases':cases,
            'sensor_level_gap_mm':SENSOR_Z,'sensor_pitch_contact':pitch_contact,
            'caster_height_sensitivity':mismatch,
            'assumptions':['Uniform effective printed density is a sensitivity model, not the actual wall/infill distribution.',
                           'Catalog masses, battery choice, leads and internal mass distributions are not measured.',
                           'Equal 67 mm drive wheels, no chassis flex, no tyre compression and a flat floor.',
                           'Caster contact geometry follows 11.5 mm trail and a 25.4 mm wheel; actual caster dimensions remain unknown.',
                           'Negative calculated sensor gap means a collision, not a realizable resting pose.',
                           'Dynamic threshold ignores changing pitch angular momentum, drive-wheel spin, friction, impacts and compliance.'],
            'sources':{'mechanics':'https://underactuated.mit.edu/humanoids.html',
                       'sensor':'https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf'}}
    REPORT.mkdir(parents=True,exist_ok=True)
    (REPORT/'balance_and_clearance_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'static_cases':cases,'sensor_pitch_contact':pitch_contact,'caster_height_sensitivity':mismatch},indent=2))


if __name__=='__main__':
    main()
