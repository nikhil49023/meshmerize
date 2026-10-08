#!/usr/bin/env python3
"""Build Gazebo assets from a metric layout, independently of Blender or cwd."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from asset_paths import package_root

ROOT = package_root('meshmerize_simulation')
MODEL = ROOT / "models/meshmerize_arena"
LAYOUT = ROOT / "config/arena_layout.json"


def source_rectangles(cfg):
    half = cfg["line_width_mm"] / 2
    rects = []
    for x0, y0, x1, y1 in cfg["segments_mm"]:
        if x0 != x1 and y0 != y1:
            raise ValueError("Only orthogonal segments are supported")
        rects.append((min(x0, x1)-half, min(y0, y1)-half,
                      max(x0, x1)+half, max(y0, y1)+half))
    rects.append(tuple(cfg["finish_rect_mm"]))
    return rects


def partition(cfg):
    """Tile white union and black complement into disjoint rectangles.

    Cuts at every metric edge avoid stacked collisions at junctions and prevent
    the underlying floor from masking the tape's separate contact material.
    """
    rects = source_rectangles(cfg)
    size = cfg["arena_size_mm"]
    if any(min(r) < 0 or max(r) > size for r in rects):
        raise ValueError("Track extends outside the arena")
    xs = sorted({0, size, *(x for r in rects for x in (r[0], r[2]))})
    ys = sorted({0, size, *(y for r in rects for y in (r[1], r[3]))})
    result = {True: [], False: []}
    active = {}
    for ya, yb in zip(ys, ys[1:]):
        row = []
        for xa, xb in zip(xs, xs[1:]):
            cx, cy = (xa+xb)/2, (ya+yb)/2
            white = any(a <= cx < c and b <= cy < d for a, b, c, d in rects)
            if row and row[-1][2] == white:
                row[-1] = (row[-1][0], xb, white)
            else:
                row.append((xa, xb, white))
        next_active = {}
        for xa, xb, white in row:
            key = (xa, xb, white)
            if key in active:
                rect = active.pop(key)
                rect[3] = yb
            else:
                rect = [xa, ya, xb, yb]
            next_active[key] = rect
        for (_, _, white), rect in active.items():
            result[white].append(rect)
        active = next_active
    for (_, _, white), rect in active.items():
        result[white].append(rect)
    return result[True], result[False]


def world_box(rect, size):
    a, b, c, d = rect
    return ((a+c)/2000-size/2000, size/2000-(b+d)/2000,
            (c-a)/1000, (d-b)/1000)


def add(parent, tag, value=None, **attrs):
    node = ET.SubElement(parent, tag, attrs)
    if value is not None:
        node.text = str(value)
    return node


def box(parent, name, x, y, z, sx, sy, sz, friction=None, color=None, roughness=None):
    node = add(parent, "collision" if friction is not None else "visual", name=name)
    add(node, "pose", f"{x:.9f} {y:.9f} {z:.9f} 0 0 0")
    geom = add(node, "geometry")
    add(add(geom, "box"), "size", f"{sx:.9f} {sy:.9f} {sz:.9f}")
    if friction is not None:
        surface = add(node, "surface")
        ode = add(add(surface, "friction"), "ode")
        add(ode, "mu", friction)
        add(ode, "mu2", friction)
    else:
        mat = add(node, "material")
        add(mat, "ambient", color)
        add(mat, "diffuse", color)
        metal = add(add(mat, "pbr"), "metal")
        add(metal, "metalness", 0)
        add(metal, "roughness", roughness)
    return node


def borders(cfg):
    if not cfg["borders_enabled"]:
        return []
    size = cfg["arena_size_mm"]/1000
    width, height = cfg["border_width_m"], cfg["border_height_m"]
    return [("north", 0, (size+width)/2, size+2*width, width, height),
            ("south", 0, -(size+width)/2, size+2*width, width, height),
            ("east", (size+width)/2, 0, width, size, height),
            ("west", -(size+width)/2, 0, width, size, height)]


def build():
    cfg = json.loads(LAYOUT.read_text())
    white, black = partition(cfg)
    size = cfg["arena_size_mm"]
    res = cfg["texture_resolution"]
    pixels = (np.arange(res)+0.5)*size/res
    mask = np.zeros((res, res), dtype=bool)
    for a, b, c, d in white:
        columns = np.flatnonzero((pixels >= a) & (pixels < c))
        rows = np.flatnonzero((pixels >= b) & (pixels < d))
        if rows.size and columns.size:
            mask[rows[0]:rows[-1]+1, columns[0]:columns[-1]+1] = True
    tex = MODEL / "materials/textures"
    tex.mkdir(parents=True, exist_ok=True)
    rgb = np.repeat(np.where(mask, 245, 18).astype(np.uint8)[..., None], 3, axis=2)
    Image.fromarray(rgb).save(tex / "arena_albedo_4k.png")
    rough = np.where(mask, round(cfg["tape_roughness"]*255),
                     round(cfg["floor_roughness"]*255)).astype(np.uint8)
    Image.fromarray(rough).save(tex / "arena_roughness_4k.png")
    # Flat normals: actual geometry supplies the tape step, not invented bumps.
    Image.new("RGB", (res, res), (128, 128, 255)).save(tex / "arena_normal_4k.png")

    mesh = MODEL / "meshes"
    mesh.mkdir(exist_ok=True)
    # Z-up, CCW, +Z normal. UV v=1 maps to the top of the layout image.
    h = size/2000
    (mesh / "arena.obj").write_text(
        "# Generated Z-up floor; tape visuals are in model.sdf\nmtllib arena.mtl\n"
        f"v {-h} {-h} 0\nv {h} {-h} 0\nv {h} {h} 0\nv {-h} {h} 0\n"
        "vt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nvn 0 0 1\n"
        "usemtl ArenaFloor\nf 1/1/1 2/2/1 3/3/1 4/4/1\n")
    (mesh / "arena.mtl").write_text(
        "newmtl ArenaFloor\nKa 1 1 1\nKd 1 1 1\nKs 0.05 0.05 0.05\nNs 10\n"
        "map_Kd ../materials/textures/arena_albedo_4k.png\n")

    sdf = ET.Element("sdf", version="1.9")
    model = add(sdf, "model", name="meshmerize_arena")
    add(model, "static", "true")
    link = add(model, "link", name="arena_base_link")
    link.append(ET.Comment(" Generated by meshmerize_simulation/scripts/build_arena.py; parameters are provisional. "))
    visual = add(link, "visual", name="arena_floor_visual")
    add(add(add(visual, "geometry"), "mesh"), "uri", "model://meshmerize_arena/meshes/arena.obj")
    mat = add(visual, "material")
    add(mat, "diffuse", "1 1 1 1")
    metal = add(add(mat, "pbr"), "metal")
    for key, filename in (("albedo_map", "albedo"), ("roughness_map", "roughness"), ("normal_map", "normal")):
        add(metal, key, f"model://meshmerize_arena/materials/textures/arena_{filename}_4k.png")
    add(metal, "metalness", 0)
    depth = cfg["surface_layer_depth_m"]
    thick = cfg["floor_thickness_m"]
    box(link, "floor_support", 0, 0, -(depth+thick)/2,
        size/1000, size/1000, thick-depth, cfg["floor_friction"])
    for category, rects in (("floor", black), ("tape", white)):
        top = cfg["tape_height_m"] if category == "tape" else 0
        for i, rect in enumerate(rects):
            x, y, sx, sy = world_box(rect, size)
            box(link, f"{category}_{i:03d}_collision", x, y, (top-depth)/2,
                sx, sy, depth+top, cfg[f"{category}_friction"])
            if category == "tape":
                box(link, f"tape_{i:03d}_visual", x, y, top/2, sx, sy, top,
                    color="0.96 0.96 0.96 1", roughness=cfg["tape_roughness"])
    for name, x, y, sx, sy, height in borders(cfg):
        box(link, f"border_{name}_collision", x, y, height/2, sx, sy, height, 0.8)
        box(link, f"border_{name}_visual", x, y, height/2, sx, sy, height,
            color="0.05 0.05 0.06 1", roughness=0.4)
    ET.indent(sdf, space="  ")
    ET.ElementTree(sdf).write(MODEL / "model.sdf", encoding="utf-8", xml_declaration=True)
    manifest = {"layout": cfg, "white_rectangles_mm": white, "black_rectangles_mm": black}
    (MODEL / "geometry_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    # Keep robot spawn aligned when a different training layout is selected.
    world_path = ROOT / "worlds/meshmerize_world.sdf"
    if world_path.exists():
        world = ET.parse(world_path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
        for include in world.findall(".//include"):
            if include.findtext("uri") == "model://meshmerize_bot":
                x, y = cfg["start_mm"]
                include.find("pose").text = (f"{x/1000-size/2000:.9f} {size/2000-y/1000:.9f} "
                                             f"{cfg['tape_height_m']:.9f} 0 0 {cfg['start_heading_rad']:.15f}")
        ET.indent(world, space="  ")
        world.write(world_path, encoding="utf-8", xml_declaration=True)
    print(f"Built Z-up {size/1000:g} m arena: {len(white)} tape, {len(black)} floor patches; {res}px textures")


if __name__ == "__main__":
    build()
