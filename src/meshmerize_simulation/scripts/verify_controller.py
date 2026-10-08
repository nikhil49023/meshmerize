#!/usr/bin/env python3
"""Deterministic six-sensor planar runs complement real Gazebo contact tests.

The fixture owns the arena. Navigation receives only reflectance and pose inputs.
The harness replaces the bot at START between phases, like a handler. Optional
noise/response scenarios are assumptions, not hardware measurements.
"""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import random

from ament_index_python.packages import get_package_share_directory
from meshmerize_core.native_controller import DEFAULTS, NativeController
from arena_oracle import ArenaOracle


def observation(arena, pose, offset=.110, rng=None, noise=0.0):
    """Sample finite footprints across the existing 62 mm virtual sensor span."""
    x, y, yaw = pose
    cosine, sine = math.cos(yaw), math.sin(yaw)
    values = []
    for index in range(6):
        lateral = .03075 * (1 - 2 * index / 5)
        px = x + cosine * offset - sine * lateral
        py = y + sine * offset + cosine * lateral
        reading = sum(arena.white((px + dx, py + dy))
                      for dx in (-.0015, 0, .0015) for dy in (-.0015, 0, .0015)) / 9
        perturbation = rng.gauss(0, noise) if rng is not None and noise else 0
        values.append(max(0.0, min(1.0, reading + perturbation)))
    total = sum(values)
    error = sum(v * (1 - 2 * i / 5) for i, v in enumerate(values)) / total if total > .4 else 0
    flags = 1 if total > .4 else 0
    if values[2] > .6 or values[3] > .6:
        flags |= 8
    both_center = values[2] > .6 and values[3] > .6
    if both_center and values[0] > .6:
        flags |= 2
    if both_center and values[5] > .6:
        flags |= 4
    if all(value > .65 for value in values):
        flags |= 16
    return error, flags


class WheelResponse:
    """First-order speed response with an optional acceleration bound."""
    def __init__(self, scenario, dt):
        response = scenario.get('motor_response_s', 0.0)
        acceleration = scenario.get('wheel_acceleration_m_s2', math.inf)
        if response < 0 or acceleration <= 0:
            raise ValueError('Response must be nonnegative and acceleration positive')
        self.alpha = 1 - math.exp(-dt / response) if response else 1.0
        self.change_limit = acceleration * dt
        self.gains = (scenario.get('left_gain', 1.0), scenario.get('right_gain', 1.0))
        self.speeds = [0.0, 0.0]

    def reset(self):
        self.speeds = [0.0, 0.0]

    def update(self, targets):
        for index, target in enumerate(targets):
            change = self.alpha * (target * self.gains[index] - self.speeds[index])
            self.speeds[index] += max(-self.change_limit, min(self.change_limit, change))
        return self.speeds


def run(layout, output, parameters=None, scenario=None, quiet=False):
    supplied = parameters or {}
    unknown = supplied.keys() - DEFAULTS.keys()
    if unknown:
        raise ValueError(f'Unknown controller parameters: {sorted(unknown)}')
    parameters = DEFAULTS | supplied
    scenario = scenario or {}
    arena = ArenaOracle(layout)
    rng = random.Random(scenario.get('seed', 0))
    pose = [*arena.start, arena.heading]
    now, dt = 0.0, .02
    plant = WheelResponse(scenario, dt)
    events, trace = [], []
    motion_seconds = defaultdict(lambda: defaultdict(float))
    actual_started, last_phase = False, None
    actual_distance, first_entry_distance = 0.0, None
    on_track, peak_wheel = True, 0.0
    separation = parameters['wheel_separation']

    with NativeController(parameters) as bot:
        if not bot.start(now, pose):
            raise RuntimeError('Initial START rejected')
        for step in range(17000):
            error, flags = observation(arena, pose, parameters['sensor_offset'], rng,
                                       scenario.get('sensor_noise_std', 0.0))
            state = bot.update(now, pose, error, flags)
            if state['phase'] != last_phase:
                events.append({'time': round(now, 3), 'pose': pose[:], **state})
                last_phase = state['phase']
            if step % 10 == 0:
                trace.append([now, *pose, error, flags, state['phase'], state['motion']])
            if state['phase'] == 'WAIT_ACTUAL' and not actual_started:
                actual_started = True
                pose = [*arena.start, arena.heading]
                plant.reset()
                now += 2  # Handler replacement consumes overall match time.
                if not bot.start(now, pose):
                    raise RuntimeError('Actual START rejected')
                continue
            if state['phase'] in ('COMPLETED', 'FAULT', 'TIMEOUT'):
                break

            linear, angular = state['linear'], state['angular']
            targets = (linear - angular * separation / 2, linear + angular * separation / 2)
            peak_wheel = max(peak_wheel, *map(abs, targets))
            left, right = plant.update(targets)
            linear, angular = (left + right) / 2, (right - left) / separation
            previous = pose[:]
            midpoint = pose[2] + angular * dt / 2
            pose[0] += linear * dt * math.cos(midpoint)
            pose[1] += linear * dt * math.sin(midpoint)
            pose[2] = math.atan2(math.sin(pose[2] + angular * dt), math.cos(pose[2] + angular * dt))
            now += dt
            motion_seconds[state['phase']][state['motion']] += dt
            if state['phase'] == 'ACTUAL_RUN' and first_entry_distance is None:
                actual_distance += math.dist(previous[:2], pose[:2])
                on_track &= arena.on_track(pose[:2])
                if arena.inside_finish(pose[:2]):
                    first_entry_distance = actual_distance

        report = {
            'status': 'pass' if state['phase'] == 'COMPLETED' else 'fail',
            'model': 'Planar differential-drive kinematics; optional wheel response; no slip or rendering',
            'oracle_shortest_distance': arena.shortest_distance,
            'events': events, 'final': state, 'graph': bot.graph(),
            'scenario': scenario, 'parameters': parameters, 'motion_seconds': dict(motion_seconds),
            'actual_distance_to_first_pad_entry_m': first_entry_distance, 'actual_on_track': on_track,
            'independent_shortest_verified': bool(first_entry_distance is not None and on_track and
                .95 * arena.shortest_distance <= first_entry_distance <= 1.05 * arena.shortest_distance),
            'peak_commanded_wheel_m_s': peak_wheel,
            'wheel_cap_obeyed': peak_wheel <= parameters['wheel_maximum_speed'] + 1e-9,
            'hardware_validation': False,
        }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'kinematic_results.json').write_text(json.dumps(report, indent=2) + '\n')
    with (output / 'kinematic_trace.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['time', 'x', 'y', 'yaw', 'error', 'flags', 'phase', 'motion'])
        writer.writerows(trace)
    if not quiet:
        print(json.dumps({'status': report['status'], 'final': state,
                          'events': [(event['time'], event['phase']) for event in events]}, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout', type=Path, default=Path(get_package_share_directory('meshmerize_simulation')) / 'config/arena_layout.json')
    parser.add_argument('--output-dir', type=Path, default=Path('reports/controller_validation/kinematic'))
    args = parser.parse_args()
    result = run(json.loads(args.layout.read_text()), args.output_dir)
    raise SystemExit(0 if result['status'] == 'pass' else 1)


if __name__ == '__main__':
    main()
