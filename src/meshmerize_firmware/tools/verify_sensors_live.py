#!/usr/bin/env python3
"""Live Interactive Sensor Verification Tool for Meshmerize Robot.
Streams 6-channel IR reflectance, dual LDRs, button, and encoders in real time.
"""
import serial
import time
import json
import sys

def main():
    ser = serial.Serial()
    ser.port = '/dev/ttyUSB0'
    ser.baudrate = 115200
    ser.timeout = 0.5
    ser.dtr = False
    ser.rts = False
    ser.open()
    time.sleep(0.3)
    ser.reset_input_buffer()

    print("=" * 85)
    print("  MESHMERIZE ROBOT LIVE SENSOR STREAM (Press Ctrl+C to Stop)")
    print("=" * 85)
    print("  [IR Line Sensors (0-4095)]            | [LDRs]  | [Button] | [Encoders]")
    print("   S1    S2    S3    S4    S5    S6      | L   R   | State    | Left  Right")
    print("-" * 85)

    try:
        while True:
            ser.write(b"SENSORS\n")
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if 'sensors' in line:
                try:
                    d = json.loads(line)
                    raw = d.get('raw', [0]*6)
                    ldr = d.get('ldr', [-1, -1])
                    btn = d.get('btn', -1)
                    enc = d.get('enc', [0, 0])
                    
                    s_str = " ".join(f"{int(v):5d}" for v in raw)
                    ldr_str = f"{ldr[0]:^3d} {ldr[1]:^3d}"
                    btn_str = "PRESSED " if btn == 0 else "RELEASED"
                    enc_str = f"{enc[0]:<5d} {enc[1]:<5d}"
                    
                    sys.stdout.write(f"\r  {s_str} | {ldr_str} | {btn_str} | {enc_str}  ")
                    sys.stdout.flush()
                except Exception:
                    pass
            time.sleep(0.08)
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
        print("\n\n[✓] Live sensor monitor stopped.")

if __name__ == '__main__':
    main()
