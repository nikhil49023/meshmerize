#!/usr/bin/env python3
"""Export manifold rectangular sensor-height references in STL millimetres."""
import argparse
import json
from pathlib import Path


def block_stl(height):
    vertices = [(0,0,0),(20,0,0),(20,10,0),(0,10,0),
                (0,0,height),(20,0,height),(20,10,height),(0,10,height)]
    faces = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
             (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    lines = [f'solid height_{height}mm']
    for face in faces:
        a,b,c = (vertices[i] for i in face)
        u,v = ([b[i]-a[i] for i in range(3)],[c[i]-a[i] for i in range(3)])
        normal = [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
        size = sum(n*n for n in normal)**.5
        normal = [n/size for n in normal]
        lines += ['  facet normal ' + ' '.join(map(str,normal)), '    outer loop']
        lines += ['      vertex ' + ' '.join(map(str,p)) for p in (a,b,c)]
        lines += ['    endloop','  endfacet']
    return '\n'.join(lines + ['endsolid']) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=Path('reports/tonight/print_trials'))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {'units':'mm','calibrated':False,'parts':[]}
    for height in range(2,7):
        name = f'sensor_height_{height}mm.stl'
        (args.output_dir/name).write_text(block_stl(height))
        manifest['parts'].append({'file':name,'dimensions_mm':[20,10,height]})
    (args.output_dir/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(args.output_dir)


if __name__ == '__main__':
    main()
