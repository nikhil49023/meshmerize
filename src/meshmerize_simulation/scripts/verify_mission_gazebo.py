#!/usr/bin/env python3
"""Hardware-aware CAD simulation: dry START, handler replacement, actual START.

Runs the real ROS mission adapter with Gazebo contacts, limited wheel speeds,
rendered reflectance, wheel odometry and IMU. Simulator geometry is used only by
this external fixture/referee, never passed into navigation. Each invocation
owns an isolated DDS domain and Gazebo partition and preserves its logs.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import time
import traceback
import uuid
import xml.etree.ElementTree as ET

import cv2
from cv_bridge import CvBridge
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rclpy.signals import SignalHandlerOptions
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Image, Imu
from std_msgs.msg import Bool, Float32MultiArray, String
from std_srvs.srv import Trigger
import yaml

from arena_oracle import ArenaOracle
from match_recording import BagRecorder, MatchLogs, TopicStatistics, completion_checks


class Observer(Node):
    """Independent measurements and recording, with no navigation authority."""

    REQUIRED_TOPICS = (
        "/clock", "/odom", "/imu/data", "/meshmerize_bot/downward_camera",
        "/model/meshmerize_bot/odometry", "/meshmerize/status",
        "/meshmerize/reflectance", "/meshmerize/score", "/cmd_vel",
        "/meshmerize/finish_led",
    )

    def __init__(self, output, arena, parameters, record_bag=True, record_images=False):
        super().__init__("meshmerize_match_harness", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.output, self.arena = output, arena
        self.started = time.monotonic()
        self.logs = MatchLogs(output)
        self.bag = BagRecorder(output / "bag") if record_bag else None
        self.statistics = {}
        self.status, self.score = {}, {}
        self.events, self.trace = [], []
        self.pose = None
        self.command = (0.0, 0.0)
        self.reflectance = []
        self.images = 0
        self.led = self.led_observed_on = False
        self.last_identity = None
        self.previous_truth = None
        self.phase_distance = {"DRY_RUN": 0.0, "ACTUAL_RUN": 0.0}
        self.min_height, self.max_height = math.inf, -math.inf
        self.peak_wheel, self.peak_truth_speed = 0.0, 0.0
        self.peak_truth_speed_all_phases = 0.0
        self.wheel_separation = float(parameters["wheel_separation"])
        self.wheel_limit = float(parameters["wheel_maximum_speed"])
        self.first_phase_images = set()
        self.start_client = self.create_client(Trigger, "/meshmerize/start")
        self.stop_client = self.create_client(Trigger, "/meshmerize/stop")
        self._subscribe(Clock, "/clock", lambda _: None)
        self._subscribe(Odometry, "/odom", lambda _: None)
        self._subscribe(Imu, "/imu/data", lambda _: None)
        self._subscribe(Odometry, "/model/meshmerize_bot/odometry", self.position)
        self._subscribe(Image, "/meshmerize_bot/downward_camera", self.camera, bagged=record_images)
        self._subscribe(Twist, "/cmd_vel", self.receive_command)
        self._subscribe(Float32MultiArray, "/meshmerize/reflectance", self.receive_reflectance)
        self._subscribe(String, "/meshmerize/status", self.receive_status, latched=True)
        self._subscribe(String, "/meshmerize/score", self.receive_score, latched=True)
        self._subscribe(Bool, "/meshmerize/finish_led", self.receive_led, latched=True)

    def _subscribe(self, message_type, topic, callback, latched=False, bagged=True):
        statistics = self.statistics[topic] = TopicStatistics()
        qos = (QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL) if latched
               else QoSProfile(depth=1 if message_type is Image else 10,
                               reliability=ReliabilityPolicy.BEST_EFFORT))
        if self.bag and bagged:
            self.bag.add_topic(topic, message_type, latched)

        def receive(message):
            statistics.observe(self.now(), time.monotonic())
            if self.bag and bagged:
                self.bag.write(topic, message, self.get_clock().now().nanoseconds)
            callback(message)

        self.create_subscription(message_type, topic, receive, qos)

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def wall(self):
        return time.monotonic() - self.started

    def event(self, kind, **details):
        record = {"sim_s": self.now(), "wall_s": self.wall(), "event": kind, **details}
        self.logs.json_line(self.logs.event_file, record)
        print(json.dumps(record), flush=True)

    def missing_inputs(self):
        wall = time.monotonic()
        return [name for name in self.REQUIRED_TOPICS
                if self.statistics[name].count < 2
                or wall - (self.statistics[name].last_wall or 0) > 1.0]

    def sensors_fresh(self):
        wall = time.monotonic()
        return all(self.statistics[name].last_wall is not None
                   and wall - self.statistics[name].last_wall < .5 for name in (
                       "/odom", "/imu/data", "/meshmerize_bot/downward_camera",
                       "/model/meshmerize_bot/odometry"))

    def at_start(self):
        if self.pose is None or not self.sensors_fresh():
            return False
        yaw_error = math.atan2(math.sin(self.pose[3] - self.arena.heading),
                               math.cos(self.pose[3] - self.arena.heading))
        return math.dist(self.pose[:2], self.arena.start) < .025 and abs(yaw_error) < .08

    def receive_status(self, message):
        self.status = json.loads(message.data)
        state = {"time": self.now(), "truth": self.pose, **self.status}
        self.trace.append(state)
        self.logs.json_line(self.logs.status_file, state)
        identity = (self.status["phase"], self.status["motion"], self.status["current_node"])
        if identity != self.last_identity:
            self.last_identity = identity
            self.events.append(state)
            self.event("controller_transition", phase=identity[0], motion=identity[1],
                       node=identity[2], fault=self.status["fault"])
        row = {key: self.status.get(key) for key in MatchLogs.TELEMETRY_FIELDS if key in self.status}
        linear, angular = self.command
        row.update(sim_s=self.now(), wall_s=self.wall(), command_linear_m_s=linear,
                   command_angular_rad_s=angular,
                   left_target_m_s=linear - angular * self.wheel_separation / 2,
                   right_target_m_s=linear + angular * self.wheel_separation / 2)
        for prefix, values, fields in (("truth", self.pose, ("x_m", "y_m", "z_m", "yaw_rad")),
                                       ("local", self.status.get("pose"), ("x_m", "y_m", "yaw_rad"))):
            if values:
                row.update({f"{prefix}_{field}": value for field, value in zip(fields, values)})
        row.update({f"reflectance_{i}": value for i, value in enumerate(self.reflectance[:6])})
        self.logs.telemetry.writerow(row)

    def receive_score(self, message):
        self.score = json.loads(message.data)
        self.logs.json_line(self.logs.score_file, {"sim_s": self.now(), **self.score})

    def receive_led(self, message):
        self.led = message.data
        self.led_observed_on |= message.data

    def receive_reflectance(self, message):
        self.reflectance = list(message.data)

    def receive_command(self, message):
        linear, angular = message.linear.x, message.angular.z
        if not math.isfinite(linear) or not math.isfinite(angular):
            raise RuntimeError("Nonfinite wheel command")
        self.command = linear, angular
        self.peak_wheel = max(self.peak_wheel, abs(linear - angular * self.wheel_separation / 2),
                              abs(linear + angular * self.wheel_separation / 2))

    def position(self, message):
        p, q = message.pose.pose.position, message.pose.pose.orientation
        yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
        self.pose = (p.x, p.y, p.z, yaw)
        if not all(math.isfinite(value) for value in self.pose):
            raise RuntimeError("Nonfinite simulator ground truth")
        speed = math.hypot(message.twist.twist.linear.x, message.twist.twist.linear.y)
        self.peak_truth_speed_all_phases = max(self.peak_truth_speed_all_phases, speed)
        if self.status.get('phase') in ('DRY_RUN', 'ACTUAL_RUN'):
            self.peak_truth_speed = max(self.peak_truth_speed, speed)
        self.min_height, self.max_height = min(self.min_height, p.z), max(self.max_height, p.z)
        phase = self.status.get("phase", "STARTUP")
        if self.previous_truth is not None and phase in self.phase_distance:
            previous_phase, previous = self.previous_truth
            distance = math.dist(self.pose[:2], previous[:2])
            # The handler's teleport happens while waiting, never counts as drive.
            if previous_phase == phase and distance < .1:
                self.phase_distance[phase] += distance
        self.previous_truth = phase, self.pose
        self.logs.truth.writerow(dict(sim_s=self.now(), wall_s=self.wall(), phase=phase,
                                      x_m=p.x, y_m=p.y, z_m=p.z, yaw_rad=yaw, speed_m_s=speed))

    def camera(self, message):
        phase = self.status.get("phase", "STARTUP")
        if self.images == 0 or phase in ("DRY_RUN", "ACTUAL_RUN") and phase not in self.first_phase_images:
            frame = CvBridge().imgmsg_to_cv2(message, "bgr8")
            name = "first_sensor_frame.png" if self.images == 0 else f"{phase.lower()}_sensor_frame.png"
            if not cv2.imwrite(str(self.output / name), frame):
                raise RuntimeError("Cannot save sensor frame")
            self.first_phase_images.add(phase)
        self.images += 1

    def measurements(self):
        return {
            "topic_statistics": {name: statistics.result() for name, statistics in self.statistics.items()},
            "peak_commanded_wheel_speed_m_s": self.peak_wheel,
            "wheel_speed_limit_m_s": self.wheel_limit,
            "peak_measured_truth_speed_m_s": self.peak_truth_speed,
            "peak_truth_speed_all_phases_m_s": self.peak_truth_speed_all_phases,
            "truth_peak_scope": "peak_measured_truth_speed_m_s includes running phases only; all_phases includes spawn/replacement transients",
            "ground_height_range_m": [self.min_height, self.max_height] if self.pose else None,
            "driven_distance_by_phase_m": self.phase_distance,
            "bag_message_counts": self.bag.messages if self.bag else {},
        }

    def close_logs(self):
        try:
            if self.bag:
                self.bag.close()
        finally:
            self.logs.close()


def stop_process_group(process):
    """Bounded cleanup of this fixture's process group, including descendants."""
    result = {"launch_returncode": None, "signals": [], "remaining_pids": []}
    if process is None:
        return result
    for sent, timeout in ((signal.SIGINT, 8), (signal.SIGTERM, 3), (signal.SIGKILL, 3)):
        try:
            os.killpg(process.pid, sent)
            result["signals"].append(signal.Signals(sent).name)
        except ProcessLookupError:
            break
        try:
            process.wait(timeout=timeout)
            break
        except subprocess.TimeoutExpired:
            continue
    result["launch_returncode"] = process.poll()
    # Launch can finish while a descendant remains. Ignore zombies (no resources).
    def members():
        found = []
        for directory in Path("/proc").iterdir():
            if directory.name.isdigit():
                try:
                    if os.getpgid(int(directory.name)) == process.pid:
                        state = (directory / "stat").read_text().rsplit(")", 1)[1].split()[0]
                        if state != "Z":
                            found.append(int(directory.name))
                except (ProcessLookupError, FileNotFoundError, PermissionError):
                    pass
        return found
    if members():
        for sent in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(process.pid, sent)
                result["signals"].append(signal.Signals(sent).name)
            except ProcessLookupError:
                break
            end = time.monotonic() + 1
            while members() and time.monotonic() < end:
                time.sleep(.05)
            if not members():
                break
    result["remaining_pids"] = members()
    return result


def save_environment(output):
    """Give a second terminal exactly the same overlay and transport scope."""
    prefix = Path(get_package_prefix("meshmerize_core"))
    overlays = [prefix.parent / "local_setup.bash", prefix / "local_setup.bash"]
    lines = ["# Source this file in a second terminal to inspect this match.",
             "source /opt/ros/jazzy/setup.bash"]
    for overlay in overlays:
        if overlay.is_file():
            lines.append(f"source {shlex.quote(str(overlay))}")
            break
    for name in ("ROS_DOMAIN_ID", "GZ_PARTITION", "ROS_AUTOMATIC_DISCOVERY_RANGE", "RMW_IMPLEMENTATION"):
        if name in os.environ:
            lines.append(f"export {name}={shlex.quote(os.environ[name])}")
    (output / "run_environment.sh").write_text("\n".join(lines) + "\n")
    # Preserve a real directory if a user has named it 'latest'.
    if output.parent.name == "matches" and output.name != "latest":
        latest = output.parent / "latest"
        if not latest.exists() or latest.is_symlink():
            temporary = output.parent / (".latest-" + uuid.uuid4().hex)
            temporary.symlink_to(output, target_is_directory=True)
            temporary.replace(latest)


def preserve_inputs(args, output):
    directory = output / "inputs"
    directory.mkdir()
    simulation = Path(get_package_share_directory("meshmerize_description")) / "models/meshmerize_bot"
    sources = {"world.sdf": args.world, "layout.json": args.layout, "mission.yaml": args.params_file,
               "model.sdf": simulation / "model.sdf", "cad_manifest.json": simulation / "cad_manifest.json",
               "hardware_config.hpp": Path(get_package_share_directory("meshmerize_firmware")) / "include/hardware_config.hpp"}
    hashes = {}
    for name, source in sources.items():
        source = source.resolve()
        shutil.copyfile(source, directory / name)
        hashes[name] = {"source": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    library = Path(get_package_prefix("meshmerize_controller")) / "lib/libmeshmerize_control.so"
    hashes["libmeshmerize_control.so"] = {"source": str(library), "sha256": hashlib.sha256(library.read_bytes()).hexdigest()}
    return hashes


def arguments():
    share = Path(get_package_share_directory("meshmerize_simulation"))
    bringup = Path(get_package_share_directory("meshmerize_bringup"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui", action="store_true", help="Show Gazebo while running the same automated match")
    parser.add_argument("--smoke", action="store_true", help="Use the short straight fixture instead of the full maze")
    parser.add_argument("--no-bag", action="store_true", help="Keep CSV/JSON logs but disable MCAP recording")
    parser.add_argument("--record-images", action="store_true", help="Also record all raw camera images in the bag")
    parser.add_argument("--sim-seconds", type=float, default=335, help="Overall simulation deadline")
    parser.add_argument("--wall-seconds", type=float, default=600, help="Wall deadline, including startup")
    parser.add_argument("--startup-seconds", type=float, default=60, help="Bounded discovery and input readiness wait")
    parser.add_argument("--settle-seconds", type=float, default=1, help="Simulation time to settle after replacement")
    parser.add_argument("--output-dir", type=Path, default=Path("reports/matches") / datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    parser.add_argument("--world", type=Path)
    parser.add_argument("--layout", type=Path)
    parser.add_argument("--params-file", type=Path, default=bringup / "config/mission.yaml")
    args = parser.parse_args()
    if bool(args.world) != bool(args.layout):
        parser.error("Supply both --world and --layout for a custom fixture")
    name = "smoke" if args.smoke else "meshmerize"
    args.world = args.world or share / f"worlds/{name}_world.sdf"
    args.layout = args.layout or share / ("config/smoke_layout.json" if args.smoke else "config/arena_layout.json")
    for name in ("sim_seconds", "wall_seconds", "startup_seconds", "settle_seconds"):
        if not math.isfinite(getattr(args, name)) or getattr(args, name) <= 0:
            parser.error(f"--{name.replace('_', '-')} must be finite and positive")
    args.output_dir = args.output_dir.resolve()
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        parser.error(f"Output directory is not empty; choose a fresh path: {args.output_dir}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    return args


def run_match(args):
    output = args.output_dir
    started = time.monotonic()
    process = observer = launch_log = None
    report = {"status": "fail", "stop_reason": "startup failed", "output_dir": str(output)}
    lifecycle = {}
    interrupted = False

    def request_shutdown(*_):
        nonlocal interrupted
        interrupted = True

    old_handlers = {sig: signal.signal(sig, request_shutdown) for sig in (signal.SIGINT, signal.SIGTERM)}
    os.environ["GZ_PARTITION"] = "meshmerize-match-" + uuid.uuid4().hex
    os.environ["ROS_DOMAIN_ID"] = str(40 + int(uuid.uuid4().hex[:4], 16) % 60)
    os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"] = "LOCALHOST"
    try:
        save_environment(output)
        report["input_files"] = preserve_inputs(args, output)
        layout = json.loads(args.layout.read_text())
        arena = ArenaOracle(layout)
        if not math.isfinite(arena.shortest_distance):
            raise RuntimeError("Fixture has no connected START-to-finish path")
        world = ET.parse(args.world).getroot().find("world")
        if world is None:
            raise RuntimeError("Expected an SDF world")
        world_name = world.attrib["name"]
        parameters = yaml.safe_load(args.params_file.read_text())["meshmerize_mission_runner"]["ros__parameters"]
        command = ["ros2", "launch", "meshmerize_bringup", "meshmerize.launch.py",
                   "simulation_autostart:=false", "referee:=true", "use_sim_time:=true",
                   f"world:={args.world.resolve()}", f"referee_layout:={args.layout.resolve()}",
                   f"params_file:={args.params_file.resolve()}", f"session_directory:={output / 'session'}",
                   "gz_args:=" + ("-r -v 1" if args.gui else "-r -s --headless-rendering -v 1")]
        report["configuration"] = {
            "utc_start": datetime.now(timezone.utc).isoformat(), "launch_command": command,
            "ros_domain_id": os.environ["ROS_DOMAIN_ID"], "gz_partition": os.environ["GZ_PARTITION"],
            "gui": args.gui, "bag_enabled": not args.no_bag, "bag_images": args.record_images,
            "python": sys.version, "prototype_level": "software in loop with CAD/contact and sensor simulation; ESP32 electronics not emulated",
        }
        (output / "run_manifest.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"Output: {output}\nMonitor: source {output / 'run_environment.sh'}\n"
              f"DDS domain {os.environ['ROS_DOMAIN_ID']}; Gazebo partition {os.environ['GZ_PARTITION']}", flush=True)
        rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
        observer = Observer(output, arena, parameters, not args.no_bag, args.record_images)
        # Recorder and subscriptions are ready before the simulator can start.
        launch_log = (output / "launch.log").open("w", buffering=1)
        child_environment = dict(os.environ, ROS_LOG_DIR=str(output / "ros_logs"), RCUTILS_COLORIZED_OUTPUT="0")
        process = subprocess.Popen(command, stdout=launch_log, stderr=subprocess.STDOUT,
                                   env=child_environment, start_new_session=True)
        future = None
        request_phase, request_wall = None, None
        replacement_sim = replacement_wall = None
        completion_wall = None
        reason = "wall deadline"
        next_progress = time.monotonic() + 15
        while time.monotonic() - started < args.wall_seconds:
            rclpy.spin_once(observer, timeout_sec=.02)
            phase = observer.status.get("phase")
            if interrupted:
                reason = "interrupted"
                break
            if process.poll() is not None:
                reason = "launch exited unexpectedly"
                break
            if observer.pose is not None and abs(observer.pose[2]) > .015:
                reason = "unstable ground contact"
                break
            if observer.peak_wheel > observer.wheel_limit + 1e-6:
                reason = "wheel speed command exceeded hardware limit"
                break
            if phase in ("FAULT", "TIMEOUT"):
                reason = phase
                break
            if phase == "COMPLETED":
                completion_wall = completion_wall or time.monotonic()
                # Wait for the referee's next update and a stopped physical bot.
                if time.monotonic() - completion_wall >= 1:
                    reason = "COMPLETED"
                    break
            if observer.now() >= args.sim_seconds:
                reason = "simulation deadline"
                break
            if not lifecycle.get("dry_start_accepted") and time.monotonic() - started > args.startup_seconds:
                reason = "startup readiness deadline; missing=" + str(observer.missing_inputs())
                break
            if future is not None:
                if future.done():
                    response = future.result()
                    if response is None or not response.success:
                        raise RuntimeError(f"{request_phase} START rejected: {response.message if response else 'no response'}")
                    lifecycle[f"{request_phase}_start_accepted"] = True
                    observer.event(f"{request_phase}_start_accepted", response=response.message)
                    future = None
                elif time.monotonic() - request_wall > 5:
                    raise RuntimeError(f"{request_phase} START response timed out")
            if (not lifecycle.get("dry_start_accepted") and future is None and phase == "READY_DRY"
                    and not observer.missing_inputs() and observer.at_start() and observer.start_client.service_is_ready()):
                lifecycle["ready_sim_s"] = observer.now()
                observer.event("inputs_ready", topics=list(observer.statistics))
                future = observer.start_client.call_async(Trigger.Request())
                request_phase, request_wall = "dry", time.monotonic()
            if phase == "WAIT_ACTUAL" and not lifecycle.get("replaced"):
                if observer.pose is None or not arena.inside_finish(observer.pose[:2]) or not observer.led:
                    # Topic callbacks may observe the transition in a different
                    # order. Allow a bounded wait before rejecting the finish.
                    replacement_wall = replacement_wall or time.monotonic()
                    if time.monotonic() - replacement_wall > 3:
                        raise RuntimeError("Dry finish lacks ground-truth position or LED confirmation")
                    continue
                lifecycle["dry_finish_observed"] = True
                observer.event("dry_finish_confirmed", truth=observer.pose, dry_elapsed=observer.status["dry_elapsed"])
                x, y = arena.start
                yaw = arena.heading
                request = (f'name: "meshmerize_bot" position: {{x: {x} y: {y} z: {layout["tape_height_m"]}}} '
                           f'orientation: {{w: {math.cos(yaw / 2)} z: {math.sin(yaw / 2)}}}')
                result = subprocess.run(
                    ["gz", "service", "-s", f"/world/{world_name}/set_pose", "--reqtype", "gz.msgs.Pose",
                     "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req", request],
                    capture_output=True, text=True, timeout=5)
                if result.returncode != 0 or "data: true" not in result.stdout:
                    raise RuntimeError("Handler replacement failed: " + result.stdout + result.stderr)
                lifecycle["replaced"] = True
                replacement_sim, replacement_wall = observer.now(), time.monotonic()
                observer.event("handler_replacement", start=[x, y, yaw])
            if (lifecycle.get("replaced") and not lifecycle.get("actual_start_accepted") and future is None
                    and observer.now() - replacement_sim >= args.settle_seconds and observer.at_start()
                    and observer.start_client.service_is_ready()):
                future = observer.start_client.call_async(Trigger.Request())
                request_phase, request_wall = "actual", time.monotonic()
            if (replacement_wall is not None and lifecycle.get("replaced")
                    and not lifecycle.get("actual_start_accepted") and time.monotonic() - replacement_wall > 15):
                raise RuntimeError("Replacement did not produce settled fresh inputs at START")
            if time.monotonic() >= next_progress:
                observer.event("progress", phase=phase, match_elapsed=observer.status.get("match_elapsed"),
                               missing_inputs=observer.missing_inputs())
                next_progress = time.monotonic() + 15
        report["stop_reason"] = reason
        checks = completion_checks(observer.status, observer.pose, observer.led, observer.score,
                                   arena, lifecycle, observer.peak_wheel, observer.wheel_limit)
        checks["saved_route_exists"] = (output / "session/route.bin").is_file()
        report.update(status="pass" if reason == "COMPLETED" and all(checks.values()) else "fail",
                      checks=checks, final=observer.status, score=observer.score,
                      truth=observer.pose, events=observer.events, camera_frames=observer.images,
                      truth_inside_finish=checks["ground_truth_inside_finish"],
                      led_topic_observed_on=observer.led_observed_on,
                      replacement_by_external_fixture=lifecycle.get("replaced", False),
                      lifecycle=lifecycle, measurements=observer.measurements())
        (output / "mission_trace.json").write_text(json.dumps(observer.trace) + "\n")
    except Exception as error:
        report.update(status="fail", stop_reason=str(error))
        (output / "failure.txt").write_text(traceback.format_exc())
        if observer is not None:
            report.update(final=observer.status, score=observer.score, truth=observer.pose,
                          events=observer.events, lifecycle=lifecycle, measurements=observer.measurements())
    finally:
        final_simulated = observer.now() if observer is not None else None
        # Ask for zero before terminating on a failure, while ROS is still alive.
        if observer is not None and report["status"] != "pass" and observer.stop_client.service_is_ready():
            try:
                stopped = observer.stop_client.call_async(Trigger.Request())
                end = time.monotonic() + .5
                while not stopped.done() and time.monotonic() < end:
                    rclpy.spin_once(observer, timeout_sec=.02)
            except Exception:
                pass
        try:
            report["shutdown"] = stop_process_group(process)
            clean_shutdown = (report["shutdown"]["launch_returncode"] in (None, 0)
                              and not report["shutdown"]["remaining_pids"]
                              and "SIGKILL" not in report["shutdown"]["signals"])
            report.setdefault("checks", {})["clean_shutdown"] = clean_shutdown
            if not clean_shutdown:
                report["status"] = "fail"
        except Exception as error:
            report.update(status="fail", shutdown_error=str(error))
        if launch_log:
            launch_log.close()
        if observer is not None:
            try:
                observer.close_logs()
                observer.destroy_node()
            except Exception as error:
                report.update(status="fail", recording_error=str(error))
        if rclpy.ok():
            rclpy.shutdown()
        for sig, handler in old_handlers.items():
            signal.signal(sig, handler)
        report["wall_seconds"] = time.monotonic() - started
        report["simulated_seconds"] = final_simulated
        report["real_time_factor"] = final_simulated / report["wall_seconds"] if final_simulated is not None else None
        (output / "mission_results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        if report["status"] == "pass":
            # Export a standalone measured-path figure; rendering is not part
            # of the pass criterion and cannot leave a simulator running.
            try:
                with (output / "plot.log").open("w") as plot_log:
                    subprocess.run([sys.executable, str(Path(__file__).with_name("render_validation.py")),
                                    "--report", str(output / "mission_results.json"),
                                    "--layout", str(output / "inputs/layout.json"),
                                    "--truth-csv", str(output / "ground_truth.csv"),
                                    "--output", str(output / "match.png")],
                                   stdout=plot_log, stderr=subprocess.STDOUT, timeout=20, check=True)
            except (subprocess.SubprocessError, OSError) as error:
                print(f"Plot export unavailable: {error}; see plot.log", flush=True)
        write_summary(output, report)
        print(json.dumps({key: report[key] for key in ("status", "stop_reason", "output_dir", "wall_seconds", "shutdown") if key in report}, indent=2), flush=True)
    return 130 if interrupted else (0 if report["status"] == "pass" else 1)


def write_summary(output, report):
    state = report.get("final", {})
    score = report.get("score", {})
    lines = ["# Gazebo match measurements", "", f"Result: **{report['status']}** — {report['stop_reason']}", "",
             "| Measurement | Value |", "|---|---|",
             f"| Dry time | {state.get('dry_elapsed')} s |",
             f"| Actual time | {state.get('actual_elapsed')} s |",
             f"| Match time | {state.get('match_elapsed')} / 330 s |",
             f"| Learned route | {state.get('route_distance')} m |",
             f"| Learned nodes | {state.get('nodes')} |",
             f"| Restarts | {state.get('restarts')} |",
             f"| Independent score estimate | {score.get('total')} |",
             f"| Independent shortest-path estimate | {score.get('shortest_verified_from_ground_truth')} |",
             f"| Wall time including startup/shutdown | {report['wall_seconds']:.3f} s |", "",
             "## Delivered topic measurements", "", "| Topic | Messages | Observed Hz | Maximum sim gap (s) |", "|---|---:|---:|---:|"]
    for topic, data in report.get("measurements", {}).get("topic_statistics", {}).items():
        lines.append(f"| `{topic}` | {data['messages']} | {data['observed_hz']:.2f} | {data['maximum_gap_sim_s']:.3f} |")
    lines += ["", "Rates describe this observer's delivered samples, not every publisher sample.", "",
              "## Evidence checks", ""]
    lines += [f"- {'PASS' if value else 'FAIL'}: `{name}`" for name, value in report.get("checks", {}).items()]
    lines += ["", "CAD/contact and sensor simulation uses provisional motor, support, mass and traction values.",
              "ESP32 electronics, ADC quantization, battery sag and a physical motor-driver circuit are not emulated.",
              "The independent score is a simulator estimate. Physical/event validation remains necessary.", "",
              "See `mission_results.json`, `telemetry.csv`, `ground_truth.csv`, `status.jsonl`, `score.jsonl`,",
              "`events.jsonl`, `launch.log`, `ros_logs/`, `session/`, `inputs/` and `bag/`."]
    if (output / "match.png").is_file():
        lines += ["", "![Measured trajectory and match timing](match.png)"]
    (output / "SUMMARY.md").write_text("\n".join(lines) + "\n")


def main():
    args = arguments()
    # Duplicate the human-readable progress to a file without a shell pipeline
    # obscuring the harness's failure exit code.
    class Tee:
        def __init__(self, stream, file):
            self.stream, self.file = stream, file
        def write(self, text):
            self.stream.write(text)
            self.file.write(text)
        def flush(self):
            self.stream.flush()
            self.file.flush()
    with (args.output_dir / "harness.log").open("w", buffering=1) as progress:
        stdout = sys.stdout
        sys.stdout = Tee(stdout, progress)
        try:
            return run_match(args)
        finally:
            sys.stdout = stdout


if __name__ == "__main__":
    raise SystemExit(main())
