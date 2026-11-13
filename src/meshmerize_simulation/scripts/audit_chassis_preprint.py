#!/usr/bin/env python3
"""Audit the existing chassis exports and wiring reservations without changing CAD.

Python requires numpy and trimesh. Optional Blender checks use a separate
background process; the original blend file is loaded but never saved.
Connector sizes and wire diameters below are explicit sensitivity scenarios,
not measurements of the team's hardware.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / 'src/meshmerize_description/models/hardware_chassis_v1'
NS = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def box_overlap(a, b):
    ca, cb = np.array(a['center_mm']), np.array(b['center_mm'])
    sa, sb = np.array(a['size_mm']), np.array(b['size_mm'])
    overlap = np.minimum(ca + sa / 2, cb + sb / 2) - np.maximum(ca - sa / 2, cb - sb / 2)
    return float(np.prod(overlap)) if np.all(overlap > 1e-6) else 0.0


def project_audit(stl):
    with zipfile.ZipFile(MODEL / 'hardware_chassis_v1.3mf') as archive:
        xml = ET.fromstring(archive.read('3D/3dmodel.model'))
        obj = xml.find('m:resources/m:object', NS)
        vertices = [[float(v.attrib[k]) for k in ('x', 'y', 'z')]
                    for v in obj.findall('m:mesh/m:vertices/m:vertex', NS)]
        faces = [[int(t.attrib[k]) for k in ('v1', 'v2', 'v3')]
                 for t in obj.findall('m:mesh/m:triangles/m:triangle', NS)]
        project = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
        build = xml.find('m:build/m:item', NS)
        # 3MF matrices store the three basis vectors followed by translation.
        if 'transform' in build.attrib:
            values = np.array([float(v) for v in build.attrib['transform'].split()])
            transform = np.eye(4)
            transform[:3, :3] = values[:9].reshape(3, 3).T
            transform[:3, 3] = values[9:]
            project.apply_transform(transform)
        config = archive.read('Metadata/Slic3r_PE.config').decode()
        settings = dict(re.findall(r'^;[ \t]*([^;=\r\n]+?)[ \t]*=[ \t]*([^\r\n]*)$', config, re.M))
        # Centering may differ between an STL and the project; compare recentered
        # vertices as well as volume, dimensions and face count.
        a = stl.vertices - stl.bounds.mean(axis=0)
        b = project.vertices - project.bounds.mean(axis=0)
        def sorted_rows(rows):
            rows = np.round(rows, 3)
            return rows[np.lexsort((rows[:, 2], rows[:, 1], rows[:, 0]))]
        same = a.shape == b.shape and np.allclose(sorted_rows(a), sorted_rows(b), atol=.002)
        return {
            'unit': xml.attrib.get('unit', 'millimeter'),
            'mesh_objects': len(xml.findall('m:resources/m:object/m:mesh', NS)),
            'same_recentered_vertices_as_stl': bool(same),
            'project_size_mm': project.extents.tolist(),
            'project_volume_mm3': float(project.volume),
            'project_faces': len(project.faces), 'stl_faces': len(stl.faces),
            'generic_profile': {k: settings.get(k) for k in (
                'bed_shape', 'printer_model', 'gcode_flavor', 'start_gcode',
                'end_gcode', 'layer_height', 'perimeters', 'support_material_buildplate_only')},
            'p1s_print_job_prepared': False,
        }


def wiring_scenarios():
    # Assembly axes: X forward, Y left, Z from floor. Routes exclude the final
    # connection to an unmeasured terminal; they test free-space trunks only.
    routes = [
        {'name': 'signal_trunk', 'diameter_mm': 3,
         'points_mm': [[4, 30, 54], [-61, 30, 54], [-61, -5, 54], [-80.5, -5, 54]]},
        {'name': 'power_trunk', 'diameter_mm': 3,
         'points_mm': [[-80.5, -58, 54], [40, -58, 54], [40, -50, 54]]},
        {'name': 'sensor_individual_wire_existing_slot', 'diameter_mm': 2,
         'points_mm': [[25, 24, 25], [55.2, 24, 25], [55.2, 38, 25], [55.2, 38, 54]]},
        {'name': 'sensor_bundle_existing_slot', 'diameter_mm': 4,
         'points_mm': [[25, 24, 25], [55.2, 24, 25], [55.2, 38, 25], [55.2, 38, 54]]},
    ]
    boxes = []
    for width, depth in ((3, 11), (4, 11), (4, 14)):
        for x in (-94.7, -69.3):
            boxes.append({'name': f'header_{width}mm_wide_{depth}mm_deep_x{x}',
                          'size_mm': [width, 43, depth],
                          'center_mm': [x, 31.5, 51 - depth / 2],
                          'assumption': 'Includes connector/wire reservation below PCB at Z=51; unmeasured'})
    for side in (-1, 1):
        boxes.append({'name': f'motor_rear_solder_lead_side_{side}',
                      'size_mm': [4, 10, 5], 'center_mm': [-44, side * 45, 33.5],
                      'assumption': '4 mm rearward terminal/lead exit behind assumed motor rear face X=-42; unmeasured'})
    return routes, boxes


def draw_routing(assembly, params, routes, destination):
    """Engineering plan view; optional opening is a recommendation, not new CAD."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
    fig, ax = plt.subplots(figsize=(14, 9))
    fig.patch.set_facecolor('#f8fafb')
    ax.set_facecolor('#f8fafb')
    # Actual top-deck triangles preserve the windows and retention slots.
    tri = assembly.triangles
    top = tri[np.all(np.abs(tri[:, :, 2] - 50) < .002, axis=1), :, :2]
    ax.add_collection(PolyCollection(top, facecolor='#d7e5e7', edgecolor='none', zorder=0))
    labels = {'L298N': 'L298N driver', 'ESP32': 'ESP32', 'AAA': 'AAA holder', 'PP3': '9 V basket',
              'Wiring_board': 'Signal / divider PCB', 'Regulator': 'Regulator area',
              'IMU': 'IMU', 'Aux_sensor': 'Spare PCB'}
    for part in params['component_layout']:
        x, y, z = part['center_mm']; sx, sy, sz = part['size_mm']
        color = '#f8e8d6' if part['name'] in ('L298N', 'Regulator') else '#e8eef6'
        ax.add_patch(Rectangle((x-sx/2, y-sy/2), sx, sy, facecolor=color,
                               edgecolor='#65707b', linewidth=1.2, zorder=1))
        ax.text(x, y, labels[part['name']], ha='center', va='center', fontsize=8.5, zorder=3)
    for side in (-1, 1):
        ax.add_patch(Rectangle((-33.5, side*71-10), 67, 20, facecolor='#3d4650', zorder=1))
        ax.text(0, side*71, '67 mm wheel', color='white', ha='center', va='center', fontsize=8)
        ax.add_patch(Rectangle((-46, side*45-5), 4, 10, facecolor='#e88f68',
                               edgecolor='#a13a1e', zorder=4))
    ax.add_patch(Circle((-90, 0), 28.5, fill=False, ls='--', color='#65707b', lw=1.2))
    ax.text(-103, -1, 'Caster\nsweep', ha='center', va='center', fontsize=8)
    ax.add_patch(Rectangle((32, -35), 34, 70, fill=False, edgecolor='#75569a', ls='--'))
    for y in (-25, -15, -5, 5, 15, 25):
        ax.add_patch(Circle((60, y), 1.9, color='#75569a', zorder=2))
    colors = ['#2877b8', '#c75b36', '#7855a0']
    for route, color in zip(routes[:3], colors):
        points = np.array(route['points_mm'])
        ax.plot(points[:, 0], points[:, 1], color=color, linewidth=2.5, marker='o', ms=3, zorder=5)
        for a, b in zip(points, points[1:]):
            if np.linalg.norm(a[:2]-b[:2]) > 3:
                ax.add_patch(FancyArrowPatch(a[:2], b[:2], arrowstyle='->',
                                            mutation_scale=12, color=color, lw=1.8, zorder=6))
    ax.add_patch(Rectangle((52.7, 36.5), 5, 3, fill=False, edgecolor='#a13a1e', lw=2, zorder=7))
    ax.annotate('Existing 5 × 3 mm slot:\n2 mm wire clears; 4 mm bundle clashes',
                xy=(55.2, 38), xytext=(82, 59), fontsize=8.5, color='#783b25',
                arrowprops={'arrowstyle': '->', 'color': '#783b25'})
    ax.add_patch(Rectangle((54, 27), 10, 6, fill=False, edgecolor='#ce8c18', lw=2, ls='--', zorder=6))
    ax.annotate('Candidate harness exit\n10 × 6 mm; requires CAD revision',
                xy=(59, 30), xytext=(82, 35), fontsize=8.5, color='#916114',
                arrowprops={'arrowstyle': '->', 'color': '#916114'})
    ax.annotate('Motor rear lead area:\nmeasure solder + heatshrink before relief',
                xy=(-44, -45), xytext=(-107, -103), fontsize=8.5, color='#783b25',
                arrowprops={'arrowstyle': '->', 'color': '#783b25'})
    ax.annotate('USB exits outward', xy=(-82, 61), xytext=(-105, 96), fontsize=8.5,
                arrowprops={'arrowstyle': '->', 'color': '#65707b'})
    ax.axvline(0, ymin=.15, ymax=.84, color='#7c8b91', ls=':', lw=1)
    ax.text(2, -88, 'Drive axle: X = 0', fontsize=8.5, color='#65707b')
    ax.text(88, -4, 'FRONT →\nIR optics below', fontsize=9, ha='left', color='#75569a')
    ax.plot([], [], color=colors[0], lw=2.5, label='Signal trunk on deck at Z = 54 mm')
    ax.plot([], [], color=colors[1], lw=2.5, label='Power trunk on deck at Z = 54 mm')
    ax.plot([], [], color=colors[2], lw=2.5, label='Individual sensor wire below deck; rise through slot')
    ax.legend(loc='lower right', frameon=False, fontsize=8)
    ax.set_xlim(-128, 158); ax.set_ylim(-110, 109); ax.set_aspect('equal')
    ax.set_xlabel('X forward from drive axle (mm)'); ax.set_ylabel('Y left (mm)')
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_title('CHASSIS AUDIT — PROPOSED WIRING ROUTES', loc='left', fontsize=15, pad=32)
    ax.text(0, 1.025, 'Soldered wires / compact connectors • nominal hardware • terminal connections and bends need bench fit',
            transform=ax.transAxes, fontsize=9, color='#58666d')
    fig.tight_layout()
    fig.savefig(destination / 'wiring_routes.png', dpi=180)
    fig.savefig(destination / 'wiring_routes.svg')
    plt.close(fig)


BLENDER_CODE = r'''
import bpy, bmesh, json
from mathutils import Vector
from pathlib import Path
payload=json.loads(Path(INPUT).read_text())
scene=bpy.data.scenes['Hardware_Chassis_V1_Reference']
bpy.context.window.scene=scene
body=bpy.data.objects['Hardware_Chassis_V1_Body']
def volume(obj):
    mesh=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm=bmesh.new(); bm.from_mesh(mesh); bm.transform(obj.matrix_world)
    result=abs(bm.calc_volume(signed=True)); bm.free()
    obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    return result
def intersection(collider):
    test=body.copy(); test.data=body.data.copy(); scene.collection.objects.link(test)
    modifier=test.modifiers.new('Audit intersection','BOOLEAN')
    modifier.operation='INTERSECT'; modifier.solver='EXACT'; modifier.object=collider
    result=volume(test)
    data=test.data; bpy.data.objects.remove(test,do_unlink=True); bpy.data.meshes.remove(data)
    return result
def cube(row):
    bpy.ops.mesh.primitive_cube_add(size=1,location=row['center_mm'])
    obj=bpy.context.object; obj.name='AUDIT_'+row['name']; obj.dimensions=row['size_mm']
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return obj
def cylinder(a,b,radius):
    a,b=Vector(a),Vector(b); delta=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius,depth=delta.length,location=(a+b)/2)
    obj=bpy.context.object; obj.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    return obj
def discard(obj):
    mesh=obj.data; bpy.data.objects.remove(obj,do_unlink=True); bpy.data.meshes.remove(mesh)
references=[]
for obj in list(scene.objects):
    if obj.type=='MESH' and obj.get('illustration_only'):
        references.append({'name':obj.name,'kind':obj.get('check_kind'),
                           'intersection_mm3':round(intersection(obj),6),
                           'bounds_mm':[[round(float(v),4) for v in co] for co in (
                             [min((obj.matrix_world @ Vector(c))[i] for c in obj.bound_box) for i in range(3)],
                             [max((obj.matrix_world @ Vector(c))[i] for c in obj.bound_box) for i in range(3)])]})
extra=[]
for row in payload['boxes']:
    obj=cube(row); extra.append(dict(row,intersection_mm3=round(intersection(obj),6))); discard(obj)
routes=[]
for row in payload['routes']:
    segments=[]
    for a,b in zip(row['points_mm'],row['points_mm'][1:]):
        obj=cylinder(a,b,row['diameter_mm']/2)
        segments.append({'from_mm':a,'to_mm':b,'intersection_mm3':round(intersection(obj),6)})
        discard(obj)
    routes.append(dict(row,segments=segments,
                       straight_segments_clear_of_printed_chassis=all(s['intersection_mm3']<.05 for s in segments)))
out={'blender_version':bpy.app.version_string,'assembly_volume_mm3':volume(body),
     'nominal_skeleton_checks':references,'connector_sensitivity_checks':extra,'wire_trunk_checks':routes,
     'limits':['Box and wire sizes are sensitivity assumptions, not measured hardware.',
               'Straight cylinders omit bends, service loops and attachment clips.',
               'Tests check the skeleton; wire-to-component clearance is checked separately.',
               'Final terminal connections and retention straps are not modelled.']}
Path(OUTPUT).write_text(json.dumps(out,indent=2)+'\n')
print('AUDIT_BLENDER_COMPLETE',len(references),'nominal checks',len(extra),'connector scenarios',len(routes),'wire routes')
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    args.report.mkdir(parents=True, exist_ok=True)
    files = [MODEL / ('hardware_chassis_v1' + ext) for ext in ('.stl', '.3mf', '.blend')]
    hashes = {p.name: sha(p) for p in files}
    params = json.loads((MODEL / 'parameters.json').read_text())
    mesh = trimesh.load_mesh(files[0], process=True)
    assembly = mesh.copy()
    assembly.apply_transform(np.array([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 50], [0, 0, 0, 1]]))
    parts = params['component_layout']
    pairs = [{'a': a['name'], 'b': b['name'], 'intersection_mm3': box_overlap(a, b)}
             for i, a in enumerate(parts) for b in parts[i + 1:] if box_overlap(a, b) > 0]
    routes, boxes = wiring_scenarios()
    with tempfile.TemporaryDirectory(prefix='maze-chassis-audit-') as directory:
        directory = Path(directory)
        inputs = directory / 'inputs.json'
        inputs.write_text(json.dumps({'routes': routes, 'boxes': boxes}))
        output = args.report.resolve() / 'blender_clearance.json'
        script = directory / 'audit_blender.py'
        script.write_text(f'INPUT={str(inputs)!r}\nOUTPUT={str(output)!r}\n' + BLENDER_CODE)
        command = [args.blender, '--background', str(files[2]), '--python-exit-code', '1', '--python', str(script)]
        completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
        (args.report / 'blender_audit.log').write_text(completed.stdout + completed.stderr)
        if completed.returncode:
            raise RuntimeError('Blender audit failed; see blender_audit.log')
        blender = json.loads(output.read_text())
    # Sample each straight trunk against nominal board/battery boxes. Sampling
    # is diagnostic only; the exact skeleton test above uses Boolean volumes.
    wire_component_checks = []
    for route in routes:
        radius = route['diameter_mm'] / 2
        for part in parts:
            c, size = np.array(part['center_mm']), np.array(part['size_mm'])
            distances = []
            for start, end in zip(route['points_mm'], route['points_mm'][1:]):
                points = np.linspace(start, end, max(3, int(np.linalg.norm(np.subtract(end, start)) * 4)))
                delta = np.maximum(np.abs(points - c) - size / 2, 0)
                distances.extend(np.linalg.norm(delta, axis=1))
            clearance = float(min(distances)) - radius
            wire_component_checks.append({'route': route['name'], 'component': part['name'],
                                          'sampled_surface_clearance_mm': round(clearance, 3)})
    firmware = (ROOT / 'src/meshmerize_firmware/include/hardware_config.hpp').read_text()
    controller = (ROOT / 'src/meshmerize_controller/include/meshmerize_controller/controller.hpp').read_text()
    firmware_track = float(re.search(r'WHEEL_SEPARATION\s*=\s*([0-9.]+)', firmware).group(1)) * 1000
    firmware_offset = float(re.search(r'sensor_offset\s*=\s*([0-9.]+)', controller).group(1)) * 1000
    spec = importlib.util.spec_from_file_location('hardware_balance', Path(__file__).with_name('audit_hardware_chassis.py'))
    balance_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(balance_module)
    balance_module.REPORT = args.report.resolve()
    with contextlib.redirect_stdout(io.StringIO()):
        balance_module.main()
    balance = json.loads((args.report / 'layout_and_balance_audit.json').read_text())
    assembly_bounds = [assembly.bounds] + [np.array(r['bounds_mm']) for r in blender['nominal_skeleton_checks']]
    nominal_bounds = np.array([np.min([b[0] for b in assembly_bounds], axis=0),
                               np.max([b[1] for b in assembly_bounds], axis=0)])
    draw_routing(assembly, params, routes, args.report)
    previous = json.loads((ROOT / 'reports/chassis/2026-10-09/hardware_chassis_v1/stl_and_slicer_validation.json').read_text())
    result = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'verdict': 'Printable nominal geometry; assembly, wiring and mission compatibility require corrections/measurements',
        'selected_wiring': 'Soldered wires / compact connectors (user confirmed 2026-10-10)',
        'source_hashes': hashes,
        'stl': {'watertight': bool(mesh.is_watertight), 'winding_consistent': bool(mesh.is_winding_consistent),
                'connected_bodies': len(mesh.split(only_watertight=False)),
                'volume_mm3': float(mesh.volume), 'dimensions_mm': mesh.extents.tolist(),
                'bounds_mm': mesh.bounds.tolist(), 'faces': len(mesh.faces),
                'matches_previous_sliced_sha256': hashes[files[0].name] == previous['sha256']},
        'p1s_geometric_fit': {'build_volume_mm': [256, 256, 256], 'assumed_brim_mm': 2,
                             'xy_size_with_brim_mm': (mesh.extents[:2] + 4).tolist(),
                             'fits_by_dimensions': bool(np.all(mesh.extents + np.array([4, 4, 0]) < 256)),
                             'source': 'https://bambulab.com/en-us/p1p', 'printer_specific_slice_verified': False},
        'project_3mf': project_audit(mesh),
        'nominal_component_aabb_clashes': pairs,
        'nominal_assembled_size_mm': (nominal_bounds[1] - nominal_bounds[0]).round(3).tolist(),
        'nominal_gaps_mm': {
            'AAA_clearance_each_side': [.5, .5], 'PP3_clearance_each_side': [.75, .75],
            'motor_to_roof': .1, 'motor_to_rear_stop': .8, 'wheel_inner_face_to_chassis': 1,
            'encoder_disc_to_AAA_wall': .75,
            'header_3mm_wide_to_window_side': .55, 'header_4mm_wide_to_window_side': .05,
            '11mm_deep_header_to_caster_pad': 2, '14mm_deep_header_overlap_with_caster_pad': 1,
        },
        'mission_geometry': {'cad_track_mm': params['wheel_reference_mm'][2], 'firmware_track_mm': firmware_track,
                             'difference_mm': firmware_track - params['wheel_reference_mm'][2],
                             'cad_optical_line_offset_mm': 60, 'default_mission_sensor_offset_mm': firmware_offset,
                             'offset_difference_mm': firmware_offset - 60},
        'wire_to_nominal_component_checks': wire_component_checks,
        'blender_summary': {'reference_checks': len(blender['nominal_skeleton_checks']),
                            'nominal_collisions': [r for r in blender['nominal_skeleton_checks'] if r['intersection_mm3'] > .05],
                            'connector_scenario_collisions': [r for r in blender['connector_sensitivity_checks'] if r['intersection_mm3'] > .05],
                            'route_results': [{'name': r['name'], 'clear': r['straight_segments_clear_of_printed_chassis']}
                                              for r in blender['wire_trunk_checks']]},
        'fresh_conditional_balance': {'cases': balance['static_cases'],
                                      'sensor_front_edge_pitch_contact_deg': balance['sensor_front_edge_pitch_contact_deg']},
        'files_unchanged': all(sha(p) == hashes[p.name] for p in files),
        'scope_limits': ['No measured board/connector/battery dimensions were supplied.',
                         'No physical fit, strength, vibration, heating or motor-current test was performed.',
                         'Static balance evidence is retained from the prior audit, not a dynamic acceptance test.',
                         'Cable bends, solder joints, heatshrink, service loops and retention need bench checking.'],
    }
    (args.report / 'preprint_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'stl': result['stl'], 'p1s_geometric_fit': result['p1s_geometric_fit'],
                      'project_3mf': result['project_3mf'], 'blender_summary': result['blender_summary'],
                      'mission_geometry': result['mission_geometry'], 'files_unchanged': result['files_unchanged']}, indent=2))


if __name__ == '__main__':
    main()
