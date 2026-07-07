#!/usr/bin/env python3
"""
calibrate.py — teach the physical board to the arm (SUPERVISED, arm powered + moving).

A simple line-based jog teach-pendant over the RAW firmware. You jog base/shoulder/elbow with typed
commands until the suction cup hovers over a corner square, then record it. Repeat for the 4 corners
(a1,h1,a8,h8) + a discard spot, and set the travel/pick elbow heights. Saved to persistent Memory
(chessbot/memory/calibration.json), used by board_map -> play --real.

PREREQUISITE: base(0)+shoulder(1) closed-loop maps must cover the board's workspace. If squares are
outside the characterized ADC range, re-run scripts/characterize_servo.py over the board region first.
Z NOTE: lowering the elbow also shifts reach slightly (parallel linkage); keep the hover->pick drop
small and rely on square tolerance + the suction cup's compliance. Refine later with shoulder comp.

Commands:  b+20 / b-20  (base us)   s+20 / s-20 (shoulder us)   e+20 / e-20 or e=1700 (elbow us)
           r            read ADC+us       corner a1|h1|a8|h8    record base/shoulder ADC for a corner
           hover        set travel height = current elbow us    pick   set touch height = current elbow us
           discard      record discard base/shoulder ADC        detach limp    done   save & exit
"""
import sys, os, time, serial
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memory import Memory
from board_map import BoardMap

PORT = "/dev/cu.usbserial-AI04K0FK"


def read_adc(ser):
    ser.reset_input_buffer(); ser.write(b"R\n"); ser.flush(); time.sleep(0.15)
    line = ser.read(300).decode(errors="replace").strip()
    adc = {}
    for t in line.split():
        if "=" in t and not t.startswith(("cur=", "tgt=", "att=")):
            k, v = t.split("=", 1)
            if v.lstrip("-").isdigit():
                adc[k] = int(v)
    return adc, line


def W(ser, joint, us):
    ser.write(f"W {joint} {int(us)}\n".encode()); ser.flush(); time.sleep(0.1); ser.read(120)


def main():
    ser = serial.Serial(PORT, 115200, timeout=0.4); time.sleep(2.0); ser.read(4096)
    adc, _ = read_adc(ser)
    if all(v == 0 for v in adc.values()):
        print("Barrel power OFF (ADC all 0). Connect servo power and retry."); return
    print("Connected. SUPERVISED jog — keep a hand near the power. Type 'done' to save.")

    bm = BoardMap(Memory())
    us = {0: 1500, 1: 1500, 2: 1500}      # current commanded pulses
    for j in us:                          # attach in place near current (avoid a big snap)
        W(ser, j, us[j])
    JMAP = {"b": 0, "s": 1, "e": 2}

    while True:
        cmd = input("jog> ").strip()
        if not cmd:
            continue
        if cmd == "done":
            break
        if cmd == "detach":
            ser.write(b"D\n"); ser.flush(); time.sleep(0.2); ser.read(120); print("limp"); continue
        if cmd == "r":
            a, raw = read_adc(ser); print("  ", raw, "| us:", us); continue
        if cmd in ("hover", "pick"):
            key = "hover_us" if cmd == "hover" else "pick_us"
            other = bm.cal.get("pick_us" if cmd == "hover" else "hover_us", us[2])
            bm.set_z(hover_us=us[2] if cmd == "hover" else other,
                     pick_us=us[2] if cmd == "pick" else other)
            print(f"  set {key} = {us[2]}"); continue
        if cmd == "discard":
            a, _ = read_adc(ser); bm.set_discard(a["rot"], a["left"])
            print(f"  discard @ base={a['rot']} shoulder={a['left']}"); continue
        if cmd.startswith("corner "):
            name = cmd.split()[1]
            a, _ = read_adc(ser)
            try:
                bm.set_corner(name, a["rot"], a["left"])
                print(f"  {name} @ base={a['rot']} shoulder={a['left']}")
            except ValueError as e:
                print("  ", e)
            continue
        # jog: b/s/e followed by +N, -N, or =N
        j = JMAP.get(cmd[0])
        if j is None or len(cmd) < 2:
            print("  ?? unknown command"); continue
        try:
            if cmd[1] == "=":
                us[j] = int(cmd[2:])
            else:
                us[j] += int(cmd[1:])
        except ValueError:
            print("  ?? bad number"); continue
        W(ser, j, us[j])
        a, _ = read_adc(ser)
        print(f"  {['base','shoulder','elbow'][j]} us={us[j]}  adc rot={a.get('rot')} left={a.get('left')}")

    ser.write(b"D\n"); ser.flush(); time.sleep(0.2); ser.close()
    print("\nSaved calibration. is_calibrated:", BoardMap(Memory()).is_calibrated())


if __name__ == "__main__":
    main()
