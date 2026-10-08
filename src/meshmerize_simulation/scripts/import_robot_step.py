#!/usr/bin/env python3
"""Convert the supplied STEP assembly into articulated Gazebo mesh resources.

Development dependencies: cadquery-ocp, numpy. Runtime needs only the exported
STL/SDF files. STEP millimetres and the assembly's X/Y/Z axes are converted to
ROS metres with +X forward, +Y left, +Z up, at the drive axle midpoint.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import xml.etree.ElementTree as ET

import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool
try:
    from OCP.collections import Sequence_TDF_Label
except ImportError:  # OCP 7.x API name.
    from OCP.TDF import TDF_LabelSequence as Sequence_TDF_Label


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    lo, hi = box.CornerMin(), box.CornerMax()
    return np.array([lo.X(), lo.Y(), lo.Z()]), np.array([hi.X(), hi.Y(), hi.Z()])


def label_name(label):
    attribute = TDataStd_Name()
    return attribute.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), attribute) else "part"


def export_mesh(shape, path, origin, link_center):
    BRepMesh_IncrementalMesh(shape, 0.25, False, 0.30, True)
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    triangles = []
    while explorer.More():
        face = (TopoDS.Face if hasattr(TopoDS, "Face") else TopoDS.Face_s)(explorer.Current())
        location = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face, location)
        if mesh is not None:
            for index in range(1, mesh.NbTriangles() + 1):
                triangle = mesh.Triangle(index)
                ids = [triangle.Value(i) for i in (1, 2, 3)]
                if face.Orientation() == TopAbs_REVERSED:
                    ids[1], ids[2] = ids[2], ids[1]
                points = []
                for node in ids:
                    p = mesh.Node(node).Transformed(location.Transformation())
                    cad = np.array([p.X(), p.Y(), p.Z()]) - origin
                    points.append(cad[[2, 0, 1]] / 1000 - link_center)
                triangles.append(np.array(points))
        explorer.Next()
    with path.open("wb") as stream:
        stream.write(b"Meshmerize STEP import; metres; ROS axes".ljust(80, b"\0"))
        stream.write(struct.pack("<I", len(triangles)))
        for triangle in triangles:
            normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
            norm = np.linalg.norm(normal)
            if norm > 0:
                normal /= norm
            stream.write(struct.pack("<12fH", *normal, *triangle.flatten(), 0))
    return len(triangles)


def add(parent, tag, text=None, **attributes):
    element = ET.SubElement(parent, tag, attributes)
    if text is not None:
        element.text = str(text)
    return element


def primitive(link, kind, name, pose, geometry, value):
    item = add(link, kind, name=name)
    add(item, "pose", " ".join(map(str, pose)))
    add(add(add(item, "geometry"), geometry), "size" if geometry == "box" else "radius", value)
    return item


def main(source, target):
    source = source.resolve()
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if int(reader.ReadFile(str(source))) != 1:
        raise RuntimeError("STEP reader rejected the supplied file")
    document = TDocStd_Document(TCollection_ExtendedString("Meshmerize"))
    if not reader.Transfer(document):
        raise RuntimeError("STEP assembly transfer failed")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(document.Main())
    roots = Sequence_TDF_Label()
    tool.GetFreeShapes(roots)
    if roots.Length() != 1:
        raise ValueError("Expected one root robot assembly")
    components = Sequence_TDF_Label()
    tool.GetComponents_s(roots.Value(1), components, False)
    parts = []
    for index in range(1, components.Length() + 1):
        label = components.Value(index)
        reference = TDF_Label()
        tool.GetReferredShape_s(label, reference)
        shape = tool.GetShape_s(label)
        lo, hi = bounds(shape)
        parts.append({"name": label_name(reference), "shape": shape, "lo": lo, "hi": hi})
    tires = [p for p in parts if p["name"].lower() == "rubber"]
    if len(tires) != 2:
        raise ValueError("Expected two named rubber wheel instances")
    centers = [(p["lo"] + p["hi"]) / 2 for p in tires]
    origin = (centers[0] + centers[1]) / 2
    radius = float(np.mean([(p["hi"][1] - p["lo"][1]) / 2 for p in tires])) / 1000
    separation = abs(float(centers[0][0] - centers[1][0])) / 1000
    lo, hi = bounds(tool.GetShape_s(roots.Value(1)))
    envelope = (hi - lo)[[2, 0, 1]] / 1000
    if np.any(envelope > 0.220):
        raise ValueError(f"Original CAD exceeds event box: {envelope}; do not silently scale it")
    target.mkdir(parents=True, exist_ok=True)
    reference_dir = target / "reference"
    reference_dir.mkdir(exist_ok=True)
    shutil.copy2(source, reference_dir / source.name)
    meshes = target / "meshes"
    meshes.mkdir(exist_ok=True)
    sdf = ET.Element("sdf", version="1.9")
    model = add(sdf, "model", name="meshmerize_bot", canonical_link="base_link")
    frame = add(model, "frame", name="base_footprint", attached_to="base_link")
    add(frame, "pose", f"0 0 {-radius} 0 0 0")
    base = add(model, "link", name="base_link")
    add(base, "pose", f"0 0 {radius} 0 0 0")
    for link, mass in [(base, 0.38)]:
        inertial = add(link, "inertial")
        add(inertial, "pose", "0.010 0 0.012 0 0 0")
        add(inertial, "mass", mass)
        inertia = add(inertial, "inertia")
        for name, value in {"ixx": 0.0006, "iyy": 0.0010, "izz": 0.0013, "ixy": 0, "ixz": 0, "iyz": 0}.items():
            add(inertia, name, value)
    wheel_links = {}
    for side, sign in [("left", 1), ("right", -1)]:
        link = add(model, "link", name=side + "_wheel")
        add(link, "pose", f"0 {sign * separation / 2} 0 0 0 0", relative_to="base_link")
        inertia = add(add(link, "inertial"), "inertia")
        add(link.find("inertial"), "mass", 0.04)
        for name, value in {"ixx": 0.000007, "iyy": 0.000012, "izz": 0.000007, "ixy": 0, "ixz": 0, "iyz": 0}.items():
            add(inertia, name, value)
        collision = add(link, "collision", name=side + "_wheel_collision")
        add(collision, "pose", "0 0 0 -1.57079632679 0 0")
        cylinder = add(add(collision, "geometry"), "cylinder")
        add(cylinder, "radius", radius)
        add(cylinder, "length", 0.019)
        ode = add(add(add(collision, "surface"), "friction"), "ode")
        add(ode, "mu", 1.0); add(ode, "mu2", 1.0)
        joint = add(model, "joint", name=side + "_wheel_joint", type="revolute")
        add(joint, "parent", "base_link"); add(joint, "child", side + "_wheel")
        axis = add(joint, "axis"); add(axis, "xyz", "0 1 0", expressed_in="base_link")
        limit = add(axis, "limit")
        for name, value in {"lower": -1e16, "upper": 1e16, "velocity": 2 * math.pi}.items(): add(limit, name, value)
        wheel_links[side] = link
    manifest = []
    wheel_parts = {"velg", "velg c", "rubber", "gear 1", "as"}
    for index, part in enumerate(parts):
        center = (part["lo"] + part["hi"]) / 2
        side = "left" if center[0] > origin[0] else "right"
        is_wheel = part["name"].lower() in wheel_parts
        offset = np.array([0, (1 if side == "left" else -1) * separation / 2, 0]) if is_wheel else np.zeros(3)
        path = meshes / f"part_{index:02d}.stl"
        faces = export_mesh(part["shape"], path, origin, offset)
        visual = add(wheel_links[side] if is_wheel else base, "visual", name=f"cad_part_{index:02d}")
        mesh = add(add(visual, "geometry"), "mesh")
        add(mesh, "uri", f"model://meshmerize_bot/meshes/{path.name}")
        n = part["name"].lower()
        color = "0.03 0.03 0.03 1" if n in {"rubber", "lcd"} else (
            "0.10 0.75 0.05 1" if n in {"velg", "velg c", "ttp"} else (
            "0.90 0.55 0.08 1" if "mabuchi" in n or "gear" in n else "0.45 0.72 0.69 1"))
        material = add(visual, "material"); add(material, "ambient", color); add(material, "diffuse", color)
        manifest.append({"name": part["name"], "mesh": path.name, "triangles": faces,
                         "link": side + "_wheel" if is_wheel else "base_link"})
    primitive(base, "collision", "chassis_collision", [0.060, 0, -0.007, 0, 0, 0], "box", "0.140 0.125 0.018")
    # A provisional low-friction support keeps this two-wheel CAD stable.
    caster = add(model, "link", name="front_caster")
    add(caster, "pose", f"0.020 0 {0.006 - radius} 0 0 0", relative_to="base_link")
    inertial = add(caster, "inertial"); add(inertial, "mass", 0.01); inertia = add(inertial, "inertia")
    for name, value in {"ixx": 1.44e-7, "iyy": 1.44e-7, "izz": 1.44e-7, "ixy": 0, "ixz": 0, "iyz": 0}.items(): add(inertia, name, value)
    collision = primitive(caster, "collision", "caster_collision", [0, 0, 0, 0, 0, 0], "sphere", 0.006)
    ode = add(add(add(collision, "surface"), "friction"), "ode"); add(ode, "mu", 0.03); add(ode, "mu2", 0.03)
    joint = add(model, "joint", name="front_caster_joint", type="ball"); add(joint, "parent", "base_link"); add(joint, "child", "front_caster")
    led = primitive(base, "visual", "indicator_led_visual", [0, 0, 0.055, 0, 0, 0], "sphere", 0.003)
    material = add(led, "material"); add(material, "diffuse", "0.35 0 0 1"); add(material, "emissive", "0 0 0 1")
    add(model, "plugin", filename="libmeshmerize_finish_led.so", name="meshmerize::FinishLed")
    # Diagnostic reflectance proxy BELOW the CAD plate, avoiding self-occlusion.
    # Its wide FOV is a virtual sampling device, not a claimed physical RGB lens.
    sensor_offset = 0.110
    sensor = add(base, "sensor", name="downward_line_camera", type="camera")
    add(sensor, "pose", f"{sensor_offset} 0 {0.0045 - radius} 0 {math.pi / 2} 0")
    camera = add(sensor, "camera"); add(camera, "horizontal_fov", 2.90)
    image = add(camera, "image"); add(image, "width", 160); add(image, "height", 120); add(image, "format", "R8G8B8")
    clip = add(camera, "clip"); add(clip, "near", 0.0005); add(clip, "far", 0.10)
    add(sensor, "always_on", "true"); add(sensor, "update_rate", 50); add(sensor, "topic", "/meshmerize_bot/downward_camera")
    imu = add(base, "sensor", name="heading_imu", type="imu")
    add(imu, "always_on", "true"); add(imu, "update_rate", 100); add(imu, "topic", "/imu/data")
    add(imu, "imu")
    drive = add(model, "plugin", filename="gz-sim-diff-drive-system", name="gz::sim::systems::DiffDrive")
    for name, value in {"left_joint": "left_wheel_joint", "right_joint": "right_wheel_joint", "wheel_separation": separation,
                        "wheel_radius": radius, "max_linear_velocity": radius * 2 * math.pi, "min_linear_velocity": -radius * 2 * math.pi,
                        "max_angular_velocity": radius * 4 * math.pi / separation, "min_angular_velocity": -radius * 4 * math.pi / separation,
                        "max_linear_acceleration": 0.3, "min_linear_acceleration": -0.3, "max_angular_acceleration": 5,
                        "min_angular_acceleration": -5, "topic": "/cmd_vel", "odom_topic": "/odom", "frame_id": "odom",
                        "child_frame_id": "base_footprint", "odom_publish_frequency": 100}.items(): add(drive, name, value)
    odom = add(model, "plugin", filename="gz-sim-odometry-publisher-system", name="gz::sim::systems::OdometryPublisher")
    for name, value in {"dimensions": 3, "odom_frame": "odom", "robot_base_frame": "base_footprint",
                        "odom_topic": "/model/meshmerize_bot/odometry", "odom_publish_frequency": 100}.items(): add(odom, name, value)
    ET.indent(sdf, space="  ")
    ET.ElementTree(sdf).write(target / "model.sdf", encoding="utf-8", xml_declaration=True)
    metadata = {"source": str(source), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "source_units": "millimetres", "cad_origin_mm": origin.tolist(), "ros_axis_order": ["CAD_Z", "CAD_X", "CAD_Y"],
                "envelope_m": envelope.tolist(), "fits_220mm_box": True, "wheel_radius_m": radius,
                "wheel_separation_m": separation, "sensor_proxy_offset_m": sensor_offset,
                "nominal_rpm_assumption": 60, "wheel_max_m_s": radius * 2 * math.pi, "parts": manifest,
                "assumptions": ["Mass/inertia and traction are provisional, not derived from CAD materials.",
                                "60 RPM comes from the project's motor plan; the CAD Mabuchi motor/gear ratio is unknown.",
                                "A 6 mm ball support 20 mm ahead of the axle is added for stable simulation; actual support must be measured.",
                                "Camera is a diagnostic reflectance proxy; six physical sensor pitch/height require calibration."]}
    (target / "cad_manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({k: metadata[k] for k in ("envelope_m", "wheel_radius_m", "wheel_separation_m", "wheel_max_m_s")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--target", type=Path, default=Path(__file__).resolve().parents[2] / "meshmerize_description/models/meshmerize_bot")
    args = parser.parse_args()
    main(args.source, args.target)
