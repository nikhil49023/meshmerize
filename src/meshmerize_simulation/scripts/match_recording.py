"""Measurements and durable logs for the simulator's independent match fixture.

The mission never imports this module. ROS messages are recorded as received;
sensor timestamps and local receipt timestamps remain distinct measurements.
"""
import csv
import json
import math


class TopicStatistics:
    """Count delivered messages and measure positive simulation-time gaps."""

    def __init__(self):
        self.count = 0
        self.first = self.last = None
        self.last_wall = None
        self.gaps = []

    def observe(self, simulated, wall):
        self.count += 1
        if self.first is None:
            self.first = simulated
        elif simulated > self.last:
            self.gaps.append(simulated - self.last)
        self.last, self.last_wall = simulated, wall

    def result(self):
        duration = (self.last - self.first) if self.count > 1 else 0.0
        ordered = sorted(self.gaps)
        return {
            "messages": self.count,
            "first_sim_s": self.first,
            "last_sim_s": self.last,
            "observed_hz": (self.count - 1) / duration if duration > 0 else 0.0,
            "maximum_gap_sim_s": max(ordered, default=0.0),
            "p95_gap_sim_s": ordered[max(0, math.ceil(.95 * len(ordered)) - 1)] if ordered else 0.0,
        }


class BagRecorder:
    """Synchronous MCAP writer owned by the fixture; no discovery/startup race.

    Topics exist before the first START. Camera images are optional because an
    uncompressed full match is approximately 0.8 GB. MCAP uses fast Zstd chunk
    compression. close() finalizes metadata even after a failed mission.
    """

    def __init__(self, path):
        import rosbag2_py
        self.api = rosbag2_py
        self.writer = rosbag2_py.SequentialWriter()
        self.writer.open(
            rosbag2_py.StorageOptions(uri=str(path), storage_id="mcap",
                                     storage_preset_profile="zstd_fast"),
            rosbag2_py.ConverterOptions("", ""),
        )
        self.messages = {}

    def add_topic(self, name, message_type, latched=False):
        # Jazzy exposes its C++ QoS bindings in _storage, not the top-level API.
        from rosbag2_py._storage import QoS
        qos = QoS(10).reliable().transient_local() if latched else QoS(10).best_effort()
        metadata = self.api.TopicMetadata(
            id=len(self.messages), name=name,
            type=f"{message_type.__module__.split('.')[0]}/msg/{message_type.__name__}",
            serialization_format="cdr", offered_qos_profiles=[qos],
        )
        self.writer.create_topic(metadata)
        self.messages[name] = 0

    def write(self, name, message, timestamp):
        from rclpy.serialization import serialize_message
        # Avoid epoch-zero samples followed by a jump at the first /clock.
        if timestamp > 0 and name in self.messages:
            self.writer.write(name, serialize_message(message), timestamp)
            self.messages[name] += 1

    def close(self):
        if self.writer is not None:
            self.writer.close()
            self.writer = None


class MatchLogs:
    """Stream CSV/JSONL to disk so interruption retains the measured history."""

    TELEMETRY_FIELDS = (
        "sim_s", "wall_s", "phase", "motion", "fault", "nodes", "current_node",
        "replay_index", "dry_elapsed", "actual_elapsed", "match_elapsed",
        "route_distance", "restarts", "led", "shortest_certified", "sensor_error",
        "sensor_flags", "command_linear_m_s", "command_angular_rad_s",
        "left_target_m_s", "right_target_m_s", "truth_x_m", "truth_y_m", "truth_z_m",
        "truth_yaw_rad", "local_x_m", "local_y_m", "local_yaw_rad",
        "reflectance_0", "reflectance_1", "reflectance_2", "reflectance_3",
        "reflectance_4", "reflectance_5",
    )

    def __init__(self, directory):
        self.handles = []
        self.telemetry = self._csv(directory / "telemetry.csv", self.TELEMETRY_FIELDS)
        self.truth = self._csv(directory / "ground_truth.csv", (
            "sim_s", "wall_s", "phase", "x_m", "y_m", "z_m", "yaw_rad", "speed_m_s"))
        self.status_file = self._open(directory / "status.jsonl")
        self.score_file = self._open(directory / "score.jsonl")
        self.event_file = self._open(directory / "events.jsonl")

    def _open(self, path):
        handle = path.open("w", buffering=1)
        self.handles.append(handle)
        return handle

    def _csv(self, path, fields):
        writer = csv.DictWriter(self._open(path), fieldnames=fields)
        writer.writeheader()
        return writer

    @staticmethod
    def json_line(handle, value):
        handle.write(json.dumps(value, allow_nan=False) + "\n")

    def close(self):
        for handle in self.handles:
            handle.close()


def completion_checks(state, pose, led, score, arena, lifecycle, peak_wheel, wheel_limit):
    """Require evidence of both phases, not just the mission's COMPLETED flag."""
    return {
        "dry_start_accepted": lifecycle.get("dry_start_accepted", False),
        "dry_finish_observed": lifecycle.get("dry_finish_observed", False),
        "handler_replaced_at_start": lifecycle.get("replaced", False),
        "actual_start_accepted": lifecycle.get("actual_start_accepted", False),
        "both_phases_completed": state.get("phase") == "COMPLETED" and state.get("fault") == "NONE",
        "zero_final_command": abs(state.get("linear", 1)) < 1e-8 and abs(state.get("angular", 1)) < 1e-8,
        "finish_led_on": bool(led and state.get("led")),
        "ground_truth_inside_finish": pose is not None and arena.inside_finish(pose[:2]),
        "within_match_budget": 0 < state.get("match_elapsed", math.inf) <= 330,
        "within_actual_budget": 0 < state.get("actual_elapsed", math.inf) <= 150,
        "wheel_commands_within_limit": math.isfinite(peak_wheel) and peak_wheel <= wheel_limit + 1e-6,
        "independent_referee_observed_finish": (
            score.get("phase") == "COMPLETED" and score.get("dry_time") is not None
            and score.get("actual_time") is not None),
    }
