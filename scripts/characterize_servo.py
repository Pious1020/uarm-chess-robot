#!/usr/bin/env python3
"""
characterize_servo.py — SLEW-AWARE safe per-joint characterization for RAW firmware v2.

For one servo: attach gently (fw snaps once to center then our moves ramp), then explore pulse width
OUTWARD from center in small steps, waiting for each ramp to FINISH (cur==tgt) before reading live
ADC. Detects travel limits (ADC stops responding) and stops that direction. Returns to center and
detaches. Produces a us<->ADC map + linear fit, saved to calibration/.

Usage:
  python characterize_servo.py --servo 0 --center 1500 --span 350 --step 50 [--settle-window 40..1000]
Servos: 0 rot/base, 1 left/shoulder, 2 right/elbow, 3 hand/wrist(TUBE+cable: keep span small!).
"""
import serial, time, argparse, os, datetime, json

PORT = "/dev/cu.usbserial-AI04K0FK"
ADC_KEY = {0: "rot", 1: "left", 2: "right", 3: "hand"}
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE, "logs")
CAL_DIR = os.path.join(BASE, "calibration")


def read_R(ser):
    ser.reset_input_buffer(); ser.write(b"R\n"); ser.flush(); time.sleep(0.12)
    line = ser.read(300).decode(errors="replace").strip()
    adc, cur = {}, [None]*4
    for tok in line.split():
        if tok.startswith("cur="):
            try: cur = [int(x) for x in tok[4:].split(",") if x]
            except: pass
        elif "=" in tok:
            k, v = tok.split("=", 1)
            if v.lstrip("-").isdigit(): adc[k] = int(v)
    return adc, cur, line


def W(ser, n, us):
    ser.write(f"W {n} {us}\n".encode()); ser.flush(); time.sleep(0.1); ser.read(200)


def wait_settle(ser, n, target, timeout=8.0):
    """Wait until servo n's cur reaches target (ramp done) or timeout. Returns final adc for n."""
    key = ADC_KEY[n]
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        adc, cur, _ = read_R(ser)
        c = cur[n] if n < len(cur) else None
        if c is not None and abs(c - target) <= 2:
            time.sleep(0.2)
            adc, cur, _ = read_R(ser)
            return adc.get(key)
        last = adc.get(key)
        time.sleep(0.15)
    return last


def explore(ser, n, center, outward_targets, step_dir_name, log, adc_stall_thresh=2, stall_limit=3):
    key = ADC_KEY[n]
    pairs = []
    stall = 0
    prev = None
    for us in outward_targets:
        W(ser, n, us)
        a = wait_settle(ser, n, us)
        pairs.append((us, a))
        log(f"  [{step_dir_name}] us={us:4d} -> {key}={a}")
        if a is not None and prev is not None:
            if abs(a - prev) <= adc_stall_thresh:
                stall += 1
            else:
                stall = 0
            if stall >= stall_limit:
                log(f"  [limit] {key} stopped responding near us={us} ({step_dir_name}) -> travel limit")
                break
        prev = a
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--servo", type=int, required=True, choices=[0, 1, 2, 3])
    ap.add_argument("--center", type=int, default=1500)
    ap.add_argument("--span", type=int, default=350, help="max us to explore each side of center")
    ap.add_argument("--step", type=int, default=50)
    ap.add_argument("--lead", type=float, default=0, help="seconds of beep countdown before first attach (support the arm!)")
    args = ap.parse_args()
    n, key = args.servo, ADC_KEY[args.servo]
    os.makedirs(LOG_DIR, exist_ok=True); os.makedirs(CAL_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    logpath = os.path.join(LOG_DIR, f"characterize_servo{n}_{stamp}.log")
    fh = open(logpath, "w")
    def log(m): print(m); fh.write(m+"\n"); fh.flush()

    ser = serial.Serial(PORT, 115200, timeout=0.4)
    time.sleep(2.0); ser.read(4096)
    adc0, cur0, raw0 = read_R(ser)
    log(f"=== servo {n} ({key}) characterize @ {stamp} ===")
    log(f"baseline: {raw0}")
    if all(v == 0 for v in adc0.values()):
        log("!! all ADC zero -> barrel power OFF. abort."); ser.close(); return

    try:
        if args.lead > 0:
            log(f"LEAD-IN {args.lead:.0f}s: SUPPORT THE ARM. Attaching servo {n} ({key}) — may swing to center.")
            t_end = time.time() + args.lead
            while time.time() < t_end:
                ser.write(b"Z\n"); ser.flush(); time.sleep(0.15); ser.read(100)
                time.sleep(0.85)
        log(f"gentle attach -> center {args.center} (ONE snap to ~1500 then ramps; watch)")
        W(ser, n, args.center)
        a_center = wait_settle(ser, n, args.center, timeout=10)
        log(f"  center settled: {key}={a_center}")

        ups = list(range(args.center + args.step, args.center + args.span + 1, args.step))
        downs = list(range(args.center - args.step, args.center - args.span - 1, -args.step))
        log(f"explore UP to +{args.span}")
        up = explore(ser, n, args.center, ups, "up", log)
        log("return to center"); W(ser, n, args.center); wait_settle(ser, n, args.center, timeout=10)
        log(f"explore DOWN to -{args.span}")
        down = explore(ser, n, args.center, downs, "down", log)
        log("return to center"); W(ser, n, args.center); wait_settle(ser, n, args.center, timeout=10)

        pairs = sorted([(u, a) for (u, a) in ([(args.center, a_center)] + up + down) if a is not None])
        result = {"servo": n, "key": key, "center_us": args.center, "baseline": raw0, "pairs": pairs}
        if len(pairs) >= 2:
            u_lo, a_lo = pairs[0]; u_hi, a_hi = pairs[-1]
            slope = (a_hi - a_lo) / (u_hi - u_lo) if u_hi != u_lo else 0
            result.update({"us_range": [u_lo, u_hi], "adc_range": [a_lo, a_hi],
                           "slope_adc_per_us": round(slope, 4),
                           "direction": "increasing" if slope > 0 else "decreasing"})
            log(f"SUMMARY servo {n} ({key}): us[{u_lo}..{u_hi}] ADC[{a_lo}..{a_hi}] "
                f"slope={slope:.3f} ({result['direction']})")
        calpath = os.path.join(CAL_DIR, f"servo{n}_{key}_cal.json")
        json.dump(result, open(calpath, "w"), indent=2)
        log(f"saved calibration -> {calpath}")
    finally:
        log("detach (limp)"); ser.write(f"D {n}\n".encode()); ser.flush(); time.sleep(0.2); ser.read(200)
        ser.close()
    log(f"log: {logpath}")


if __name__ == "__main__":
    main()
