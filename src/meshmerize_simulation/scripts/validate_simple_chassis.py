#!/usr/bin/env python3
"""Inspect the exported STL and create a dimensioned mounting drawing and 3MF."""
import json
from pathlib import Path
import zipfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import trimesh


def main():
    root = Path(__file__).resolve().parents[3]
    model = root / 'src/meshmerize_description/models/simple_chassis_v1'
    report = root / 'reports/chassis/2026-10-09/simple_v1'
    params = json.loads((model / 'parameters.json').read_text())
    mesh = trimesh.load_mesh(model / 'simple_chassis_v1.stl', process=True)
    checks = {'stl_watertight': bool(mesh.is_watertight), 'stl_winding_consistent': bool(mesh.is_winding_consistent),
              'connected_bodies': len(mesh.split(only_watertight=False)), 'size_mm': mesh.extents.tolist(),
              'triangle_count': len(mesh.faces), 'volume_mm3': float(mesh.volume),
              'positive_volume': bool(mesh.volume > 0), 'units': 'millimetres',
              'physical_fit_or_load_test': False}
    assert checks['stl_watertight'] and checks['stl_winding_consistent'] and checks['connected_bodies'] == 1
    assert checks['positive_volume'] and all(abs(a-b) < .001 for a, b in zip(mesh.extents, [180, 112, 3.2]))
    (report / 'stl_validation.json').write_text(json.dumps(checks, indent=2)+'\n')
    vertices = ''.join(f'<vertex x="{v[0]:.7g}" y="{v[1]:.7g}" z="{v[2]:.7g}"/>' for v in mesh.vertices)
    triangles = ''.join(f'<triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in mesh.faces)
    content = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
               '<metadata name="Title">MAZE simple one-piece chassis V1</metadata>'
               '<resources><object id="1" type="model"><mesh><vertices>'+vertices+'</vertices><triangles>'+triangles+
               '</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
    with zipfile.ZipFile(model / 'simple_chassis_v1.3mf', 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        archive.writestr('_rels/.rels', '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        archive.writestr('3D/3dmodel.model', content)
    fig, ax = plt.subplots(figsize=(10.8, 7.4), facecolor='#f4f5f7')
    ax.set_facecolor('#f4f5f7')
    def rounded(cx, cy, length, width, radius, face, edge, alpha=1, linewidth=1.2):
        patch = FancyBboxPatch((cx-length/2, cy-width/2), length, width,
                               boxstyle=f'round,pad=0,rounding_size={radius}',
                               facecolor=face, edgecolor=edge, linewidth=linewidth, alpha=alpha)
        ax.add_patch(patch)
    rounded(-20, 0, 180, 112, 6, '#c3dcdd', '#204b52')
    for item in params['windows']:
        rounded(*item['center_mm'], *item['size_mm'], item['radius_mm'], '#f4f5f7', '#204b52')
    for item in params['slots']:
        rounded(*item['center_mm'], *item['size_mm'], 1.8, '#f4f5f7', '#204b52')
    # Dashed envelopes are illustrative purchased parts, excluded from the print.
    for sign in (-1, 1):
        for center, size, color in [((-15.5, sign*45), (53, 22), '#ae770d'),
                                    ((0, sign*71), (67, 20), '#303744')]:
            cx, cy = center; length, width = size
            ax.add_patch(Rectangle((cx-length/2, cy-width/2), length, width,
                                   fill=False, edgecolor=color, linestyle='--', linewidth=1.6))
        ax.text(-16, sign*45, 'MOTOR BELOW', ha='center', va='center', fontsize=8, color='#835b0a')
    rounded(-28, 0, 53, 50, 2, '#f5b76b', '#875315', .55)
    ax.text(-28, 0, 'BATTERY\nnear axle', ha='center', va='center', fontsize=10, color='#503710')
    ax.add_patch(Rectangle((-104, -16), 32, 32, fill=False, edgecolor='#303744', linestyle='--'))
    ax.text(-88, 0, 'CASTER\nBELOW', ha='center', va='center', fontsize=8)
    for y, text in [(-29, 'DRIVER ABOVE'), (29, 'ESP32 ABOVE')]:
        ax.text(32, y, text, ha='center', va='center', fontsize=8, color='#163e45',
                bbox={'facecolor': '#f4f5f7', 'edgecolor': 'none', 'alpha': .9, 'pad': 2})
    ax.plot([0, 0], [-85, 85], linestyle=':', color='#bb3c39', linewidth=1.3)
    ax.text(1.5, 86, 'DRIVE AXLE', color='#bb3c39', fontsize=8)
    ax.plot([60, 60], [-35, 35], color='#426c9b', linestyle='--', linewidth=1.6)
    ax.annotate('LOW SENSOR\nattach at front slots\noptics ~3 mm above floor', xy=(49, 30), xytext=(83, 48),
                fontsize=8, ha='left', va='center', arrowprops={'arrowstyle': '->', 'color': '#426c9b'})
    ax.annotate('FRONT', xy=(105, -25), xytext=(79, -25), fontsize=10, va='center',
                arrowprops={'arrowstyle': '->', 'color': '#204b52'}, color='#204b52')
    ax.annotate('', xy=(-110, -95), xytext=(70, -95), arrowprops={'arrowstyle': '<->', 'color': '#303744'})
    ax.text(-20, -94, '180 mm', ha='center', va='bottom', fontsize=10)
    ax.annotate('', xy=(-121, -56), xytext=(-121, 56), arrowprops={'arrowstyle': '<->', 'color': '#303744'})
    ax.text(-123, 0, '112 mm', ha='right', va='center', rotation=90, fontsize=10)
    ax.set(xlim=(-138, 132), ylim=(-108, 99), aspect='equal')
    ax.axis('off')
    fig.suptitle('MAZE — SIMPLE ONE-PIECE CHASSIS', x=.07, ha='left', fontsize=17, fontweight='bold', color='#173b42')
    fig.text(.07, .9, '180 × 112 × 3.2 mm • flat underside on bed • no supports', fontsize=11, color='#3d555a')
    fig.text(.07, .045, 'Dashed parts are mounting references, not printed parts. Drill the solid areas after trying the actual components.',
             fontsize=9, color='#3d555a')
    fig.savefig(report / 'mounting_layout.png', dpi=170, facecolor=fig.get_facecolor())
    fig.savefig(model / 'mounting_layout.pdf', facecolor=fig.get_facecolor())
    plt.close(fig)
    print(json.dumps(checks))


if __name__ == '__main__':
    main()
