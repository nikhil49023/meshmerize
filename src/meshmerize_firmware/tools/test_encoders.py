#!/usr/bin/env python3
"""Dedicated Wheel Encoder Diagnostic & Characterization Tool for Meshmerize Robot.

Pins:
  Left Encoder:  GPIO 34
  Right Encoder: GPIO 35
"""
import argparse
import json
import sys
import time
import serial


def send_cmd(ser, cmd: str):
    ser.write((cmd + '\n').encode('ascii'))
    ser.flush()
    time.sleep(0.05)


def run_interactive_monitor(ser, duration=15.0, ticks_per_rev=20.0):
    print("\n" + "=" * 75)
    print("      INTERACTIVE WHEEL ENCODER TEST (MANUAL WHEEL ROTATION)")
    print("=" * 75)
    print(" Spin the wheels BY HAND to test pulse detection.")
    print(" Standard 20-slot optical disc = 20 ticks per full revolution.")
    print("-" * 75)
    print("  Time    | Left Ticks  | Left Revs  | Right Ticks | Right Revs | Live Status")
    print("-" * 75)
    
    send_cmd(ser, "\nRESET_ENC")
    ser.reset_input_buffer()
    
    start_time = time.time()
    last_ping = time.time()
    last_print = 0
    prev_l, prev_r = 0, 0
    
    try:
        while time.time() - start_time < duration:
            now = time.time()
            if now - last_ping > 0.2:
                ser.write(b'PING\n')
                ser.flush()
                last_ping = now
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if not line:
                continue
            if '{"kind":"sample"' in line:
                try:
                    d = json.loads(line[line.find('{'):])
                    enc = d.get('enc', [0, 0])
                    l_ticks, r_ticks = enc[0], enc[1]
                    l_revs = l_ticks / ticks_per_rev
                    r_revs = r_ticks / ticks_per_rev
                    
                    status = []
                    if l_ticks > prev_l:
                        status.append(f"LEFT +{l_ticks - prev_l}")
                    if r_ticks > prev_r:
                        status.append(f"RIGHT +{r_ticks - prev_r}")
                    st_str = " | ".join(status) if status else "waiting..."
                    prev_l, prev_r = l_ticks, r_ticks
                    
                    if now - last_print >= 0.25:
                        elapsed = now - start_time
                        print(f"  [+{elapsed:4.1f}s] |  {l_ticks:10d} |  {l_revs:8.2f}  |  {r_ticks:10d} |  {r_revs:9.2f}  | {st_str}")
                        last_print = now
                except Exception:
                    pass
    except KeyboardInterrupt:
        pass
    print("-" * 75)
    print(f"Final Count: Left = {prev_l} ticks ({prev_l/ticks_per_rev:.2f} revs) | Right = {prev_r} ticks ({prev_r/ticks_per_rev:.2f} revs)")
    print("[✓] Interactive test complete.\n")


def run_motor_encoder_benchmark(ser, duty=1.0, burst_ms=2000, ticks_per_rev=20.0):
    print("\n" + "=" * 75)
    print("      AUTOMATED MOTOR + ENCODER CLOSED-LOOP BENCHMARK")
    print("=" * 75)
    print(" [!] Make sure robot wheels are ELEVATED off the ground!")
    print("-" * 75)
    
    for side, name in [('L', 'LEFT MOTOR (OUT1/2)'), ('R', 'RIGHT MOTOR (OUT3/4)')]:
        print(f"\n[+] Testing {name} at {duty*100:.0f}% duty for {burst_ms/1000:.1f}s...")
        send_cmd(ser, "\nRESET_ENC")
        ser.reset_input_buffer()
        time.sleep(0.1)
        send_cmd(ser, "INFO")
        time.sleep(0.05)
        send_cmd(ser, "ARM")
        time.sleep(0.05)
        send_cmd(ser, f"MOTOR {side} {duty:.3f} {burst_ms}")
        
        t0 = time.time()
        end_time = t0 + (burst_ms / 1000.0) + 0.3
        next_ping = t0 + 0.2
        max_l, max_r = 0, 0
        
        while time.time() < end_time:
            now = time.time()
            if now >= next_ping:
                ser.write(b'PING\n')
                ser.flush()
                next_ping = now + 0.2
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if 'sample' in line:
                try:
                    d = json.loads(line[line.find('{'):])
                    enc = d.get('enc', [0, 0])
                    max_l = max(max_l, enc[0])
                    max_r = max(max_r, enc[1])
                    elapsed = now - t0
                    sys.stdout.write(f"\r    [T+{elapsed:3.1f}s] Ticks: L={enc[0]:<4d} R={enc[1]:<4d} (Active: {d.get('active')})")
                    sys.stdout.flush()
                except Exception:
                    pass
        print("")
        measured_ticks = max_l if side == 'L' else max_r
        revs = measured_ticks / ticks_per_rev
        rpm = (revs / (burst_ms / 1000.0)) * 60.0
        print(f"    --> Result: {measured_ticks} ticks ({revs:.2f} revolutions) => Measured Speed: ~{rpm:.1f} RPM")
        if measured_ticks > 5:
            print(f"    [✓] {name} ENCODER PASSED")
        else:
            print(f"    [!] {name} low ticks detected; check encoder optical alignment or wheel spinning.")
        time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description="Test Robot Wheel Encoders")
    parser.add_argument("--port", default="/dev/ttyUSB0")
    parser.add_argument("--auto", action="store_true", help="Run automated motor burst encoder benchmark")
    parser.add_argument("--seconds", type=float, default=15.0, help="Interactive monitor duration")
    args = parser.parse_args()

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = 115200
    ser.timeout = 0.2
    ser.dtr = False
    ser.rts = False
    try:
        ser.open()
        time.sleep(0.4)
    except Exception as e:
        print(f"Error opening {args.port}: {e}")
        sys.exit(1)

    try:
        if args.auto:
            run_motor_encoder_benchmark(ser)
        else:
            run_interactive_monitor(ser, duration=args.seconds)
    finally:
        send_cmd(ser, "\nSTOP")
        ser.close()


if __name__ == "__main__":
    main()
