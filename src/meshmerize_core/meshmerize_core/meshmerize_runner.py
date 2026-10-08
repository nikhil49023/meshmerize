#!/usr/bin/env python3
"""ROS adapter for fresh sensors, shared control, START/restart and telemetry.

START begins dry. A confirmed finish waits for replacement at START and another
press. Referee geometry never enters this node. Stale inputs and shutdown stop.
"""
import json
import math
from pathlib import Path
import signal
import time
from cv_bridge import CvBridge, CvBridgeError
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from rclpy.signals import SignalHandlerOptions
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import Image, Imu
from std_msgs.msg import Bool, Float32MultiArray, String
from std_srvs.srv import Trigger
from meshmerize_core.native_controller import DEFAULTS, NativeController
from meshmerize_core.qtr_emulator import QTREmulator
from meshmerize_core.qtr_emulator import LINE, WIDE
from meshmerize_core.odometry import FusedOdometry


class MeshmerizeMissionRunner(Node):
    def __init__(self):
        super().__init__("meshmerize_mission_runner")
        parameters = {name: self.declare_parameter(name, value).value for name, value in DEFAULTS.items()}
        self.controller = NativeController(parameters)
        self.qtr = QTREmulator(num_sensors=self.declare_parameter("sensor_count", 6).value,
            span_px=self.declare_parameter("sensor_span_px", 132).value,
            black_level=self.declare_parameter("camera_black_level", 15.0).value,
            white_level=self.declare_parameter("camera_white_level", 190.0).value)
        self.bridge = CvBridge()
        self.use_imu = self.declare_parameter('use_imu', True).value
        self.fusion = FusedOdometry()
        self.imu_heading, self.imu_received = None, 0.0
        self.timeout = self.declare_parameter("sensor_timeout_s", 0.5).value
        rate = self.declare_parameter("control_rate_hz", 50.0).value
        self.autostart = self.declare_parameter("simulation_autostart", False).value
        self.record_dir = Path(self.declare_parameter("session_directory", str(Path.home() / ".local/state/meshmerize")).value).expanduser()
        if rate <= 0 or self.timeout <= 0:
            raise ValueError("Control rate and input timeout must be positive")
        sensor_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
        state_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 1)
        self.led_pub = self.create_publisher(Bool, "/meshmerize/finish_led", state_qos)
        self.status_pub = self.create_publisher(String, "/meshmerize/status", state_qos)
        self.sensor_pub = self.create_publisher(Float32MultiArray, "/meshmerize/reflectance", sensor_qos)
        self.create_subscription(Image, "/meshmerize_bot/downward_camera", self.image_callback, sensor_qos)
        self.create_subscription(Odometry, "/odom", self.odom_callback, sensor_qos)
        self.create_subscription(Imu, '/imu/data', self.imu_callback, sensor_qos)
        self.create_subscription(Bool, "/meshmerize/start_button", self.start_button, 10)
        self.create_service(Trigger, "/meshmerize/start", self.start_service)
        self.create_service(Trigger, "/meshmerize/restart", self.restart_service)
        self.create_service(Trigger, "/meshmerize/stop", self.stop_service)
        self.pose = self.sample = None
        self.image_received = self.odom_received = 0.0
        self.frame_sequence = self.processed_sequence = 0
        self.button_was_down = False
        self.last_phase, self.last_status_time = None, -1.0
        self.last_command = (0.0, 0.0)
        self.control_timer = self.create_timer(1.0 / rate, self.control_loop)
        self.watchdog_timer = self.create_timer(0.1, self.watchdog, clock=Clock(clock_type=ClockType.STEADY_TIME))
        self.get_logger().info("Ready; /meshmerize/start begins DRY. Optional simulation_autostart is disabled by default.")

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def odom_callback(self, msg):
        q, p = msg.pose.pose.orientation, msg.pose.pose.position
        pose = (p.x, p.y, math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))
        if all(math.isfinite(v) for v in pose):
            if self.use_imu:
                if self.imu_heading is None:
                    return
                pose = self.fusion.update(pose, self.imu_heading)
            self.pose, self.odom_received = pose, time.monotonic()

    def imu_callback(self, msg):
        q = msg.orientation
        norm = q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w
        if msg.orientation_covariance[0] < 0 or not math.isfinite(norm) or abs(norm-1) > 0.05:
            return
        heading = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        if math.isfinite(heading):
            self.imu_heading, self.imu_received = heading, time.monotonic()

    def image_callback(self, msg):
        try:
            self.sample = self.qtr.observe(self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8"))
            self.image_received = time.monotonic()
            self.frame_sequence += 1
            readings = Float32MultiArray()
            readings.data = list(self.sample.readings)
            self.sensor_pub.publish(readings)
        except (ValueError, TypeError, RuntimeError, CvBridgeError) as error:
            self.sample = None
            self.publish_stop()
            self.get_logger().error(f"Invalid camera frame: {error}")

    def inputs_fresh(self):
        now = time.monotonic()
        return (self.pose is not None and self.sample is not None and
                now - self.image_received <= self.timeout and now - self.odom_received <= self.timeout and
                (not self.use_imu or (self.imu_heading is not None and now-self.imu_received <= self.timeout)))

    def request_start(self):
        if not self.inputs_fresh():
            return False, "Fresh camera, wheel odometry and configured IMU are required"
        if self.controller.last.get("phase") == "RESTART_WAIT" and self.controller.relocalize(self.sample.flags, self.now(), self.pose):
            return True, "Dry restart localized from observed graph signature"
        if not self.sample.flags & LINE or self.sample.flags & WIDE:
            return False, 'Place the robot on the START line before START'
        accepted = self.controller.start(self.now(), self.pose)
        return accepted, "START accepted" if accepted else "START rejected by phase or ambiguous dry restart localization"

    def start_button(self, msg):
        if msg.data and not self.button_was_down:
            success, message = self.request_start()
            (self.get_logger().info if success else self.get_logger().warn)(message)
        self.button_was_down = msg.data

    def start_service(self, request, response):
        response.success, response.message = self.request_start()
        return response

    def restart_service(self, request, response):
        response.success = self.controller.restart(self.now())
        response.message = "Stopped for restart; press START after placement" if response.success else "Restart unavailable or three-restart limit reached"
        self.publish_stop()
        return response

    def stop_service(self, request, response):
        self.controller.stop()
        self.publish_stop()
        response.success, response.message = True, "Stopped"
        return response

    def watchdog(self):
        if not self.inputs_fresh():
            self.publish_stop()
            if self.controller.last.get("phase") in ("DRY_RUN", "ACTUAL_RUN"):
                self.controller.stale()

    def control_loop(self):
        now = self.now()
        status = self.controller.tick(now)
        fresh = self.inputs_fresh()
        if self.autostart and fresh and status['phase'] == 'READY_DRY':
            accepted, _ = self.request_start()
            if accepted:
                self.autostart = False
        # Process each received frame once; old frames cannot advance detections.
        if not fresh:
            self.controller.stale()
            status = self.controller.tick(now)
            self.publish_stop()
        elif self.frame_sequence != self.processed_sequence:
            self.processed_sequence = self.frame_sequence
            status = self.controller.update(now, self.pose, self.sample.error, self.sample.flags)
            self.last_command = (status['linear'], status['angular'])
            command = Twist()
            command.linear.x, command.angular.z = self.last_command
            self.cmd_pub.publish(command)
        if status['phase'] not in ('DRY_RUN', 'ACTUAL_RUN'):
            self.publish_stop()
        status['linear'], status['angular'] = self.last_command
        self.led_pub.publish(Bool(data=status["led"]))
        if status["phase"] != self.last_phase:
            self.get_logger().info(f"Phase {status['phase']}; fault={status['fault']}; nodes={status['nodes']}")
            self.last_phase = status["phase"]
            self.save_session(status)
        if now - self.last_status_time >= 0.20:
            status.update({"pose": self.pose, "pose_frame": "fused_sensor_odometry" if self.use_imu else "wheel_odometry",
                           "sensor_error": self.sample.error if self.sample else None,
                           "sensor_flags": self.sample.flags if self.sample else 0})
            self.status_pub.publish(String(data=json.dumps(status)))
            self.last_status_time = now

    def save_session(self, status):
        try:
            self.record_dir.mkdir(parents=True, exist_ok=True)
            record = {"status": status, "graph": self.controller.graph(), "clock_resume_supported": False}
            temporary = self.record_dir / "session.json.tmp"
            temporary.write_text(json.dumps(record, indent=2) + "\n")
            temporary.replace(self.record_dir / "session.json")
            if status["phase"] in ("WAIT_ACTUAL", "COMPLETED"):
                temporary = self.record_dir / "route.bin.tmp"
                temporary.write_bytes(self.controller.snapshot())
                temporary.replace(self.record_dir / "route.bin")
        except OSError as error:
            self.get_logger().error(f"Session persistence failed: {error}")

    def publish_stop(self):
        self.last_command = (0.0, 0.0)
        if self.context.ok():
            self.cmd_pub.publish(Twist())

    def destroy_node(self):
        self.publish_stop()
        self.controller.close()
        return super().destroy_node()


def main(args=None):
    # Retain a live ROS context long enough to publish zero on SIGINT/SIGTERM.
    # The default rclpy handler shuts the context before finally can publish.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    stop_requested = False
    def interrupted(*_):
        nonlocal stop_requested
        stop_requested = True # finish the current callback before destroying its handles
    old_handlers = {s: signal.signal(s, interrupted) for s in (signal.SIGINT, signal.SIGTERM)}
    node = None
    try:
        node = MeshmerizeMissionRunner()
        while rclpy.ok() and not stop_requested:
            rclpy.spin_once(node, timeout_sec=0.10)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN) # repeated forwarded Ctrl-C
        signal.signal(signal.SIGTERM, signal.SIG_DFL) # retain cleanup escalation
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        for s, handler in old_handlers.items():
            signal.signal(s, handler)
