#!/usr/bin/env python3
"""Validate the one-body STL and slice a generic editable 3MF, not printer G-code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

import trimesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--slicer', type=Path, required=True)
    parser.add_argument('--library-path')
    parser.add_argument('--revision',choices=['v1','v2','v3','hardware'],default='v1')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    revision = 'hardware_chassis_v1' if args.revision=='hardware' else 'unified_skeleton_'+args.revision
    model = root/'src/meshmerize_description/models'/revision
    report = root/'reports/chassis/2026-10-09'/revision
    stl = model/(revision+'.stl')
    mesh = trimesh.load_mesh(stl, process=True)
    result = {'stl_watertight': bool(mesh.is_watertight), 'winding_consistent': bool(mesh.is_winding_consistent),
              'connected_bodies': len(mesh.split(only_watertight=False)), 'positive_volume': bool(mesh.volume > 0),
              'size_mm': mesh.extents.tolist(), 'sha256': hashlib.sha256(stl.read_bytes()).hexdigest(),
              'physical_fit_or_load_test': False, 'gcode_is_inspection_only': True}
    assert result['stl_watertight'] and result['winding_consistent'] and result['connected_bodies'] == 1
    expected_size = [140,120,26.2] if args.revision=='v3' else [182,120,35]
    assert result['positive_volume'] and all(abs(a-b) < .01 for a,b in zip(mesh.extents,expected_size))
    env = dict(os.environ)
    if args.library_path:
        env['LD_LIBRARY_PATH'] = args.library_path
    common = [str(args.slicer.resolve()), '--load', str(model/'print_settings.ini'), '--center', '100,100', '--threads', '2']
    output = report/'slicer_check_NOT_FOR_PRINTER.gcode'
    sliced = subprocess.run(common+['--export-gcode','--output',str(output),str(stl)], env=env, text=True, capture_output=True)
    log = sliced.stdout+'\n'+sliced.stderr
    (report/'slicer.log').write_text(log)
    if sliced.returncode:
        raise RuntimeError(log[-3000:])
    gcode = output.read_text()
    result['slice_success'] = True
    result['layers'] = gcode.count(';LAYER_CHANGE')
    result['warnings'] = [line for line in log.splitlines() if 'warning' in line.lower() or 'error' in line.lower()]
    for name, pattern in [('estimated_PLA_g_with_support', r'; filament used \[g\] = ([0-9.]+)'),
                           ('estimated_print_time', r'; estimated printing time \(normal mode\) = ([^\n]+)')]:
        match = re.search(pattern, gcode)
        result[name] = match.group(1) if match else None
    project = model/(revision+'.3mf')
    subprocess.run(common+['--export-3mf','--output',str(project),str(stl)], env=env, check=True, capture_output=True)
    profile = report/'generic_full_profile.ini'
    subprocess.run(common+['--save',str(profile)], env=env, check=True, capture_output=True)
    config = '; Generic one-piece skeleton; select your physical printer before printing\n\n'+''.join(
        '; '+line+'\n' for line in profile.read_text().splitlines() if line.strip() and not line.startswith('#'))
    with zipfile.ZipFile(project,'a',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('Metadata/Slic3r_PE.config',config)
    (report/'stl_and_slicer_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
