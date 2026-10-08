#!/usr/bin/env python3
"""Repeat one-factor controller experiments on explicit seeded stress fixtures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics

from ament_index_python.packages import get_package_share_directory, get_package_prefix
from verify_controller import run


VARIANTS = {
    'baseline': {},
    'probe_only': {'probe_speed_ratio': .82},
    'turn_only': {'turn_gain': 4.0},
    'combined': {'probe_speed_ratio': .82, 'turn_gain': 4.0},
}


def scenarios(count):
    for seed in range(count):
        if seed == 0:
            yield {'seed': seed, 'name': 'ideal'}
        else:
            yield {'seed': seed, 'name': f'stress-{seed}',
                   'sensor_noise_std': .01 + .005 * (seed % 3),
                   'left_gain': 1.0 - .005 * (seed % 3),
                   'right_gain': 1.0 - .005 * ((seed + 1) % 3),
                   'motor_response_s': .04 + .01 * (seed % 3),
                   'wheel_acceleration_m_s2': .5}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    share = Path(get_package_share_directory('meshmerize_simulation'))
    parser.add_argument('--layout', type=Path, default=share / 'config/arena_layout.json')
    parser.add_argument('--output-dir', type=Path, default=Path('reports/tonight/experiments'))
    parser.add_argument('--seeds', type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.seeds <= 100:
        parser.error('--seeds must be between 1 and 100')
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        parser.error('Choose a fresh output directory')
    layout = json.loads(args.layout.read_text())
    results = []
    for name, parameters in VARIANTS.items():
        for scenario in scenarios(args.seeds):
            report = run(layout, args.output_dir / name / str(scenario['seed']), parameters, scenario, quiet=True)
            row = {'variant': name, 'seed': scenario['seed'], 'status': report['status'],
                   'fault': report['final']['fault'], 'dry_s': report['final']['dry_elapsed'],
                   'actual_s': report['final']['actual_elapsed'],
                   'independent_shortest_verified': report['independent_shortest_verified'],
                   'on_track': report['actual_on_track'], 'wheel_cap_obeyed': report['wheel_cap_obeyed']}
            results.append(row)
            print(json.dumps(row), flush=True)
    summary = {}
    for name in VARIANTS:
        runs = [r for r in results if r['variant'] == name]
        passed = [r for r in runs if r['status'] == 'pass' and r['wheel_cap_obeyed']]
        times = sorted(r['actual_s'] for r in passed)
        summary[name] = {'completed': len(passed), 'attempted': len(runs),
                         'shortest_verified': sum(r['independent_shortest_verified'] for r in runs),
                         'on_track': sum(r['on_track'] and r['status'] == 'pass' for r in runs),
                         'median_actual_s': statistics.median(times) if times else None,
                         'worst_actual_s': max(times) if times else None,
                         'parameters': VARIANTS[name]}
    library = Path(os.environ.get('MESHMERIZE_CONTROL_LIBRARY') or
                   str(Path(get_package_prefix('meshmerize_controller')) / 'lib/libmeshmerize_control.so'))
    payload = {'results': results, 'summary': summary,
               'provenance': {'layout':str(args.layout.resolve()),
                              'layout_sha256':hashlib.sha256(args.layout.read_bytes()).hexdigest(),
                              'controller_library_sha256':hashlib.sha256(library.read_bytes()).hexdigest()},
               'scope': 'One training topology; seeded noise, response and imbalance assumptions. No hardware or competition readiness claim.'}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'benchmark.json').write_text(json.dumps(payload, indent=2) + '\n')
    lines = ['# Controlled controller experiments', '', payload['scope'], '',
             '| Variant | Completed | Shortest verified | On track | Median actual | Worst actual |',
             '|---|---:|---:|---:|---:|---:|']
    for name, s in summary.items():
        median = f"{s['median_actual_s']:.3f} s" if s['median_actual_s'] is not None else '—'
        worst = f"{s['worst_actual_s']:.3f} s" if s['worst_actual_s'] is not None else '—'
        lines.append(f"| {name} | {s['completed']}/{s['attempted']} | {s['shortest_verified']} | {s['on_track']} | {median} | {worst} |")
    lines += ['', 'Default motion parameters remain unchanged. Faster incomplete/off-track runs are not candidates for promotion. '
              'Gazebo contact validation and tomorrow’s physical measurements remain required.']
    (args.output_dir / 'EXPERIMENTS.md').write_text('\n'.join(lines) + '\n')
    if summary['baseline']['completed'] != args.seeds:
        raise SystemExit('Baseline failed a stress scenario; inspect the saved traces before selecting a candidate.')


if __name__ == '__main__':
    main()
