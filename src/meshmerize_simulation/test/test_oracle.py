import importlib.util
import math
from pathlib import Path

spec=importlib.util.spec_from_file_location('arena_oracle',Path(__file__).parents[1]/'scripts/arena_oracle.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def test_split_intersections_and_finish_entry():
    layout={'arena_size_mm':2300,'line_width_mm':30,'start_mm':[100,100],'start_heading_rad':0,
            'finish_rect_mm':[700,700,1100,1100],'checkpoints_mm':[[500,100]],
            'segments_mm':[[100,100,900,100],[900,100,900,900],[100,100,100,900],[100,900,900,900],[500,100,500,900]]}
    arena=module.ArenaOracle(layout)
    assert math.isclose(arena.shortest_distance,1.4)
    assert arena.inside_finish(arena.shortest_route[-1])
    assert arena.white(arena.start) and arena.on_track(arena.start)
    assert not arena.white((0,0)) and not arena.on_track((0,0))
