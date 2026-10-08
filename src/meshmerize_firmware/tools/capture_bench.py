#!/usr/bin/env python3
"""Capture bench JSONL/CSV and optionally request one bounded motor burst.

    python3 capture_bench.py --port /dev/ttyUSB0 --seconds 10
    python3 capture_bench.py --port /dev/ttyUSB0 --motor L --duty .20 --duration-ms 1000

The motor option is explicit. Firmware verification gates cannot be bypassed
by this program. PING every 200 ms maintains the firmware's 750 ms link deadline.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time

import serial


def capture(args, connection):
    fields = ['host_s', 'device_ms', 'armed', 'active', 'left_duty', 'right_duty']
    fields += [f'adc_raw_{i}' for i in range(6)] + [f'adc_mv_{i}' for i in range(6)]
    started, next_ping, info_sent = time.monotonic(), 0.0, 0.0
    motor_requested, armed, motor_sent, motor_accepted = bool(args.motor), False, False, False
    info_seen, sample_count = False, 0
    failure = None

    def send(command):
        connection.write((command + '\n').encode('ascii'))
        connection.flush()

    with (args.output_dir / 'serial.txt').open('w', buffering=1) as raw, \
         (args.output_dir / 'samples.jsonl').open('w', buffering=1) as records, \
         (args.output_dir / 'samples.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        try:
            send('STOP')
            while time.monotonic() - started < args.seconds:
                now = time.monotonic()
                if now >= next_ping:
                    send('PING'); next_ping = now + .2
                if not info_seen and (not info_sent or now - info_sent >= 1):
                    send('INFO'); info_sent = now
                line = connection.readline().decode('utf-8', errors='replace').strip()
                if not line:
                    if (not info_seen or (motor_requested and not motor_sent)) and now - started > 5:
                        failure = 'No bench INFO/ARM response within five seconds'; break
                    continue
                raw.write(line + '\n')
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue  # ESP32 boot messages remain in serial.txt.
                if not isinstance(record, dict):
                    continue
                record['host_s'] = now - started
                records.write(json.dumps(record) + '\n')
                kind = record.get('kind')
                if kind == 'info' and record.get('protocol') != 'meshmerize_bench_v1':
                    failure = 'Unexpected firmware protocol'; break
                if kind == 'info':
                    info_seen = True
                if motor_requested and kind == 'info' and not armed:
                    if not record.get('motor_verified'):
                        failure = 'Firmware MOTOR_WIRING_VERIFIED is false'; break
                    if abs(args.duty) > record['max_duty'] or args.duration_ms > record['max_burst_ms']:
                        failure = 'Requested burst exceeds firmware limits'; break
                    send('ARM'); armed = True
                elif motor_requested and kind == 'reply' and record.get('message') == 'motor wiring verification gate':
                    if not record.get('ok'):
                        failure = 'Firmware rejected ARM'; break
                    send(f'MOTOR {args.motor} {args.duty:.4f} {args.duration_ms}'); motor_sent = True
                elif kind == 'reply' and record.get('message') == 'bounded motor burst':
                    if not record.get('ok'):
                        failure = 'Firmware rejected the motor burst'; break
                    motor_accepted = True
                if kind == 'sample':
                    sample_count += 1
                    row = {key: record.get(key) for key in fields[:6]}
                    row['device_ms'] = record['ms']
                    for prefix in ('adc_raw', 'adc_mv'):
                        values = record.get(prefix)
                        if values is not None:
                            row.update({f'{prefix}_{i}': v for i, v in enumerate(values)})
                    writer.writerow(row); stream.flush()
        finally:
            # Link watchdog is the fallback if USB disappears before this write.
            try:
                send('STOP')
            except serial.SerialException:
                pass
    if motor_requested and not motor_accepted and failure is None:
        failure = 'No motor acceptance response was observed'
    if not info_seen and failure is None:
        failure = 'No bench firmware INFO response was observed'
    if not sample_count and failure is None:
        failure = 'No bench samples were observed'
    return {'motor_requested': motor_requested, 'motor_accepted': motor_accepted,
            'info_seen': info_seen, 'sample_count': sample_count, 'failure': failure}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True)
    parser.add_argument('--seconds', type=float, default=10)
    parser.add_argument('--output-dir', type=Path, default=Path('reports/bench') / datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    parser.add_argument('--motor', choices=('L', 'R', 'B'))
    parser.add_argument('--duty', type=float, default=.20)
    parser.add_argument('--duration-ms', type=int, default=1000)
    parser.add_argument('--supply-voltage', type=float, help='Manually measured motor supply voltage; metadata only')
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or args.seconds < 6:
        parser.error('--seconds must be finite and at least six')
    if not math.isfinite(args.duty) or not 0 < abs(args.duty) <= 1 or not 1 <= args.duration_ms <= 3000:
        parser.error('Duty must be nonzero within [-1,1]; duration must be 1–3000 ms')
    if args.supply_voltage is not None and (not math.isfinite(args.supply_voltage) or args.supply_voltage <= 0):
        parser.error('--supply-voltage must be finite and positive')
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        parser.error('Choose a fresh output directory')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {**vars(args), 'output_dir': str(args.output_dir.resolve()),
                'utc_start': datetime.now(timezone.utc).isoformat(),
                'measures_rpm_current_or_torque': False,
                'adc_millivolts_are_estimates': True}
    try:
        with serial.Serial(args.port, 115200, timeout=.05, write_timeout=.5) as connection:
            manifest.update(capture(args, connection))
    except (serial.SerialException, OSError, KeyboardInterrupt) as error:
        manifest['failure'] = str(error) or 'Interrupted'
    (args.output_dir / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    if manifest.get('failure'):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
