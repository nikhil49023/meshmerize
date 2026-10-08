#!/usr/bin/env python3
"""Render the study dimensions directly from the prototype OpenSCAD source."""
import argparse
from pathlib import Path
import re

from ament_index_python.packages import get_package_share_directory
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    model = Path(get_package_share_directory('meshmerize_description')) / 'models/hardware_prototype/prototype.scad'
    parser.add_argument('--model', type=Path, default=model)
    parser.add_argument('--output-dir', type=Path, default=Path('reports/tonight/prototype'))
    args = parser.parse_args()
    values = {name:float(number) for name,number in re.findall(r'^(\w+) = (-?[\d.]+);',args.model.read_text(),re.MULTILINE)}
    fig,ax = plt.subplots(figsize=(8,9.5))
    width,length,rear = values['base_width'],values['base_length'],values['base_rear_x']
    diameter,tread,track = values['wheel_diameter'],values['wheel_width'],values['wheel_track']
    ax.add_patch(Rectangle((-width/2,rear),width,length,facecolor='#e2e8f0',edgecolor='#334155',label='Slotted base'))
    for side in (-1,1):
        ax.add_patch(Rectangle((side*track/2-tread/2,-diameter/2),tread,diameter,facecolor='#1e293b'))
    for x in (-55,-20,20,50):
        for y in (-35,0,35):
            ax.add_patch(Rectangle((y-values['slot_width']/2,x-values['slot_length']/2),
                                   values['slot_width'],values['slot_length'],facecolor='white',edgecolor='#64748b'))
    offset = values['sensor_offset']
    ax.add_patch(Rectangle((-30,offset-9),60,18,facecolor='#fb923c',edgecolor='#9a3412'))
    ax.text(0,offset,'Sensor carrier\nfit pending',ha='center',va='center',fontsize=9)
    ax.add_patch(Rectangle((-25,-25),50,50,facecolor='#38bdf8',alpha=.2))
    ax.text(0,-17,'Battery keepout\nillustrative',ha='center',va='center',fontsize=9)
    ax.plot([-track/2,track/2],[0,0],color='#2563eb',linewidth=1.5)
    ax.annotate('',(-track/2,-42),(track/2,-42),arrowprops={'arrowstyle':'<->'})
    ax.text(0,-48,f'{track:g} mm wheel track — unmeasured',ha='center',fontsize=9)
    ax.annotate('',(0,110),(0,95),arrowprops={'arrowstyle':'->','lw':2})
    ax.text(0,116,'FRONT',ha='center')
    ax.set(xlim=(-100,100),ylim=(-100,125),aspect='equal',xlabel='Lateral position (mm)',ylabel='Forward position from axle (mm)')
    ax.set_title('Adjustable hardware prototype — top view\nStudy dimensions; not a fitted chassis')
    ax.grid(alpha=.2)
    fig.tight_layout(rect=(0,.08,1,1))
    fig.text(.5,.02,f'{diameter:g} × {tread:g} mm existing wheels • Outside wheel width {track+tread:g} mm\nMotor mounts, sensor footprint and support height await lab measurements',ha='center',fontsize=9)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for suffix in ('svg','png'):
        fig.savefig(args.output_dir/f'layout.{suffix}',dpi=160,bbox_inches='tight')
    plt.close(fig)
    print(args.output_dir/'layout.svg')


if __name__ == '__main__':
    main()
