#!/usr/bin/env python3
"""Interactive Hardware & Firmware Diagnostic Utility for Meshmerize Robot.

Wiring Reference:
    L298N: ENA=23, IN1=18, IN2=19, IN3=21, IN4=5, ENB=22
    Line Sensors: S1=32, S2=33, S3=25, S4=26, S5=27, S6=14
    Encoders: Left=34, Right=35
    LDRs: Left=16, Right=17
    Controls: Button=13, LED=4

Usage:
    python3 src/meshmerize_firmware/tools/test_robot_circuit.py --diag
    python3 src/meshmerize_firmware/tools/test_robot_circuit.py --monitor
    python3 src/meshmerize_firmware/tools/test_robot_circuit.py --motor L --duty 0.25 --duration-ms 500
    python3 src/meshmerize_firmware/tools/test_robot_circuit.py --motor R --duty 0.25 --duration-ms 500
    python3 src/meshmerize_firmware/tools/test_robot_circuit.py --motor B --duty 0.25 --duration-ms 500
"""
import argparse
import json
import sys
import time
import serial


def send_cmd(ser, cmd: str) -> str:
    ser.write((cmd + '\n').encode('ascii'))
    ser.flush()
    time.sleep(0.05)


def run_led_test(ser):
    print("\n[+] Testing RED LED on GPIO 4...")
    for i in range(3):
        print(f"    Blink {i+1}: ON")
        send_cmd(ser, "LED 1")
        time.sleep(0.4)
        print(f"    Blink {i+1}: OFF")
        send_cmd(ser, "LED 0")
        time.sleep(0.2)
    print("[✓] LED command sequence completed.\n")


def run_diag(ser):
    print("\n[+] Querying Full GPIO Pin Diagnostics...")
    ser.reset_input_buffer()
    ser.write(b'\nDIAG\n')
    ser.flush()
    start = time.time()
    while time.time() - start < 2.0:
        line = ser.readline().decode('utf-8', errors='replace').strip()
        if 'kind' in line and 'diag' in line and 'gpio' in line:
            line = line[line.find('{'):]
            try:
                data = json.loads(line)
                gpios = data.get('gpio', {})
                print("  Pin State Summary:")
                for p in sorted(gpios.keys(), key=lambda x: int(x)):
                    info = gpios[p]
                    adc = f" (ADC={info['adc']})" if info['adc'] >= 0 else ""
                    tag = ""
                    p_num = int(p)
                    if p_num in (32, 33, 25, 26, 27, 14):
                        idx = [32, 33, 25, 26, 27, 14].index(p_num) + 1
                        tag = f" [Line Sensor S{idx}]"
                    elif p_num == 34:
                        tag = " [Left Encoder]"
                    elif p_num == 35:
                        tag = " [Right Encoder]"
                    elif p_num == 16:
                        tag = " [Left LDR]"
                    elif p_num == 17:
                        tag = " [Right LDR]"
                    elif p_num == 23:
                        tag = " [L298N ENA (Left PWM)]"
                    elif p_num == 22:
                        tag = " [L298N ENB (Right PWM)]"
                    elif p_num == 18:
                        tag = " [L298N IN1]"
                    elif p_num == 19:
                        tag = " [L298N IN2]"
                    elif p_num == 21:
                        tag = " [L298N IN3]"
                    elif p_num == 5:
                        tag = " [L298N IN4]"
                    elif p_num == 13:
                        tag = " [Push Button (Unconnected)]"
                    elif p_num == 4:
                        tag = " [Status LED (Unconnected)]"
                    print(f"    GPIO {p:>2}: Digital={info['d']}{adc:<12}{tag}")
                break
            except json.JSONDecodeError:
                pass


def run_monitor(ser, duration=15):
    print("\n" + "=" * 80)
    print(" MESHMERIZE ROBOT LIVE SENSOR, LDR & ENCODER MONITOR")
    print(" (Press Ctrl+C to stop)")
    print("=" * 80)
    print("  S1(32) S2(33) S3(25) S4(26) S5(27) S6(14) | LDR(16,17) | ENC(L,R)    | MOTORS")
    print("-" * 80)
    
    start_time = time.time()
    last_ping = time.time()
    try:
        while time.time() - start_time < duration:
            if time.time() - last_ping > 0.2:
                send_cmd(ser, "PING")
                last_ping = time.time()
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if not line:
                continue
            if '{"kind":"sample"' in line:
                line = line[line.find('{"kind":"sample"'):]
                try:
                    data = json.loads(line)
                    raw = data.get('adc_raw') or [0]*6
                    ldr = data.get('ldr') or [-1, -1]
                    enc = data.get('enc') or [0, 0]
                    lduty = data.get('left_duty', 0.0)
                    rduty = data.get('right_duty', 0.0)
                    
                    s_str = " ".join(f"{v:6d}" for v in raw)
                    ldr_str = f"L:{ldr[0]} R:{ldr[1]}"
                    enc_str = f"L:{enc[0]:<4d} R:{enc[1]:<4d}"
                    mot_str = f"L:{lduty:+.2f} R:{rduty:+.2f}"
                    sys.stdout.write(f"\r {s_str} | {ldr_str:<10s} | {enc_str:<11s} | {mot_str}")
                    sys.stdout.flush()
                except json.JSONDecodeError:
                    pass
    except KeyboardInterrupt:
        pass
    print("\n\n[✓] Monitor ended.")


def run_motor(ser, motor: str, duty: float, duration_ms: int):
    print(f"\n[!] REQUESTING MOTOR TEST: Side={motor}, Duty={duty:.2f}, Duration={duration_ms}ms")
    print("    [SAFETY WARNING] Ensure robot wheels are ELEVATED off the ground!")
    ser.reset_input_buffer()
    send_cmd(ser, "\nINFO")
    time.sleep(0.05)
    send_cmd(ser, "ARM")
    time.sleep(0.05)
    send_cmd(ser, f"MOTOR {motor} {duty:.3f} {duration_ms}")
    
    start = time.time()
    next_ping = time.time() + 0.2
    duration_s = duration_ms / 1000.0
    end_time = start + duration_s + 0.2
    burst_started = False
    
    while time.time() < end_time:
        now = time.time()
        if now >= next_ping:
            ser.write(b'PING\n')
            ser.flush()
            next_ping = now + 0.2
        line = ser.readline().decode('utf-8', errors='replace').strip()
        if not line:
            continue
        if 'bounded motor burst' in line and not burst_started:
            burst_started = True
            print("    --> Motor burst confirmed by firmware.")
        elif 'sample' in line:
            try:
                line_data = json.loads(line[line.find('{'):])
                if line_data.get('active'):
                    burst_started = True
                enc = line_data.get('enc', [0, 0])
                ld = line_data.get('left_duty', 0)
                rd = line_data.get('right_duty', 0)
                elapsed = now - start
                sys.stdout.write(f"\r    [T+{elapsed:4.1f}s] Active: {line_data.get('active')} | Duty: L={ld:+.2f} R={rd:+.2f} | Encoders: L={enc[0]} R={enc[1]}  ")
                sys.stdout.flush()
            except Exception:
                pass
    print("\n[✓] Motor run duration completed.")


def main():
    parser = argparse.ArgumentParser(description="Test Meshmerize Robot Hardware & Circuit")
    parser.add_argument("--port", default="/dev/ttyUSB0", help="Serial port (default: /dev/ttyUSB0)")
    parser.add_argument("--monitor", action="store_true", help="Monitor sensor, LDR and encoder telemetry")
    parser.add_argument("--seconds", type=float, default=15.0, help="Monitoring duration in seconds")
    parser.add_argument("--led", action="store_true", help="Test LED on GPIO 4")
    parser.add_argument("--diag", action="store_true", help="Read full GPIO diagnostics")
    parser.add_argument("--reset-enc", action="store_true", help="Reset encoder tick counts to 0")
    parser.add_argument("--motor", choices=["L", "R", "B"], help="Run motor burst (L, R, or B)")
    parser.add_argument("--duty", type=float, default=0.25, help="Motor duty cycle (0.0 - 0.5)")
    parser.add_argument("--duration-ms", type=int, default=1000, help="Motor duration in ms")

    args = parser.parse_args()

    try:
        ser = serial.Serial()
        ser.port = args.port
        ser.baudrate = 115200
        ser.timeout = 0.2
        ser.dtr = False
        ser.rts = False
        ser.open()
        time.sleep(0.6)
    except Exception as e:
        print(f"Error opening {args.port}: {e}")
        sys.exit(1)

    try:
        if args.reset_enc:
            send_cmd(ser, "RESET_ENC")
            print("[✓] Sent RESET_ENC.")
        elif args.led:
            run_led_test(ser)
        elif args.diag:
            run_diag(ser)
        elif args.motor:
            run_motor(ser, args.motor, args.duty, args.duration_ms)
        elif args.monitor:
            run_monitor(ser, args.seconds)
        else:
            # Default quick check
            run_diag(ser)
            run_monitor(ser, 5.0)
    finally:
        send_cmd(ser, "STOP")
        ser.close()


if __name__ == "__main__":
    main()
