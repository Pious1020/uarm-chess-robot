#!/usr/bin/env python3
"""
teach_range.py — HAND-TAUGHT safe range of motion (operator-driven, servos stay LIMP).

Servos are DETACHED the whole time (no motion from us, no attach snap). Operator moves the arm by
hand through its full FEASIBLE, collision-free range while we record live ADC and track the min/max
per joint = the safe envelope. Saved to calibration/safe_range.json and used to bound future moves.

Signal: 6 short buzzer flashes = "GO, start moving through the full range." Records for --seconds,
printing the running envelope. Ctrl-C stops early and still saves.

Usage: python teach_range.py [--seconds 60]
"""
import serial, time, argparse, os, datetime, json

PORT = "/dev/cu.usbserial-AI04K0FK"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL_DIR = os.path.join(BASE, "calibration"); LOG_DIR = os.path.join(BASE, "logs")
JOINTS = {"rot": 0, "left": 1, "right": 2, "hand": 3}

def rd(ser):
    ser.reset_input_buffer(); ser.write(b"R\n"); ser.flush(); time.sleep(0.05)
    line = ser.read(300).decode(errors="replace").strip()
    adc = {}
    for t in line.split():
        if "=" in t and not t.startswith(("cur=", "tgt=", "att=")):
            k, v = t.split("=", 1)
            if v.lstrip("-").isdigit(): adc[k] = int(v)
    return adc

def flashes(ser, n=6):
    for _ in range(n):
        ser.write(b"Z\n"); ser.flush(); time.sleep(0.12); ser.read(60); time.sleep(0.18)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=60)
    a = ap.parse_args()
    os.makedirs(CAL_DIR, exist_ok=True); os.makedirs(LOG_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fh = open(os.path.join(LOG_DIR, f"teach_range_{stamp}.log"), "w")
    def log(m): print(m); fh.write(m+"\n"); fh.flush()

    ser = serial.Serial(PORT, 115200, timeout=0.4); time.sleep(2.0); ser.read(4096)
    ser.write(b"D\n"); ser.flush(); time.sleep(0.2); ser.read(120)   # ensure all limp
    adc0 = rd(ser)
    if all(v == 0 for v in adc0.values()):
        log("ADC all zero -> barrel power OFF (pots unpowered). Reconnect barrel & retry."); ser.close(); return

    lo = {k: v for k, v in adc0.items()}; hi = {k: v for k, v in adc0.items()}
    log(f"=== teach_range {stamp} | {a.seconds:.0f}s | servos LIMP, move arm by hand ===")
    log("6 flashes = GO. Move each joint slowly to BOTH extremes of what's feasible (no collisions).")
    flashes(ser, 6)
    t0 = time.time(); last_print = 0
    try:
        while time.time() - t0 < a.seconds:
            adc = rd(ser)
            for k, v in adc.items():
                if v == 0:  # ignore dropout samples
                    continue
                lo[k] = min(lo.get(k, v), v); hi[k] = max(hi.get(k, v), v)
            now = time.time() - t0
            if now - last_print >= 2.0:
                last_print = now
                env = " ".join(f"{k}[{lo.get(k)}..{hi.get(k)}]" for k in ("rot", "left", "right", "hand"))
                log(f"  t={now:4.0f}s  {env}")
            time.sleep(0.08)
    except KeyboardInterrupt:
        log("stopped early (Ctrl-C)")
    finally:
        ser.write(b"D\n"); ser.flush(); time.sleep(0.1); ser.close()

    # Build result. Closed-loop joints 0,1,2 have meaningful ADC range; hand(3) is open-loop (ignore).
    result = {"stamp": stamp, "note": "hand-taught feasible ADC envelope; servos limp",
              "joints": {}}
    for name in ("rot", "left", "right"):
        if name in lo and name in hi and hi[name] > lo[name]:
            span = hi[name] - lo[name]
            margin = max(3, int(span * 0.03))   # keep 3% inside each end for safety
            result["joints"][name] = {"servo": JOINTS[name],
                                      "adc_min": lo[name], "adc_max": hi[name],
                                      "safe_adc_min": lo[name] + margin,
                                      "safe_adc_max": hi[name] - margin,
                                      "span_adc": span}
    result["hand_open_loop_adc_seen"] = {"min": lo.get("hand"), "max": hi.get("hand")}
    json.dump(result, open(os.path.join(CAL_DIR, "safe_range.json"), "w"), indent=2)
    log("\n=== TAUGHT SAFE ENVELOPE (ADC) ===")
    for name, d in result["joints"].items():
        log(f"  {name:5s}: full [{d['adc_min']}..{d['adc_max']}] span={d['span_adc']} "
            f"-> safe [{d['safe_adc_min']}..{d['safe_adc_max']}]")
    log(f"saved -> {os.path.join(CAL_DIR, 'safe_range.json')}")

if __name__ == "__main__":
    main()
