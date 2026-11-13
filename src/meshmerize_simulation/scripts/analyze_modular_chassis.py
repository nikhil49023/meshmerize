#!/usr/bin/env python3
"""Check exported STL solids, calculate nominal inertia and draw dimensions.

Requires numpy, trimesh and matplotlib. These calculations use catalog masses,
catalog bounding-box centroids and solid PLA, not measured component inertias.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import numpy as np
import trimesh


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--report-dir',type=Path,required=True)
    args=parser.parse_args()
    model,report=args.model_dir,args.report_dir
    params=json.loads((model/'parameters.json').read_text())
    geo=json.loads((report/'geometry_report.json').read_text())
    intersections=json.loads((report/'assembly_intersections.json').read_text())
    meshes=[];bodies=[]
    for part in geo['parts']:
        path=model/'stl_prototypes'/(part['part']+'.stl')
        mesh=trimesh.load(path,force='mesh')
        check={'part':part['part'],'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'connected_bodies':mesh.body_count,'positive_volume':bool(mesh.volume>0),'stl_bounds_mm':mesh.extents.tolist(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        meshes.append(check)
        # STL bed orientation is recorded; rotate self-inertia back into assembly axes.
        rotation=trimesh.transformations.euler_matrix(*part['print_rotation_euler_rad'])[:3,:3]
        I=rotation.T @ mesh.moment_inertia @ rotation * 1.24e-12
        bodies.append((part['solid_PLA_mass_g']/1000,np.array(part['volume_centroid_mm'])/1000,I))
    for row in geo['mass_rows'][len(geo['parts']):]:
        m=row['mass_g']/1000;center=np.array(row['center_mm'])/1000
        if row['name'].endswith('_Tyre'):
            r=.0335;w=.020
            inertia=np.diag([m*(3*r*r+w*w)/12,m*r*r/2,m*(3*r*r+w*w)/12])
        elif row['name']=='hardware_budget':
            inertia=np.zeros((3,3))
        else:
            names={'Left_BO_motor':params['motor']['body_envelope'],'Right_BO_motor':params['motor']['body_envelope'],'AAA_Battery':[53,50,12],'PP3_Battery':[48.5,26.5,17.5],'DRIVER':[43,43,27],'ESP32':[51.5,28.5,13.5],'PASSIVE':[35,45,10],'IMU':[20.5,15.6,3.2],'RLS06_Envelope':[34,70,12],'CASTER_Catalog_Envelope':[45,35,35]}
            a,b,c=np.array(names[row['name']])/1000
            inertia=np.diag([m*(b*b+c*c)/12,m*(a*a+c*c)/12,m*(a*a+b*b)/12])
        bodies.append((m,center,inertia))
    total=sum(m for m,_,_ in bodies)
    com=sum(m*p for m,p,_ in bodies)/total
    def about(origin):
        result=np.zeros((3,3))
        for m,p,I in bodies:
            d=p-origin;result+=I+m*(np.dot(d,d)*np.eye(3)-np.outer(d,d))
        return result
    I_com=about(com);I_pivot=about(np.array([0,0,com[2]]))
    a=-com[0];h=com[2];trail=params['caster']['trail']/1000;axis=-params['caster']['axis_x']/1000
    rear=[a/(axis+trail),a/(axis-trail)]
    result={'geometry_checks':meshes,'all_STLs_watertight_and_single_body':all(m['watertight'] and m['winding_consistent'] and m['positive_volume'] and m['connected_bodies']==1 for m in meshes),'no_positive_assembly_intersections':not intersections['positive_volume_intersections'],'nominal_model_mass_kg':total,'nominal_CoM_m':com.tolist(),'nominal_inertia_at_CoM_kg_m2':I_com.tolist(),'nominal_inertia_at_drive_pivot_height_kg_m2':I_pivot.tolist(),'rear_static_load_fraction_over_caster_orientation':rear,'geometric_forward_tip_braking_acceleration_m_s2':9.80665*a/h,'assumptions':['solid PLA density 1.24 g/cm3; actual infill mass and CoM must be measured','purchased component centres at catalog-envelope centres','purchased components modelled as uniform boxes; wheel pair as uniform cylinders','15 g hardware mass approximated at (0,0,47) mm with zero self-inertia; reconcile actual screw BOM mass','caster geometry follows updated catalog; physical fit not yet tested','regulator, encoder parts and unresolved wiring masses excluded','level rigid floor, fixed nominal wheel contacts, no compliance or friction model'],'fit_release':False}
    (report/'stl_and_dynamics_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    assert result['all_STLs_watertight_and_single_body'], 'Repair STL solids before release'
    assert result['no_positive_assembly_intersections'], 'Resolve positive assembly intersections'
    fig,(ax,side)=plt.subplots(1,2,figsize=(14,7),gridspec_kw={'width_ratios':[1.25,1]})
    ax.add_patch(Rectangle((-70,-60),140,120,fc='#b8d0dc',ec='#264653',lw=1.4))
    track=params['wheels']['track'];width=track+params['wheels']['width']
    for y in (-track/2,track/2):ax.add_patch(Rectangle((-33.5,y-10),67,20,fc='#343a40'))
    for part in geo['parts']:
        if 'Tray' in part['part']:
            lo,hi=part['assembly_bounds_mm'];ax.add_patch(Rectangle(lo[:2],hi[0]-lo[0],hi[1]-lo[1],fc='#e98b52',alpha=.65))
    ax.add_patch(Rectangle((28,-40),42,80,fc='none',ec='#008c95',lw=2))
    caster_x=params['caster']['axis_x']
    ax.add_patch(Circle((caster_x,0),28.5,fc='none',ec='#b57220',ls='--'))
    contact_x=caster_x-params['caster']['trail']
    ax.scatter([0,0,contact_x],[track/2,-track/2,0],c='#333',s=20)
    ax.plot([0,0,contact_x,0],[track/2,-track/2,0,track/2],ls=':',color='#666')
    ax.scatter([com[0]*1000],[com[1]*1000],marker='+',s=180,c='#b21f2d',lw=2)
    ax.text(-28,0,'AAA tray',ha='center',va='center',fontsize=9)
    ax.text(38,0,'PP3 tray',ha='center',va='center',fontsize=9)
    ax.text(caster_x,37,'57 mm full caster sweep',ha='center',fontsize=8)
    ax.text(49,-44,'Sensor frame',ha='center',fontsize=8)
    def dimension(axis,start,end,label,offset=(0,0)):
        axis.annotate('',end,start,arrowprops={'arrowstyle':'<->','color':'#222','lw':1})
        mid=(np.array(start)+np.array(end))/2+np.array(offset)
        axis.text(*mid,label,ha='center',va='center',fontsize=8,bbox={'facecolor':'white','edgecolor':'none','pad':2})
    dimension(ax,(102,-width/2),(102,width/2),f'{width} mm\nover tyres',offset=(15,0))
    dimension(ax,(-120,-98),(85,-98),'205 mm guarded length',offset=(0,-8))
    ax.axvline(0,color='#326fa8',ls='--',lw=.8)
    ax.set(xlim=(-128,131),ylim=(-114,96),aspect='equal',xlabel='x: forward from axle (mm)',ylabel='y: lateral (mm)',title='Top: chassis interfaces and support geometry')
    side.add_patch(Circle((0,33.5),33.5,fc='#343a40'))
    side.add_patch(Rectangle((-70,47),140,3,fc='#264653'))
    side.add_patch(Rectangle((-54.5,34),53,12,fc='#e98b52'))
    side.add_patch(Rectangle((13.75,31),48.5,17.5,fc='#e98b52'))
    side.add_patch(Rectangle((32,3),34,12,fc='#008c95'))
    side.add_patch(Circle((contact_x,12.7),12.7,fc='#aaa',ec='#555'))
    side.add_patch(Rectangle((-59.5,68),43,27,fc='#c45050',alpha=.7))
    side.scatter([com[0]*1000],[com[2]*1000],marker='+',s=140,c='#b21f2d',lw=2)
    side.axhline(0,c='#333',lw=1)
    dimension(side,(88,0),(88,3),'3 mm optical target',offset=(11,7))
    dimension(side,(-38,0),(-38,47),'Deck\nunderside\n47 mm',offset=(-14,0))
    side.annotate('L298N top: 95 mm',xy=(-38,95),xytext=(2,84),fontsize=8,arrowprops={'arrowstyle':'-','lw':.7})
    side.text(-110,37,'Caster mount\n35 mm',fontsize=8)
    side.set(xlim=(-120,126),ylim=(-12,100),aspect='equal',xlabel='x (mm)',ylabel='z above floor (mm)',title='Side: height stack and low batteries')
    fig.suptitle('Modular chassis V1 — dimensioned fit prototype',fontsize=15)
    fig.text(.5,.015,'Red crosses: nominal solid-PLA CoM • Catalog envelopes, not measured component profiles • 220 mm rulebook cube',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.12,1,.93))
    for ext in ('svg','png','pdf'):fig.savefig(report/f'dimensions.{ext}',dpi=160)
    print(json.dumps({'STL_checks_pass':True,'assembly_checks_pass':True,'mass_kg':total,'CoM_mm':(com*1000).tolist(),'Izz_pivot_kg_m2':I_pivot[2,2],'rear_load_percent':[v*100 for v in rear]}))


if __name__=='__main__':
    main()
