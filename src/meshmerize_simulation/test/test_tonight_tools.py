"""Independent scoring examples and phase-boundary timing regressions."""
import csv
import importlib.util
import json
from pathlib import Path
import sys


def load(name):
    path = Path(__file__).parents[1] / 'scripts' / f'{name}.py'
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


load('arena_oracle')
analysis = load('analyze_match')
scoring = load('score_rules')


def test_shortest_path_time_credit_and_overtime_formula():
    assert scoring.score_components(4, 150, 75, True, True)['total'] == 270
    assert scoring.score_components(4, 120, 60, True, True)['total'] == 315
    score = scoring.score_components(4, 120, 60, False, True)
    assert score['S'] == score['T'] == 0 and score['total'] == 195
    overtime = scoring.score_components(4, 181.8, None, False, True)
    assert abs(overtime['C'] + 1.8) < 1e-9
    assert abs(overtime['total'] - 133.2) < 1e-9


def test_analysis_excludes_waiting_and_finish_tail(tmp_path):
    (tmp_path / 'inputs').mkdir(); (tmp_path / 'session').mkdir()
    layout = dict(arena_size_mm=2300,start_mm=[200,1000],start_heading_rad=0,
                  checkpoints_mm=[],segments_mm=[[200,1000,2000,1000]],
                  finish_rect_mm=[1800,800,2200,1200],line_width_mm=30)
    (tmp_path / 'inputs/layout.json').write_text(json.dumps(layout))
    result = dict(status='pass',final=dict(dry_elapsed=3,actual_elapsed=2,route_distance=1.65,shortest_certified=False),
                  score=dict(actual_distance=1.6,shortest_verified_from_ground_truth=True))
    (tmp_path / 'mission_results.json').write_text(json.dumps(result))
    (tmp_path / 'session/session.json').write_text(json.dumps({'graph':{'nodes':[
        dict(id=0,ports=3,neighbors=[1,-1,-1,-1]),dict(id=1,ports=4,neighbors=[-1,-1,0,-1])]}}))
    with (tmp_path / 'telemetry.csv').open('w',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['sim_s','phase','motion'])
        writer.writerows([(1,'READY_DRY','TRACK'),(2,'DRY_RUN','TRACK'),(3,'DRY_RUN','PROBE'),
                          (5,'WAIT_ACTUAL','PROBE'),(10,'ACTUAL_RUN','TRACK'),(12,'COMPLETED','PROBE')])
    with (tmp_path / 'ground_truth.csv').open('w',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['sim_s','phase','x_m','y_m'])
        writer.writerows([(2,'DRY_RUN',-.95,.15),(10,'ACTUAL_RUN',-.95,.15),(11.99,'ACTUAL_RUN',.65,.15),(12,'COMPLETED',.75,.15)])
    report=analysis.analyze(tmp_path)
    assert report['motion_seconds_estimated']['DRY_RUN'] == {'TRACK':1,'PROBE':2}
    assert report['motion_seconds_estimated']['ACTUAL_RUN'] == {'TRACK':2}
    assert report['unexplored_ports'] == [{'node':0,'direction':1}]
    assert report['first_pad_entry_observed'] and report['samples_outside_25mm_centerline'] == 0
    assert abs(report['oracle_distance_m']-1.6)<1e-9
    assert report['topological_shortest_from_oracle_visits']
    assert abs(report['actual_distance_by_motion_estimated_m']['TRACK']-1.6)<1e-9
    analysis.write_report(report,tmp_path / 'analysis')
    assert (tmp_path / 'analysis/BASELINE.md').is_file()
