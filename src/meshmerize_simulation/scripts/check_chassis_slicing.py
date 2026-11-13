#!/usr/bin/env python3
"""Slice each mm-scale chassis STL and save a generic editable 3MF project.

The G-code is inspection evidence only: no physical printer has been selected.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--slicer',type=Path,required=True)
    parser.add_argument('--library-path')
    parser.add_argument('--workspace',type=Path,required=True)
    args=parser.parse_args()
    model=args.workspace/'src/meshmerize_description/models/modular_chassis_v1'
    report=args.workspace/'reports/chassis/2026-10-09/modular_v1'
    out=report/'slicer_check_NOT_PRINTER_GCODE';out.mkdir(exist_ok=True)
    projects=model/'print_projects';projects.mkdir(exist_ok=True)
    env=dict(os.environ)
    if args.library_path:env['LD_LIBRARY_PATH']=args.library_path
    version=subprocess.run([str(args.slicer),'--help'],env=env,text=True,capture_output=True,check=True).stdout.splitlines()[0]
    common=[str(args.slicer),'--load',str(model/'print_settings.ini'),'--center','100,100','--threads','2']
    full_config=out/'full_profile.ini'
    subprocess.run(common+['--save',str(full_config)],env=env,check=True,capture_output=True)
    # CLI --export-3mf omits settings in this slicer release. Embed its saved
    # config in the format used by PrusaSlicer's own 3MF exporter.
    config_text='; Generic chassis slicing profile; select actual printer before use\n\n'+''.join('; '+l+'\n' for l in full_config.read_text().splitlines() if l.strip() and not l.startswith('#'))
    rows=[]
    for stl in sorted((model/'stl_prototypes').glob('*.stl')):
        output=out/(stl.stem+'.gcode')
        result=subprocess.run(common+['--export-gcode','--output',str(output),str(stl)],env=env,text=True,capture_output=True)
        log=result.stdout+'\n'+result.stderr
        (out/(stl.stem+'.log')).write_text(log)
        if result.returncode:raise RuntimeError(f'Slicing failed for {stl.name}: {log[-2000:]}')
        text=output.read_text()
        support_extrusion=0.;last_e=0.;current_type='';layers=0
        for line in text.splitlines():
            if line.startswith(';TYPE:'):current_type=line[6:]
            if line.startswith(';LAYER_CHANGE'):layers+=1
            m=re.search(r'(?:^| )E(-?[0-9.]+)',line)
            if not m:continue
            value=float(m.group(1))
            if line.startswith('G92'):last_e=value;continue
            if line.startswith('G1'):
                delta=value-last_e
                if delta>0 and 'Support material' in current_type and re.search(r'(?:^| )[XY]',line):support_extrusion+=delta
                last_e=value
        mass=re.search(r'; filament used \[g\] = ([0-9.]+)',text)
        project=projects/(stl.stem+'.3mf')
        export=subprocess.run(common+['--export-3mf','--output',str(project),str(stl)],env=env,text=True,capture_output=True)
        if export.returncode:raise RuntimeError(export.stderr)
        with zipfile.ZipFile(project,'a',compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('Metadata/Slic3r_PE.config',config_text)
        row={'part':stl.stem,'slice_success':True,'layers':layers,'support_filament_length_mm':round(support_extrusion,2),'estimated_PLA_g_including_support':float(mass.group(1)) if mass else None,'warnings':[l for l in log.splitlines() if 'warning' in l.lower() or 'error' in l.lower()],'project_3mf':str(project.relative_to(model))}
        rows.append(row);print(json.dumps(row),flush=True)
    data={'slicer':version,'profile':'generic 200 mm FFF bed; PLA, 0.4 mm nozzle, 0.2 mm layers, four walls, 25% infill, auto build-plate supports; bridges excluded from support','parts':rows,'all_sliced':len(rows)==19 and all(r['slice_success'] for r in rows),'not_a_physical_print_test':True,'gcode_is_inspection_only':True}
    (report/'slicer_validation.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':main()
