#!/usr/bin/env python3
"""Reproduce review findings against unmodified source; this is inspection evidence.

Run with ROS Jazzy and this workspace overlay sourced. No ROS node or simulator
is started. Modules are loaded by file path without changing PYTHONPATH.
"""
import contextlib
import importlib.util
import io
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np

WORKSPACE = Path(__file__).resolve().parents[3]
CORE = WORKSPACE / "src/meshmerize_core/meshmerize_core"


def load(name):
    spec = importlib.util.spec_from_file_location("review_" + name, CORE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    nav_module = load("maze_navigator")
    pid_module = load("line_pid")
    qtr_module = load("qtr_emulator")
    referee_module = load("competition_referee")
    runner_module = load("meshmerize_runner")
    clock = SimpleNamespace(now=100.0)
    fake_time = SimpleNamespace(time=lambda: clock.now)
    nav_module.time = fake_time
    pid_module.time = fake_time
    results = {}

    cross = np.zeros((120, 160, 3), dtype=np.uint8)
    cross[65:92, :, :] = 255
    qtr = qtr_module.QTREmulator()
    labels = [qtr.process_image(cross)[3] for _ in range(5)]
    assert labels[-1] == "END_ZONE"
    results["horizontal_cross_strip_false_finish"] = {
        "labels_from_five_calls_on_same_image": labels,
        "whole_frame_white": bool(np.all(cross == 255)),
    }

    navigator = nav_module.MazeNavigator()
    clock.now = 110.0
    assert navigator.handle_junction("END_ZONE") == "STOP"
    dry_time = navigator.dry_run_time
    stage_at_dry_finish = navigator.stage
    clock.now = 112.1
    assert navigator.handle_junction("END_ZONE") == "STOP"
    assert navigator.stage == "COMPLETED"
    results["same_finish_completes_both_runs"] = {
        "stage_after_dry_finish": stage_at_dry_finish,
        "stage_after_second_finish_without_start_or_relocation": navigator.stage,
        "dry_elapsed_s": dry_time,
        "actual_reported_elapsed_s": navigator.actual_run_time,
        "elapsed_since_dry_finish_s": clock.now - 110.0,
    }

    navigator = nav_module.MazeNavigator()
    assert navigator.handle_junction("BRANCH_RIGHT") == "R"
    results["right_branch_straight_exit_not_selected"] = navigator.recorded_turns
    results["cycle_turn_string_is_not_reduced"] = nav_module.MazeNavigator.simplify_path(
        ["L", "L", "L", "L"]
    )
    results["missing_general_turn_reduction"] = {
        "input": ["R", "B", "R"],
        "output": nav_module.MazeNavigator.simplify_path(["R", "B", "R"]),
        "expected_net_turn": "S",
    }

    straight = np.zeros((120, 160, 3), dtype=np.uint8)
    straight[:, 64:96, :] = 255
    publications = []
    runner = SimpleNamespace(
        latest_cv_image=straight,
        qtr=qtr_module.QTREmulator(),
        navigator=nav_module.MazeNavigator(),
        pid=pid_module.LinePIDController(),
        cmd_pub=SimpleNamespace(publish=publications.append),
    )
    runner_module.MeshmerizeMissionRunner.control_loop(runner)
    clock.now += 20.0
    runner_module.MeshmerizeMissionRunner.control_loop(runner)
    assert publications[-1].linear.x > 0.0
    stale_command = publications[-1].linear.x
    count_before_missing = len(publications)
    runner.latest_cv_image = None
    runner_module.MeshmerizeMissionRunner.control_loop(runner)
    results["sensor_loss_has_no_stop"] = {
        "forward_command_after_20s_without_image_update_m_s": stale_command,
        "stop_command_published_when_image_is_none": len(publications) > count_before_missing,
    }

    steering = []
    for side, x0, x1 in [("image_left", 40, 62), ("image_right", 99, 121)]:
        image = np.zeros((120, 160, 3), dtype=np.uint8)
        image[:, x0:x1, :] = 255
        _, _, error, _ = qtr_module.QTREmulator().process_image(image)
        pid = pid_module.LinePIDController(ki=0, kd=0)
        v, omega = pid.compute_following(error)
        steering.append({"line": side, "error": error, "angular_command_rad_s": omega})
    results["camera_pid_steering_sign"] = steering

    pid = pid_module.LinePIDController()
    pid.start_pivot("UTURN")
    clock.now += 1.25
    maneuver_before = pid.maneuver_start_time
    navigator = nav_module.MazeNavigator()
    navigator.handle_junction("DEAD_END")
    pid.start_pivot("UTURN")
    results["uturn_retrigger_before_completion"] = {
        "maneuver_duration_s": pid.maneuver_duration,
        "navigator_dead_end_cooldown_s": navigator.junction_cooldown - clock.now,
        "retrigger_after_s": clock.now - maneuver_before,
        "maneuver_timer_reset": pid.maneuver_start_time == clock.now,
    }

    referee = referee_module.CompetitionReferee()
    referee.record_dry_run_finish(20, False)
    referee.record_actual_run_finish(10, False)
    cp = referee.checkpoints["CP1"]
    referee.update_pose(cp["x"], cp["y"])
    assert referee.checkpoints_covered == 1
    results["checkpoint_awarded_after_dry_run"] = referee.checkpoints_covered
    referee.record_actual_run_finish(10, True)
    results["shortest_path_accepted_from_boolean"] = referee.shortest_path_verified

    cfg = json.loads((WORKSPACE / "src/meshmerize_simulation/config/arena_layout.json").read_text())
    differences = []
    for (name, cp), (x, y) in zip(referee.checkpoints.items(), cfg["checkpoints_mm"]):
        expected_x, expected_y = x / 1000 - 1.15, 1.15 - y / 1000
        differences.append({"checkpoint": name, "offset_mm": math.hypot(
            cp["x"] - expected_x, cp["y"] - expected_y
        ) * 1000})
    x0, y0, x1, y1 = cfg["finish_rect_mm"]
    results["referee_geometry_disagrees_with_arena"] = {
        "checkpoint_offsets": differences,
        "arena_finish_bounds_m": {"x_min": x0 / 1000 - 1.15, "x_max": x1 / 1000 - 1.15,
                                  "y_min": 1.15 - y1 / 1000, "y_max": 1.15 - y0 / 1000},
        "referee_finish_bounds_m": referee.end_zone,
    }

    referee = referee_module.CompetitionReferee()
    referee.checkpoints_covered = 4
    referee.record_dry_run_finish(0, True)
    referee.record_actual_run_finish(0, True)
    card, total = referee.generate_scorecard()
    results["scorecard_denominator"] = {"formula_zero_time_total": total,
                                        "displayed_maximum": 330.0}
    assert total == 495.0

    path = Path(__file__).with_name("reproduction_results.json")
    path.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture):
        main()
    output = capture.getvalue()
    Path(__file__).with_name("reproduction.log").write_text(output)
    print(output, end="")
