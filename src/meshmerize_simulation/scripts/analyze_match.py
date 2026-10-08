#!/usr/bin/env python3
"""Explain a completed match from saved logs; never participates in navigation."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
import json
import math
from pathlib import Path

from arena_oracle import ArenaOracle


def analyze(directory):
    directory = Path(directory)
    result = json.loads((directory / 'mission_results.json').read_text())
    layout = json.loads((directory / 'inputs/layout.json').read_text())
    arena = ArenaOracle(layout)
    with (directory / 'telemetry.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    durations = defaultdict(lambda: defaultdict(float))
    entries = defaultdict(lambda: defaultdict(int))
    last_identity = None
    for index, row in enumerate(rows):
        phase, motion = row['phase'], row['motion']
        identity = (phase, motion)
        if phase in ('DRY_RUN', 'ACTUAL_RUN'):
            if identity != last_identity:
                entries[phase][motion] += 1
            if index + 1 < len(rows):
                interval = float(rows[index + 1]['sim_s']) - float(row['sim_s'])
                if interval < 0:
                    raise ValueError('Telemetry simulation time moved backwards')
                durations[phase][motion] += interval
        last_identity = identity

    with (directory / 'ground_truth.csv').open(newline='') as stream:
        truth = [r for r in csv.DictReader(stream) if r['phase'] == 'ACTUAL_RUN']
    # Diagnose only the trace up to first pad entry, matching the referee.
    deviations, driven, previous, reached = [], 0.0, None, False
    visits = []
    motion_distance = defaultdict(float)
    sample_times = [float(row['sim_s']) for row in rows]
    for row in truth:
        point = (float(row['x_m']), float(row['y_m']))
        if previous is not None:
            increment = math.dist(point, previous)
            driven += increment
            owner = bisect_right(sample_times, float(row['sim_s'])) - 1
            if owner >= 0:
                motion_distance[rows[owner]['motion']] += increment
        previous = point
        deviation = min(arena.distance_segment(point, segment) for segment in arena.segments)
        deviations.append(0.0 if arena.inside_finish(point) else deviation)
        vertex = min(arena.points, key=lambda p: math.dist(p, point))
        if math.dist(vertex, point) <= .04 and (not visits or visits[-1] != vertex):
            visits.append(vertex)
        if arena.inside_finish(point):
            reached = True
            break
    score = result.get('score', {})
    final = result.get('final', {})
    session_path = directory / 'session/session.json'
    graph = json.loads(session_path.read_text()).get('graph', {}) if session_path.exists() else {}
    unknown = [{'node': n['id'], 'direction': d} for n in graph.get('nodes', [])
               for d in range(4) if n['ports'] & (1 << d) and n['neighbors'][d] < 0]
    oracle = arena.shortest_distance
    actual = score.get('actual_distance', driven)
    invalid_jumps, nominal_route = [], 0.0
    for a, b in zip(visits, visits[1:]):
        weight = arena.edges[a].get(b)
        if weight is None:
            invalid_jumps.append([a,b])
        else:
            nominal_route += weight
    topology_shortest = bool(reached and visits and visits[0] == arena.start and
                             arena.inside_finish(visits[-1]) and not invalid_jumps and
                             abs(nominal_route-oracle) < 1e-8)
    return {
        'source': str(directory.resolve()), 'status': result['status'],
        'dry_seconds': final.get('dry_elapsed'), 'actual_seconds': final.get('actual_elapsed'),
        'motion_seconds_estimated': dict(durations), 'motion_entries': dict(entries),
        'timing_method': 'Previous telemetry sample owns the interval until the next sample; phase boundaries are sampled.',
        'oracle_distance_m': oracle, 'learned_distance_m': final.get('route_distance'),
        'referee_actual_distance_m': actual,
        'distance_excess_percent': 100 * (actual / oracle - 1) if math.isfinite(oracle) and oracle > 0 else None,
        'shortest_verified': score.get('shortest_verified_from_ground_truth', False),
        'global_shortest_certified': final.get('shortest_certified', False),
        'unexplored_ports': unknown, 'first_pad_entry_observed': reached,
        'maximum_centerline_deviation_m': max(deviations, default=0),
        'samples_outside_25mm_centerline': sum(d > .025 for d in deviations),
        'actual_samples_to_first_pad_entry': len(deviations),
        'actual_distance_by_motion_estimated_m': dict(motion_distance),
        'oracle_vertex_visit_radius_m': .04,
        'oracle_vertex_visits': visits, 'oracle_vertex_invalid_jumps': invalid_jumps,
        'nominal_route_from_oracle_vertex_visits_m': nominal_route,
        'topological_shortest_from_oracle_visits': topology_shortest,
        'limits': 'CAD/contact model and sensor proxy; no measured motor curve, battery sag or ESP32 timing.',
    }


def write_report(report, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'analysis.json').write_text(json.dumps(report, indent=2) + '\n')
    lines = ['# Match baseline analysis', '',
             f"Source: `{report['source']}`", '',
             f"Dry: **{report['dry_seconds']:.3f} s**. Actual: **{report['actual_seconds']:.3f} s**.", '',
             '| Phase | Track | Probe | Turn | Clear | Reacquire | Recover |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for phase, values in report['motion_seconds_estimated'].items():
        lines.append('| ' + phase + ' | ' + ' | '.join(f'{values.get(m, 0):.3f} s'
                     for m in ('TRACK', 'PROBE', 'TURN', 'CLEAR', 'REACQUIRE', 'RECOVER')) + ' |')
    lines += ['', report['timing_method'], '',
              f"Oracle route to first pad entry: {report['oracle_distance_m']:.3f} m; "
              f"learned route to the controller's finish landmark: {report['learned_distance_m']:.3f} m; "
              f"referee-driven distance: {report['referee_actual_distance_m']:.3f} m "
              f"({report['distance_excess_percent']:+.2f}%). These endpoints are not identical.", '',
              f"Independent shortest-path check: **{report['shortest_verified']}**. "
              f"Global certificate: **{report['global_shortest_certified']}**, "
              f"with {len(report['unexplored_ports'])} unknown ports.", '',
              f"Before first pad entry, {report['samples_outside_25mm_centerline']} of "
              f"{report['actual_samples_to_first_pad_entry']} truth samples are beyond the referee's "
              f"25 mm centerline tolerance. Maximum deviation: "
              f"{1000 * report['maximum_centerline_deviation_m']:.1f} mm.", '',
              'Actual driven distance apportioned by sampled motion state: ' +
              ', '.join(f'{motion} {distance:.3f} m' for motion,distance in report['actual_distance_by_motion_estimated_m'].items()) +
              '. This includes physical drift while turning/braking; state boundaries are sampled.', '',
              f"An additional offline audit maps successive visits within 40 mm of oracle vertices. "
              f"Its nominal route distance is {report['nominal_route_from_oracle_vertex_visits_m']:.3f} m; "
              f"topological shortest check: **{report['topological_shortest_from_oracle_visits']}**, "
              f"with {len(report['oracle_vertex_invalid_jumps'])} unmatched jumps. "
              'This is a separate diagnostic, not a changed score or proof for an unknown maze.', '',
              'The simulator uses a provisional 5% driven-distance tolerance; the supplied rules '
              'do not specify that numerical tolerance. Distance inflation and off-track samples '
              'can therefore withhold this simulator estimate even when '
              'the learned graph chooses its shortest route. Unknown ports separately prevent proof '
              'that no unseen shorter route exists. Do not attribute both to Dijkstra.', '',
              'Experiment order: probe-speed ratio; turn feedback gain; combined candidate. '
              'Keep nominal speeds, wheel cap, braking pause and finish confirmation fixed.', '', report['limits']]
    (output / 'BASELINE.md').write_text('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('match_directory', type=Path)
    parser.add_argument('--output-dir', type=Path, default=Path('reports/tonight/baseline'))
    args = parser.parse_args()
    report = analyze(args.match_directory)
    write_report(report, args.output_dir)
    print(args.output_dir / 'BASELINE.md')


if __name__ == '__main__':
    main()
