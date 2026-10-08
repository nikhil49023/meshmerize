"""Check false-pass rejection and bag finalization independently of Gazebo."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location(
    "match_recording", Path(__file__).parents[1] / "scripts/match_recording.py")
recording = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recording)


def test_completion_requires_independent_evidence():
    state = dict(phase="COMPLETED", fault="NONE", linear=0, angular=0, led=True,
                 match_elapsed=280, actual_elapsed=100)
    arena = SimpleNamespace(inside_finish=lambda point: point == (1, 1))
    lifecycle = dict(dry_start_accepted=True, dry_finish_observed=True,
                     replaced=True, actual_start_accepted=True)
    score = dict(phase="COMPLETED", dry_time=179, actual_time=99)
    def check(**overrides):
        inputs = dict(state=state, pose=(1, 1, 0, 0), led=True, score=score, arena=arena,
                      lifecycle=lifecycle, peak_wheel=.156, wheel_limit=.15642)
        inputs.update(overrides)
        return recording.completion_checks(**inputs)
    assert all(check().values())
    assert not all(check(lifecycle={}).values())
    assert not all(check(pose=(0, 0, 0, 0)).values())
    assert not all(check(score={}).values())
    assert not all(check(peak_wheel=.2).values())
    assert not all(check(state={**state, "match_elapsed": 331}).values())


def test_statistics_measure_receipt_gaps():
    statistics = recording.TopicStatistics()
    statistics.observe(1, 10)
    statistics.observe(1.02, 10.02)
    statistics.observe(1.06, 10.06)
    result = statistics.result()
    assert result["messages"] == 3
    assert abs(result["observed_hz"] - 2/.06) < 1e-9
    assert abs(result["maximum_gap_sim_s"] - .04) < 1e-9
    assert statistics.last_wall == 10.06


def test_bag_remains_readable_after_close(tmp_path):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from std_msgs.msg import Bool
    bag = recording.BagRecorder(tmp_path / "bag")
    bag.add_topic("/meshmerize/finish_led", Bool, latched=True)
    bag.write("/meshmerize/finish_led", Bool(data=False), 0)  # no clock yet
    bag.write("/meshmerize/finish_led", Bool(data=True), 1_000_000_000)
    bag.close()
    bag.close()  # exception cleanup may close twice
    assert (tmp_path / "bag/metadata.yaml").is_file()
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(tmp_path / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    topic, message, stamp = reader.read_next()
    assert topic == "/meshmerize/finish_led" and stamp == 1_000_000_000
    assert deserialize_message(message, Bool).data is True
    assert not reader.has_next()
