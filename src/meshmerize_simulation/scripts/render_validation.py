#!/usr/bin/env python3
"""Render a standalone evidence figure from recorded Gazebo truth samples."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from arena_oracle import ArenaOracle

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,default=Path('reports/controller_validation/gazebo_full_mission_final/mission_results.json'))
    parser.add_argument('--layout',type=Path,default=Path('src/meshmerize_simulation/config/arena_layout.json'))
    parser.add_argument('--output',type=Path,default=Path('reports/controller_validation/match_validation.png'))
    parser.add_argument('--truth-csv',type=Path,help='Continuous measured trajectory from the match harness')
    args=parser.parse_args();report=json.loads(args.report.read_text());arena=ArenaOracle(json.loads(args.layout.read_text()))
    continuous=[]
    if args.truth_csv:
        with args.truth_csv.open() as stream:
            continuous=list(csv.DictReader(stream))
    fig,(ax,timing)=plt.subplots(1,2,figsize=(12,6),gridspec_kw={'width_ratios':[1.6,1]})
    ax.set_facecolor('#18212b')
    for x,y,u,v in arena.segments:
        r=arena.width/2;ax.add_patch(Rectangle((min(x,u)-r,min(y,v)-r),abs(u-x)+2*r,abs(v-y)+2*r,facecolor='#8a929a',edgecolor='none'))
    a,b,c,d=arena.finish;ax.add_patch(Rectangle((a,b),c-a,d-b,facecolor='#cdd3d8',edgecolor='none'))
    for phases,color,label in [({'DRY_RUN','WAIT_ACTUAL'},'#f7aa41','Dry'),({'ACTUAL_RUN','COMPLETED'},'#2bafff','Actual')]:
        points=([(float(e['x_m']),float(e['y_m'])) for e in continuous if e['phase'] in phases]
                if continuous else [e['truth'] for e in report['events'] if e['phase'] in phases and e.get('truth')])
        ax.plot([p[0] for p in points],[p[1] for p in points],color=color,lw=1.5,label=label)
    ax.scatter(*arena.start,color='#80d9a8',s=30,zorder=5);ax.text(arena.start[0]+.04,arena.start[1]-.02,'START',color='white',fontsize=9)
    ax.text((a+c)/2,(b+d)/2,'FINISH',ha='center',va='center',color='#18212b',fontsize=9)
    for i,(x,y) in enumerate(arena.checkpoints):ax.text(x+.03,y+.025,f'CP{i+1}',color='#ced5db',fontsize=8)
    ax.set(xlim=(-1.15,1.15),ylim=(-1.15,1.15),aspect='equal',xlabel='World x (m)',ylabel='World y (m)',
           title='Measured Gazebo trajectory' if continuous else 'Gazebo ground truth at motion transitions')
    ax.legend(loc='upper left',facecolor='#ecf0f3',framealpha=.95)
    final=report['final'];dry=final['dry_elapsed'];actual=final['actual_elapsed'];total=final['match_elapsed'];wait=total-dry-actual
    timing.barh(2,dry,color='#f7aa41');timing.barh(1,wait,left=dry,color='#cbd1d8');timing.barh(0,actual,left=dry+wait,color='#2bafff')
    timing.text(dry/2,2,f'{dry:.1f} s',ha='center',va='center')
    timing.text(dry+wait+actual/2,0,f'{actual:.1f} s',ha='center',va='center')
    timing.axvline(330,color='#d35151',linestyle='--',lw=1,label='330 s match cap')
    timing.set(yticks=[0,1,2],yticklabels=['Actual','Replace / START','Dry'],xlim=(0,345),ylim=(-.7,2.8),xlabel='Match elapsed (s)',
               title=f'Completed in {total:.1f} / 330 s')
    timing.spines[['top','right']].set_visible(False);timing.grid(axis='x',alpha=.15);timing.legend(loc='lower left')
    timing.text(0,-1.2,f'Learned route: {final["route_distance"]:.3f} m\nIndependent centreline minimum: {arena.shortest_distance:.3f} m\n'
                f'{final["nodes"]} learned nodes; zero final wheel commands\nGlobal shortest certificate: {final["shortest_certified"]}',fontsize=10,va='top')
    fig.suptitle('CAD bot — complete dry and actual match',fontsize=16)
    caption=('Paths use continuous measured ground-truth samples. ' if continuous else 'Paths connect motion-transition samples. ')
    fig.text(.02,.02,caption+'Provisional hardware parameters; physical hardware has not been validated.',fontsize=9,color='#4b5563')
    fig.tight_layout(rect=(0,.08,1,.94));args.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(args.output,dpi=180,bbox_inches='tight')
    fig.savefig(args.output.with_suffix('.svg'),bbox_inches='tight');plt.close(fig)
if __name__=='__main__':main()
