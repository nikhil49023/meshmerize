"""Export matching GLB and preview from the metric manifest.

Run build_arena.py first, then Blender --background --python this script.
Append -- --no-render to export only. Gazebo assets are never overwritten here.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Blender does not reliably add --python's directory to its module search path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_paths import package_root, report_directory

ROOT = package_root('meshmerize_simulation')
MODEL = ROOT / "models/meshmerize_arena"


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = roughness
    return mat


def cube(name, position, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def create_photorealistic_arena():
    manifest = json.loads((MODEL / "geometry_manifest.json").read_text())
    cfg = manifest["layout"]
    size = cfg["arena_size_mm"]/1000
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    floor_mat = material("ArenaFloor", (1, 1, 1, 1), cfg["floor_roughness"])
    nodes, links = floor_mat.node_tree.nodes, floor_mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    for kind, target in (("albedo", "Base Color"), ("roughness", "Roughness")):
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(MODEL / f"materials/textures/arena_{kind}_4k.png"))
        if kind == "roughness":
            tex.image.colorspace_settings.name = "Non-Color"
        links.new(tex.outputs["Color"], shader.inputs[target])
    normal = nodes.new("ShaderNodeTexImage")
    normal.image = bpy.data.images.load(str(MODEL / "materials/textures/arena_normal_4k.png"))
    normal.image.colorspace_settings.name = "Non-Color"
    normal_node = nodes.new("ShaderNodeNormalMap")
    links.new(normal.outputs["Color"], normal_node.inputs["Color"])
    links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    bpy.ops.mesh.primitive_plane_add(size=size)
    floor = bpy.context.object
    floor.name = "Arena_Floor"
    floor.data.materials.append(floor_mat)
    meshes = [floor]
    tape_mat = material("VinylTape", (0.96, 0.96, 0.96, 1), cfg["tape_roughness"])
    height = cfg["tape_height_m"]
    for i, (a, b, c, d) in enumerate(manifest["white_rectangles_mm"]):
        meshes.append(cube(f"Tape_{i:03d}", ((a+c)/2000-size/2, size/2-(b+d)/2000, height/2),
                           ((c-a)/1000, (d-b)/1000, height), tape_mat))
    if cfg["borders_enabled"]:
        w, h = cfg["border_width_m"], cfg["border_height_m"]
        mat = material("OptionalBorders", (0.05, 0.05, 0.06, 1), 0.4)
        for sign in (-1, 1):
            meshes.append(cube("Border_NS", (0, sign*(size+w)/2, h/2), (size+2*w, w, h), mat))
            meshes.append(cube("Border_EW", (sign*(size+w)/2, 0, h/2), (w, size, h), mat))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(MODEL / "meshes/arena.glb"),
                             use_selection=True, export_format="GLB")
    if "--no-render" in sys.argv:
        return

    # CPU preview avoids a dependency on an OptiX-capable GPU.
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.world = bpy.data.worlds.new("ArenaWorld")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        data = bpy.data.lights.new("HallFill", "AREA")
        data.energy, data.size = 100, 1.5
        light = bpy.data.objects.new("HallFill", data)
        scene.collection.objects.link(light)
        light.location = (x, y, 2.5)
        light.rotation_euler = (Vector((0, 0, 0))-light.location).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Overview")
    data.type, data.ortho_scale = "ORTHO", 3.9
    camera = bpy.data.objects.new("Overview", data)
    scene.collection.objects.link(camera)
    camera.location = (2.4, -2.4, 3.2)
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    output = report_directory()
    output.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output / "arena_photorealistic_render.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    create_photorealistic_arena()
