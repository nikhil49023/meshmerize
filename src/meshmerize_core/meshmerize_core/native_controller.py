"""Typed, ownership-safe binding to the controller also compiled into ESP32."""
import ctypes as ct
import os
from pathlib import Path
from ament_index_python.packages import get_package_prefix

PHASES = ("READY_DRY", "DRY_RUN", "WAIT_ACTUAL", "ACTUAL_RUN", "COMPLETED", "RESTART_WAIT", "FAULT", "TIMEOUT")
MOTIONS = ("TRACK", "PROBE", "TURN", "REACQUIRE", "CLEAR", "RECOVER")
FAULTS = ("NONE", "INVALID_INPUT", "STALE_SENSOR", "TURN_TIMEOUT", "LINE_LOST", "MAP_CAPACITY", "MAP_CONFLICT", "REPLAY_MISMATCH", "RELOCALIZATION_REQUIRED")
DEFAULTS = {"pid_kp": 2.0, "pid_ki": 0.02, "pid_kd": 0.06, "nominal_speed": 0.065,
            "actual_run_nominal_speed": 0.085, "wheel_maximum_speed": 0.15642,
            "wheel_separation": 0.1534, "sensor_offset": 0.110, "line_width": 0.030,
            "node_tolerance": 0.035, "finish_confirm_distance": 0.075, "junction_clear_distance": 0.035}


class NativeController:
    def __init__(self, parameters=None, library=None):
        values = DEFAULTS | (parameters or {})
        path = library or os.environ.get("MESHMERIZE_CONTROL_LIBRARY")
        if not path:
            path = str(Path(get_package_prefix("meshmerize_controller")) / "lib/libmeshmerize_control.so")
        self.lib = ct.CDLL(path)
        p, d, vector = ct.c_void_p, ct.c_double, ct.POINTER(ct.c_double)
        signatures = {
            "maze_create": ([vector], p), "maze_destroy": ([p], None),
            "maze_start": ([p, d, d, d, d], ct.c_int), "maze_restart": ([p, d], ct.c_int),
            "maze_relocalize": ([p, ct.c_uint, d, d, d, d], ct.c_int),
            "maze_stale": ([p], None), "maze_stop": ([p], None),
            "maze_update": ([p, d, d, d, d, d, ct.c_uint, vector], None),
            "maze_tick": ([p, d, vector], None),
            "maze_node": ([p, ct.c_int, vector], ct.c_int), "maze_route_node": ([p, ct.c_int], ct.c_int),
            "maze_snapshot": ([p, p, ct.c_int], ct.c_int), "maze_restore": ([p, p, ct.c_int], ct.c_int),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.lib, name)
            function.argtypes, function.restype = args, result
        self.handle = self.lib.maze_create((d * len(DEFAULTS))(*(values[name] for name in DEFAULTS)))
        if not self.handle:
            raise MemoryError("Could not allocate maze controller")
        self.last = {}

    def close(self):
        if self.handle:
            self.lib.maze_destroy(self.handle)
            self.handle = None

    def start(self, now, pose):
        return bool(self.lib.maze_start(self.handle, now, *pose))

    def restart(self, now):
        return bool(self.lib.maze_restart(self.handle, now))

    def relocalize(self, flags, now, pose):
        return bool(self.lib.maze_relocalize(self.handle, flags, now, *pose))

    def stale(self):
        self.lib.maze_stale(self.handle)

    def stop(self):
        self.lib.maze_stop(self.handle)

    def update(self, now, pose, error, flags):
        out = (ct.c_double * 15)()
        self.lib.maze_update(self.handle, now, *pose, error, flags, out)
        return self._telemetry(out)

    def tick(self, now):
        out = (ct.c_double * 15)()
        self.lib.maze_tick(self.handle, now, out)
        return self._telemetry(out)

    def _telemetry(self, out):
        self.last = {"linear": out[0], "angular": out[1], "phase": PHASES[int(out[2])],
                     "motion": MOTIONS[int(out[3])], "fault": FAULTS[int(out[4])], "led": bool(out[5]),
                     "nodes": int(out[6]), "current_node": int(out[7]), "replay_index": int(out[8]),
                     "route_distance": out[9], "shortest_certified": bool(out[10]),
                     "dry_elapsed": out[11], "actual_elapsed": out[12], "restarts": int(out[13]), "match_elapsed": out[14]}
        return self.last

    def graph(self):
        nodes = []
        for index in range(self.last.get("nodes", 0)):
            out = (ct.c_double * 11)()
            if self.lib.maze_node(self.handle, index, out):
                nodes.append({"id": index, "x": out[0], "y": out[1], "ports": int(out[2]),
                              "neighbors": [int(v) for v in out[3:7]], "lengths": list(out[7:11])})
        route = []
        for index in range(128):
            node = self.lib.maze_route_node(self.handle, index)
            if node < 0:
                break
            route.append(node)
        return {"nodes": nodes, "route": route}

    def snapshot(self):
        size = self.lib.maze_snapshot(self.handle, None, 0)
        data = ct.create_string_buffer(size)
        self.lib.maze_snapshot(self.handle, data, size)
        return data.raw
