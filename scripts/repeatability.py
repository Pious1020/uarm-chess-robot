#!/usr/bin/env python3
"""
repeatability.py — measure how reliably the uArm returns to a pose (Phase 6, LEGO-feasibility gate).

Cycles the closed-loop joints (0 rot, 1 left, 2 right) between a HOME and a TEST pose N times via the
slew-limited raw firmware, reading live ADC at HOME each cycle. Reports per-joint ADC spread (std,
peak-to-peak) = repeatability. Larger spread = worse repeatability = harder LEGO placement.

First attach snaps once to ~1500us -> SUPPORT THE ARM during the beep countdown.
Usage: python repeatability.py [--cycles 5]
"""
import serial, time, argparse, os, datetime, statistics, json

PORT = "/dev/cu.usbserial-AI04K0FK"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE, "logs"); CAL_DIR = os.path.join(BASE, "calibration")
NAME = {0: "rot", 1: "left", 2: "right"}
# poses within PROVEN safe envelopes (elbow kept in reliable 1300-1550 region)
HOME = {0: 1500, 1: 1500, 2: 1450}
TEST = {0: 1650, 1: 1400, 2: 1350}
# approx ADC/us slopes from characterization (for a rough physical interpretation)
SLOPE = {0: 0.264, 1: 0.233, 2: 0.107}

def rd(ser):
    ser.reset_input_buffer(); ser.write(b"R\n"); ser.flush(); time.sleep(0.12)
    line = ser.read(300).decode(errors="replace").strip()
    adc, cur = {}, [None]*4
    for t in line.split():
        if t.startswith("cur="):
            try: cur = [int(x) for x in t[4:].split(",") if x]
            except: pass
        elif "=" in t:
            k, v = t.split("=", 1)
            if v.lstrip("-").isdigit(): adc[k] = int(v)
    return adc, cur

def move(ser, j, us): ser.write(f"W {j} {us}\n".encode()); ser.flush(); time.sleep(0.1); ser.read(120)

def settle(ser, targets, timeout=9):
    t0 = time.time()
    while time.time()-t0 < timeout:
        adc, cur = rd(ser)
        if all(cur[j] is not None and abs(cur[j]-targets[j]) <= 2 for j in targets):
            time.sleep(0.4); return rd(ser)[0]
        time.sleep(0.15)
    return rd(ser)[0]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cycles", type=int, default=5)
    ap.add_argument("--lead", type=float, default=6); a = ap.parse_args()
    os.makedirs(LOG_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fh = open(os.path.join(LOG_DIR, f"repeatability_{stamp}.log"), "w")
    def log(m): print(m); fh.write(m+"\n"); fh.flush()

    ser = serial.Serial(PORT, 115200, timeout=0.4); time.sleep(2.0); ser.read(4096)
    adc0, _ = rd(ser)
    if all(v == 0 for v in adc0.values()):
        log("ADC all zero -> barrel power OFF. abort."); ser.close(); return
    log(f"=== repeatability {stamp} | cycles={a.cycles} | HOME={HOME} TEST={TEST} ===")

    if a.lead > 0:
        log(f"LEAD-IN {a.lead:.0f}s: SUPPORT THE ARM (joints 0,1,2 attach, snap to ~center).")
        t_end = time.time()+a.lead
        while time.time() < t_end:
            ser.write(b"Z\n"); ser.flush(); time.sleep(0.15); ser.read(60); time.sleep(0.85)

    home_readings = {0: [], 1: [], 2: []}
    try:
        for j in (0, 1, 2): move(ser, j, HOME[j])
        settle(ser, HOME); log("at HOME (initial)")
        for c in range(1, a.cycles+1):
            for j in (0, 1, 2): move(ser, j, TEST[j])
            settle(ser, TEST)
            for j in (0, 1, 2): move(ser, j, HOME[j])
            adc = settle(ser, HOME)
            for j in (0, 1, 2): home_readings[j].append(adc.get(NAME[j]))
            log(f"cycle {c}: HOME adc = " + ", ".join(f"{NAME[j]}={adc.get(NAME[j])}" for j in (0,1,2)))
    finally:
        log("detach all (limp) — SUPPORT ARM"); ser.write(b"D\n"); ser.flush(); time.sleep(0.3); ser.read(120)
        ser.close()

    log("\n=== RESULTS (repeatability at HOME) ===")
    summary = {}
    for j in (0, 1, 2):
        vals = [v for v in home_readings[j] if v is not None]
        if len(vals) >= 2:
            sd = statistics.pstdev(vals); p2p = max(vals)-min(vals)
            us_p2p = p2p/SLOPE[j] if SLOPE[j] else float('nan')
            log(f"{NAME[j]:5s}: n={len(vals)} mean={statistics.mean(vals):.1f} std={sd:.2f}ADC "
                f"peak-to-peak={p2p}ADC (~{us_p2p:.0f}us). values={vals}")
            summary[NAME[j]] = {"mean": statistics.mean(vals), "std_adc": sd, "p2p_adc": p2p,
                                "p2p_us_est": us_p2p, "values": vals}
    json.dump({"stamp": stamp, "home": HOME, "test": TEST, "summary": summary},
              open(os.path.join(CAL_DIR, "repeatability.json"), "w"), indent=2)
    log("\nInterpretation: smaller std/p2p = better. Physical mm impact depends on link geometry;"
        " next step converts ADC->angle->mm to judge LEGO (~0.5mm) feasibility.")

if __name__ == "__main__":
    main()
