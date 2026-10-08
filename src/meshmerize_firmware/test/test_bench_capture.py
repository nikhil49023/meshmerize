"""Check host gating, STOP cleanup and keepalive without connecting a robot."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location('capture_bench',Path(__file__).parents[1]/'tools/capture_bench.py')
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


class FakeSerial:
    def __init__(self,verified=True):
        self.verified=verified;self.commands=[];self.queue=[]
    def write(self,data):
        command=data.decode().strip();self.commands.append(command)
        if command=='INFO':
            self.queue.append(dict(kind='info',protocol='meshmerize_bench_v1',motor_verified=self.verified,
                                   sensor_verified=False,max_duty=.3,max_burst_ms=3000))
        if command=='ARM':self.queue.append(dict(kind='reply',ok=self.verified,message='motor wiring verification gate'))
        if command.startswith('MOTOR '):self.queue.append(dict(kind='reply',ok=True,message='bounded motor burst'))
    def flush(self):pass
    def readline(self):
        record=self.queue.pop(0) if self.queue else dict(kind='sample',ms=100,armed=False,active=False,
                                                       left_duty=0,right_duty=0,adc_raw=None,adc_mv=None)
        return (json.dumps(record)+'\n').encode()


def setup_clock(monkeypatch):
    current=[0.0]
    def now():current[0]+=.05;return current[0]
    monkeypatch.setattr(capture.time,'monotonic',now)


def test_unverified_gate_never_sends_arm_or_motor(tmp_path,monkeypatch):
    setup_clock(monkeypatch);connection=FakeSerial(verified=False)
    args=SimpleNamespace(output_dir=tmp_path,seconds=6,motor='L',duty=.2,duration_ms=1000)
    result=capture.capture(args,connection)
    assert result['failure']=='Firmware MOTOR_WIRING_VERIFIED is false'
    assert not any(c=='ARM' or c.startswith('MOTOR') for c in connection.commands)
    assert connection.commands[0]==connection.commands[-1]=='STOP'


def test_explicit_burst_checks_info_and_sends_keepalive(tmp_path,monkeypatch):
    setup_clock(monkeypatch);connection=FakeSerial()
    args=SimpleNamespace(output_dir=tmp_path,seconds=6,motor='R',duty=.2,duration_ms=1000)
    result=capture.capture(args,connection)
    assert result['failure'] is None and result['motor_accepted'] and result['sample_count']>0
    assert connection.commands.index('INFO') < connection.commands.index('ARM') < connection.commands.index('MOTOR R 0.2000 1000')
    assert connection.commands.count('PING')>5 and connection.commands[-1]=='STOP'


def test_passive_capture_never_requests_motion(tmp_path,monkeypatch):
    setup_clock(monkeypatch);connection=FakeSerial()
    args=SimpleNamespace(output_dir=tmp_path,seconds=6,motor=None,duty=.2,duration_ms=1000)
    result=capture.capture(args,connection)
    assert result['failure'] is None and not result['motor_requested']
    assert not any(c=='ARM' or c.startswith('MOTOR') for c in connection.commands)
