#!/usr/bin/env python3
"""
closed_loop.py — feedback position control for uArm Metal (raw firmware v2).

move_to_adc(joint, target): estimate pulse from the calibration map, command it (slew-limited),
read live ADC, and proportional-correct the pulse on the residual error until within tolerance or
max iterations. Bounds pulse to the safe envelope; aborts on stall (ADC not converging).

Demo hits target positions repeatedly on the two clean joints (0 base, 1 shoulder) and reports how
close it lands each time = closed-loop repeatability (better than open-loop us).

First attach snaps once to ~1500us -> SUPPORT THE ARM during the 6 flashes.
Usage: python closed_loop.py --demo
"""
import serial, time, argparse, os, json, glob, statistics, datetime

PORT = "/dev/cu.usbserial-AI04K0FK"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL_DIR = os.path.join(BASE, "calibration"); LOG_DIR = os.path.join(BASE, "logs")
NAME = {0: "rot", 1: "left", 2: "right", 3: "hand"}
SAFE_US = {0: (1150, 1850), 1: (2050, 2350), 2: (1300, 1550)}  # shoulder = high/clearing region (re-cal 2026-07-04)


def _interp(pairs, x, xi=0, yi=1):
    """Piecewise-linear with LINEAR EXTRAPOLATION beyond the ends (using the end segment slope).
    Clamping here was a bug: real working poses fall outside the narrow calibrated band."""
    pts = sorted(pairs, key=lambda p: p[xi])
    if len(pts) == 1:
        return pts[0][yi]
    if x <= pts[0][xi]:
        a, b = pts[0], pts[1]
    elif x >= pts[-1][xi]:
        a, b = pts[-2], pts[-1]
    else:
        a, b = pts[0], pts[1]
        for p, q in zip(pts, pts[1:]):
            if p[xi] <= x <= q[xi]:
                a, b = p, q
                break
    if b[xi] == a[xi]:
        return a[yi]
    t = (x - a[xi]) / (b[xi] - a[xi])
    return a[yi] + t * (b[yi] - a[yi])


class CLController:
    def __init__(self, port=PORT, verbose=True):
        self.port, self.verbose = port, verbose
        self.ser = None
        self.cal = {}          # joint -> pairs [(us,adc)]
        for p in glob.glob(os.path.join(CAL_DIR, "servo*_cal.json")):
            d = json.load(open(p))
            pr = [(u, a) for u, a in d.get("pairs", []) if a is not None]
            if pr: self.cal[d["servo"]] = pr
        os.makedirs(LOG_DIR, exist_ok=True)
        self.fh = open(os.path.join(LOG_DIR, f"closed_loop_{datetime.datetime.now():%Y%m%d_%H%M%S}.log"), "a")

    def log(self, m):
        line = f"[{datetime.datetime.now():%H:%M:%S}] {m}"
        if self.verbose: print(line)
        self.fh.write(line + "\n"); self.fh.flush()

    def adc_range(self, joint):
        pr = self.cal[joint]; a = [p[1] for p in pr]; return min(a), max(a)

    def us_for_adc(self, joint, adc):
        return _interp(self.cal[joint], adc, xi=1, yi=0)   # invert map: adc -> us

    def adc_for_us(self, joint, us):
        return _interp(self.cal[joint], us, xi=0, yi=1)

    # ---- serial ----
    def connect(self):
        self.ser = serial.Serial(self.port, 115200, timeout=0.4); time.sleep(2.0); self.ser.read(4096)
        return self

    def _rd(self):
        self.ser.reset_input_buffer(); self.ser.write(b"R\n"); self.ser.flush(); time.sleep(0.1)
        line = self.ser.read(300).decode(errors="replace").strip()
        adc, cur = {}, [None] * 4
        for t in line.split():
            if t.startswith("cur="):
                try: cur = [int(x) for x in t[4:].split(",") if x]
                except: pass
            elif "=" in t:
                k, v = t.split("=", 1)
                if v.lstrip("-").isdigit(): adc[k] = int(v)
        return adc, cur

    def _W(self, j, us):
        self.ser.write(f"W {j} {int(us)}\n".encode()); self.ser.flush(); time.sleep(0.1); self.ser.read(120)

    def _settle(self, j, us_target, timeout=8):
        t0 = time.time()
        while time.time() - t0 < timeout:
            adc, cur = self._rd()
            if cur[j] is not None and abs(cur[j] - us_target) <= 2:
                time.sleep(0.3); return self._rd()[0].get(NAME[j])
            time.sleep(0.12)
        return self._rd()[0].get(NAME[j])

    def flashes(self, n=6):
        for _ in range(n):
            self.ser.write(b"Z\n"); self.ser.flush(); time.sleep(0.12); self.ser.read(60); time.sleep(0.18)

    def detach_all(self):
        self.ser.write(b"D\n"); self.ser.flush(); time.sleep(0.2); self.ser.read(120)

    # ---- closed loop ----
    def move_to_adc(self, joint, target_adc, tol=2, max_iter=8):
        lo_a, hi_a = self.adc_range(joint)
        target_adc = max(lo_a, min(hi_a, target_adc))
        lo_u, hi_u = SAFE_US[joint]
        us = max(lo_u, min(hi_u, self.us_for_adc(joint, target_adc)))
        # slope for proportional gain (ADC per us)
        slope = (hi_a - lo_a) / (hi_u - lo_u) if hi_u != lo_u else 0.2
        self._W(joint, us); adc = self._settle(joint, us)
        prev_err = None
        for i in range(max_iter):
            err = target_adc - (adc if adc is not None else target_adc)
            self.log(f"  {NAME[joint]} iter{i}: target={target_adc} adc={adc} err={err:+.0f} us={us:.0f}")
            if abs(err) <= tol:
                break
            if prev_err is not None and abs(err) >= abs(prev_err) - 0.5:
                # not improving -> likely backlash floor / resolution limit; stop
                self.log(f"  {NAME[joint]} not improving (resolution/backlash floor) — stop")
                break
            dus = 0.7 * err / slope if slope else 0
            us = max(lo_u, min(hi_u, us + dus))
            self._W(joint, us); adc = self._settle(joint, us)
            prev_err = err
        return {"joint": joint, "target": target_adc, "achieved": adc,
                "error": (target_adc - adc) if adc is not None else None, "us": round(us, 1)}


def demo():
    c = CLController().connect()
    try:
        adc0, _ = c._rd()
        if all(v == 0 for v in adc0.values()):
            c.log("ADC all zero -> barrel power OFF. abort."); return
        c.log("=== closed-loop demo. 6 flashes then SUPPORT ARM (attach base+shoulder to center) ===")
        c.flashes(6)
        c._W(0, 1500); c._W(1, 1500); time.sleep(1.5)
        results = {}
        for j in (0, 1):
            lo_a, hi_a = c.adc_range(j)
            t_hi = int(lo_a + 0.75 * (hi_a - lo_a)); t_lo = int(lo_a + 0.35 * (hi_a - lo_a))
            targets = [t_hi, t_lo, t_hi, t_lo, t_hi]     # revisit each target -> repeatability
            c.log(f"joint {j} ({NAME[j]}) targets {targets} (adc range {lo_a}..{hi_a})")
            achieved = {}
            for t in targets:
                r = c.move_to_adc(j, t, tol=2)
                c.log(f"  -> target {t}: achieved {r['achieved']} (err {r['error']}) at {r['us']}us")
                achieved.setdefault(t, []).append(r["achieved"])
            # repeatability per revisited target
            rep = {t: (round(statistics.pstdev(v), 2) if len([x for x in v if x is not None]) > 1 else None)
                   for t, v in achieved.items()}
            results[NAME[j]] = {"achieved": achieved, "repeat_std_adc": rep}
            c.log(f"joint {j} repeatability (std ADC per revisited target): {rep}")
        json.dump(results, open(os.path.join(CAL_DIR, "closed_loop_demo.json"), "w"), indent=2)
        c.log("saved calibration/closed_loop_demo.json")
    finally:
        c.log("detach all (limp) — SUPPORT ARM"); c.detach_all(); c.ser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--demo", action="store_true"); a = ap.parse_args()
    if a.demo:
        demo()
    else:
        c = CLController()
        print("loaded cal joints:", sorted(c.cal.keys()))
        for j in sorted(c.cal.keys()):
            print(f"  joint {j} ({NAME[j]}): adc_range={c.adc_range(j)} "
                  f"us_for_adc(mid)={c.us_for_adc(j, sum(c.adc_range(j))/2):.0f}")
