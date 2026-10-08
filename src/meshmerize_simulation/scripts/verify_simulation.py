#!/usr/bin/env python3
"""Check package geometry, and optionally exercise Gazebo in isolation."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from PIL import Image

from asset_paths import package_root, report_directory

ROOT = package_root('meshmerize_simulation')
DESCRIPTION = package_root('meshmerize_description')
REPORTS = report_directory()
MODEL = ROOT / "models/meshmerize_arena"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def static_checks():
    cfg = json.loads((ROOT / "config/arena_layout.json").read_text())
    manifest = json.loads((MODEL / "geometry_manifest.json").read_text())
    require(cfg == manifest["layout"], "Stale manifest: rebuild arena")
    require(cfg["arena_size_mm"] == 2300 and cfg["line_width_mm"] == 30, "Rule dimensions")
    a, b, c, d = cfg["finish_rect_mm"]
    require(c-a == 400 and d-b == 400, "Finish must be 400 mm square")
    patches = manifest["white_rectangles_mm"] + manifest["black_rectangles_mm"]
    area = sum((c-a)*(d-b) for a, b, c, d in patches)
    require(abs(area-2300**2) < 1e-6, "Surface partition must cover the whole board")
    for i, (a, b, c, d) in enumerate(patches):
        require(0 <= a < c <= 2300 and 0 <= b < d <= 2300, "Patch bounds")
        for e, f, g, h in patches[i+1:]:
            require(min(c, g) <= max(a, e) or min(d, h) <= max(b, f), "Overlapping surface patches")

    obj = (MODEL / "meshes/arena.obj").read_text().splitlines()
    vertices = np.array([[float(x) for x in line.split()[1:]] for line in obj if line.startswith("v ")])
    require(np.allclose(vertices[:, 2], 0), "Visual floor must be in XY at Z=0")
    require(np.allclose(np.ptp(vertices, axis=0), [2.3, 2.3, 0]), "Visual floor dimensions")
    require(np.cross(vertices[1]-vertices[0], vertices[2]-vertices[0])[2] > 0, "Floor faces upward")

    mask = np.asarray(Image.open(MODEL / "materials/textures/arena_albedo_4k.png"))[:, :, 0] > 180
    n, labels = cv2.connectedComponents(mask.astype(np.uint8), connectivity=4)
    require(n == 2, "All tape and finish must form one connected component")
    res = mask.shape[0]
    require(mask.shape == (4096, 4096), "4K texture size")
    coords = (np.arange(res)+0.5)*2300/res
    # Away from junctions, all six vertical tracks at this row must be 30 mm.
    row = mask[int(400/2300*res)]
    edges = np.flatnonzero(np.diff(np.r_[False, row, False].astype(np.int8)))
    widths = (edges[1::2]-edges[::2])*2300/res
    require(len(widths) == 6 and np.all(np.abs(widths-30) <= 2300/res), "Texture line width")
    fa, fb, fc, fd = cfg["finish_rect_mm"]
    require(mask[np.ix_((coords >= fb) & (coords < fd), (coords >= fa) & (coords < fc))].all(), "Solid finish pad")
    expected = np.zeros_like(mask)
    for x0, y0, x1, y1 in manifest["white_rectangles_mm"]:
        expected[np.ix_((coords >= y0) & (coords < y1), (coords >= x0) & (coords < x1))] = True
    require(np.array_equal(mask, expected), "No checkpoint circles or other painted marks")

    arena = ET.parse(MODEL / "model.sdf").getroot()
    collisions = arena.findall(".//collision")
    require(len(collisions) == 1+len(patches)+(4 if cfg["borders_enabled"] else 0), "Collision coverage")
    for collision in collisions:
        name = collision.attrib["name"]
        if name.startswith(("floor_", "tape_")) and name != "floor_support":
            z = float(collision.findtext("pose").split()[2])
            height = float(collision.findtext("geometry/box/size").split()[2])
            top = cfg["tape_height_m"] if name.startswith("tape_") else 0
            require(abs(z+height/2-top) < 1e-8, "Contact height matches visible surface")
            friction = float(collision.findtext("surface/friction/ode/mu"))
            require(friction == cfg["tape_friction" if name.startswith("tape_") else "floor_friction"], "Contact material")

    bot = ET.parse(DESCRIPTION / "models/meshmerize_bot/model.sdf").getroot()
    require(bot.find(".//link[@name='base_footprint']") is None, "Footprint must not add default mass")
    for joint in bot.findall(".//joint[@type='revolute']"):
        axis = joint.find("axis/xyz")
        require(axis.attrib.get("expressed_in") == "base_link" and axis.text.strip() == "0 1 0", "Wheel-axis frame")
    radius = float(bot.findtext(".//plugin/wheel_radius"))
    vmax = float(bot.findtext(".//plugin/max_linear_velocity"))
    require(vmax <= 2*math.pi*radius+1e-8, "60 RPM velocity cap")
    world = ET.parse(ROOT / "worlds/meshmerize_world.sdf").getroot()
    include = next(node for node in world.findall(".//include") if node.findtext("uri") == "model://meshmerize_bot")
    pose = [float(x) for x in include.findtext("pose").split()]
    x, y = cfg["start_mm"]
    require(np.allclose(pose, [x/1000-1.15, 1.15-y/1000, cfg["tape_height_m"], 0, 0, cfg["start_heading_rad"]]), "Robot start pose")
    result = {"status": "pass", "floor_m": [2.3, 2.3], "line_width_mm": 30,
              "finish_mm": [400, 400], "texture_width_samples_mm": widths.tolist(),
              "tape_patches": len(manifest["white_rectangles_mm"]),
              "floor_patches": len(manifest["black_rectangles_mm"]), "white_components": n-1}
    print(json.dumps({"geometry": result}, indent=2))
    return result


def messages(path):
    value = path.read_text()
    decoder = json.JSONDecoder()
    while value.strip():
        value = value.lstrip()
        obj, end = decoder.raw_decode(value)
        yield obj
        value = value[end:]


def save_image(msg, path):
    raw = base64.b64decode(msg["data"])
    width, height, step = int(msg["width"]), int(msg["height"]), int(msg["step"])
    require(step == width*3, "Expected RGB camera output")
    im = Image.frombytes("RGB", (width, height), raw, "raw", "RGB", step)
    im.save(path)
    gray = np.asarray(im).mean(axis=2)
    require(np.std(gray) > 10 and gray.max()-gray.min() > 80, "Camera must see contrasting arena geometry")
    return {"width": width, "height": height, "contrast_std": float(np.std(gray))}


def gazebo_checks():
    # Get the same dependency environment as launch_sim.sh without touching the
    # user's running GUI, partition or Gazebo processes.
    setup = os.environ.get("MAZE_ROS_SETUP", "/opt/ros/jazzy/setup.bash")
    proc = subprocess.run(["bash", "-c", 'source "$1"; env -0', "bash", setup],
                          capture_output=True, check=True)
    env = dict(item.split("=", 1) for item in proc.stdout.decode().split("\0") if "=" in item)
    env["GZ_PARTITION"] = "maze-verification-"+uuid.uuid4().hex
    # Build/install the custom LED system before simulator verification.
    from ament_index_python.packages import get_package_prefix
    env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = str(Path(get_package_prefix("meshmerize_simulation")) / "lib")
    for name in ('GZ_SIM_RESOURCE_PATH', 'SDF_PATH'):
        env[name] = os.pathsep.join([str(ROOT / 'models'), str(DESCRIPTION / 'models')]
                                   + ([env[name]] if env.get(name) else []))
    for name in ('GTK_PATH', 'GTK_EXE_PREFIX', 'LOCPATH', 'GIO_MODULE_DIR',
                 'GSETTINGS_SCHEMA_DIR', 'GTK_IM_MODULE_FILE', 'GDK_BACKEND'):
        env.pop(name, None)
    inspection = REPORTS
    inspection.mkdir(parents=True, exist_ok=True)
    for file in (MODEL / "model.sdf", DESCRIPTION / "models/meshmerize_bot/model.sdf", ROOT / "worlds/meshmerize_world.sdf"):
        subprocess.run(["gz", "sdf", "-k", str(file)], env=env, check=True, capture_output=True)
    children, handles = [], []
    with tempfile.TemporaryDirectory(prefix="maze-verification-") as directory:
        directory = Path(directory)
        try:
            specs = [("overview", "/meshmerize/broadcast_view", 1),
                     ("downward", "/meshmerize_bot/downward_camera", 1),
                     ("odom", "/model/meshmerize_bot/odometry", 401)]
            for name, topic, count in specs:
                handle = (directory / f"{name}.json").open("w")
                handles.append(handle)
                children.append(subprocess.Popen(["gz", "topic", "-e", "-t", topic, "-n", str(count), "--json-output"],
                                                  env=env, stdout=handle, stderr=subprocess.DEVNULL))
            server = subprocess.Popen(["gz", "sim", "-r", "-s", "--headless-rendering", "--iterations", "5001", "-v", "1",
                                       str(ROOT / "worlds/meshmerize_world.sdf")],
                                      env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            children.append(server)
            deadline = time.monotonic()+15
            while (directory / "odom.json").stat().st_size == 0:
                require(server.poll() is None, "Gazebo stopped before publishing odometry")
                require(time.monotonic() < deadline, "No odometry received during startup")
                time.sleep(0.05)
            # This installed transport CLI publishes once; DiffDrive retains the
            # received target velocity. Waiting for odometry avoids startup loss.
            subprocess.run(["gz", "topic", "-t", "/cmd_vel", "-m", "gz.msgs.Twist",
                            "-p", "linear: {x: 0.08} angular: {z: 0}"],
                           env=env, capture_output=True, check=True, timeout=5)
            output, _ = server.communicate(timeout=55)
            (inspection / "gazebo_verification.log").write_text(output)
            require(server.returncode == 0, f"Gazebo exited {server.returncode}: see gazebo_verification.log")
            for child in children[:3]:
                child.wait(timeout=3)
            for handle in handles:
                handle.flush()
            overview = save_image(next(messages(directory / "overview.json")), inspection / "gazebo_fixed_world.png")
            downward = save_image(next(messages(directory / "downward.json")), inspection / "gazebo_downward_camera.png")
            odom = list(messages(directory / "odom.json"))
            require(len(odom) >= 300, "Insufficient ground-truth motion samples")
            start, end = odom[0]["pose"]["position"], odom[-1]["pose"]["position"]
            require("z" in start and "z" in end, "3D odometry is required to check ground contact")
            delta = {k: float(end.get(k, 0))-float(start.get(k, 0)) for k in ("x", "y", "z")}
            print(json.dumps({"motion_diagnostic": {"start": start, "end": end, "delta": delta}}), flush=True)
            require(-0.45 < delta["x"] < -0.05, "Forward command must move west along the start branch")
            require(abs(delta["y"]) < 0.025 and abs(delta["z"]) < 0.01, "Stable wheel contact during straight travel")
            heights = [float(msg["pose"]["position"]["z"]) for msg in odom]
            require(max(heights)-min(heights) < 0.01, "Robot must not jump or fall through the arena")
            warnings = [line for line in output.splitlines() if any(word in line.lower() for word in ("warning", "egl", "dri2"))]
            result = {"status": "pass", "iterations": 5001, "overview": overview,
                      "downward_camera": downward, "odom_samples": len(odom),
                      "displacement_m": delta, "height_range_m": [min(heights), max(heights)],
                      "render_warning_lines": warnings[:12]}
            print(json.dumps({"gazebo": result}, indent=2))
            return result
        finally:
            for child in children:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
            for handle in handles:
                handle.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gazebo", action="store_true", help="Run camera and robot motion checks")
    parser.add_argument("--output-dir", type=Path, default=REPORTS, help="Directory for verification evidence")
    args = parser.parse_args()
    REPORTS = args.output_dir.resolve()
    results = {"geometry": static_checks()}
    if args.gazebo:
        results["gazebo"] = gazebo_checks()
    path = REPORTS / "verification_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2)+"\n")
