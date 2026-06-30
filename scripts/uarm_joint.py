#!/usr/bin/env python3
"""
uarm_joint.py — calibrated JOINT-SPACE control wrapper for uArm Metal on RAW firmware v2.

Builds on firmware_src/uarm_raw v2 (slew-limited). Adds:
  - per-joint SAFE pulse-width envelopes (from CALIBRATION_LOG / characterization),
  - us<->ADC interpolation from calibration/*.json,
  - closed-loop settle + verify for base/shoulder/elbow (servos 0,1,2),
  - open-loop guardrails for the wrist (servo 3: no feedback, tube+cable → tiny moves only),
  - detach/e-stop, pump, normalized fraction moves, and full logging.

SAFETY: never exceeds SAFE_US per joint; requires barrel power (else ADC reads 0 -> refuse verify).
This module writes only slew-limited targets; the firmware ramps. It never issues a fast jump except
the unavoidable one-time Servo-lib attach snap to ~1500us (call center_pose() with the arm supported).
"""
import serial, time, os, json, glob, datetime

PORT = "/dev/cu.usbserial-AI04K0FK"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL_DIR = os.path.join(BASE, "calibration")
LOG_DIR = os.path.join(BASE, "logs")

JOINT_NAME = {0: "rot", 1: "left", 2: "right", 3: "hand"}
# Conservative safe pulse envelopes (us) from CALIBRATION_LOG (2026-07-03). Extend only supervised.
SAFE_US = {0: (1150, 1850), 1: (2050, 2350), 2: (1300, 1550), 3: (1470, 1530)}  # shoulder=high/clearing (re-cal 2026-07-04)
CLOSED_LOOP = {0, 1, 2}          # joints with usable ADC feedback
OPEN_LOOP = {3}                  # wrist: no feedback
CENTER_US = 1500


class UArmJoint:
    def __init__(self, port=PORT, dry_run=False, verbose=True):
        self.port, self.dry_run, self.verbose = port, dry_run, verbose
        self.ser = None
        self.cal = {}            # joint -> sorted list of (us, adc)
        self._load_cal()
        os.makedirs(LOG_DIR, exist_ok=True)
        self._fh = open(os.path.join(LOG_DIR, f"uarm_joint_{datetime.datetime.now():%Y%m%d_%H%M%S}.log"), "a")

    # ---- calibration ----
    def _load_cal(self):
        for path in glob.glob(os.path.join(CAL_DIR, "servo*_cal.json")):
            d = json.load(open(path))
            pairs = sorted((u, a) for u, a in d.get("pairs", []) if a is not None)
            if pairs:
                self.cal[d["servo"]] = pairs

    def us_to_adc(self, joint, us):
        pairs = self.cal.get(joint)
        if not pairs:
            return None
        if us <= pairs[0][0]:
            return pairs[0][1]
        if us >= pairs[-1][0]:
            return pairs[-1][1]
        for (u0, a0), (u1, a1) in zip(pairs, pairs[1:]):
            if u0 <= us <= u1:
                t = (us - u0) / (u1 - u0) if u1 != u0 else 0
                return a0 + t * (a1 - a0)
        return None

    # ---- logging ----
    def _log(self, m):
        line = f"[{datetime.datetime.now():%H:%M:%S}] {m}"
        if self.verbose:
            print(line)
        self._fh.write(line + "\n"); self._fh.flush()

    # ---- connection ----
    def connect(self):
        self._log(f"connect {self.port} (dry_run={self.dry_run})")
        if self.dry_run:
            return self
        self.ser = serial.Serial(self.port, 115200, timeout=0.4)
        time.sleep(2.0)
        self._log("boot: " + self.ser.read(200).decode(errors="replace").strip())
        return self

    def disconnect(self):
        if self.ser:
            self.ser.close()
        self._log("disconnected")

    def __enter__(self):
        return self.connect()

    def __exit__(self, *a):
        try:
            self.detach_all()
        finally:
            self.disconnect()

    # ---- low level ----
    def _line(self, cmd, wait=0.12):
        self._log(f"TX {cmd}")
        if self.dry_run:
            return ""
        self.ser.write((cmd + "\n").encode()); self.ser.flush(); time.sleep(wait)
        r = self.ser.read(400).decode(errors="replace").strip()
        if r:
            self._log(f"RX {r}")
        return r

    def read_state(self):
        r = self._line("R")
        adc, cur = {}, [None] * 4
        for tok in r.split():
            if tok.startswith("cur="):
                try: cur = [int(x) for x in tok[4:].split(",") if x]
                except: pass
            elif "=" in tok:
                k, v = tok.split("=", 1)
                if v.lstrip("-").isdigit():
                    adc[k] = int(v)
        return adc, cur

    def barrel_powered(self):
        adc, _ = self.read_state()
        return not all(v == 0 for v in adc.values()) if adc else False

    # ---- motion ----
    def move_joint(self, joint, us, settle_timeout=8.0, verify=True):
        lo, hi = SAFE_US[joint]
        us = int(max(lo, min(hi, us)))
        self._log(f"move_joint {joint}({JOINT_NAME[joint]}) -> {us}us (safe [{lo},{hi}])")
        self._line(f"W {joint} {us}")
        if self.dry_run:
            return us, None
        # wait for ramp to finish (cur==us)
        t0 = time.time(); final_adc = None
        while time.time() - t0 < settle_timeout:
            adc, cur = self.read_state()
            c = cur[joint] if joint < len(cur) else None
            final_adc = adc.get(JOINT_NAME[joint])
            if c is not None and abs(c - us) <= 2:
                break
            time.sleep(0.12)
        if verify and joint in CLOSED_LOOP:
            exp = self.us_to_adc(joint, us)
            if exp is not None and final_adc is not None and abs(final_adc - exp) > 40:
                self._log(f"  !! verify WARN joint {joint}: adc {final_adc} vs expected ~{exp:.0f} "
                          f"(>40) — possible stall/backlash/obstruction")
        return us, final_adc

    def move_fraction(self, joint, frac, **kw):
        lo, hi = SAFE_US[joint]
        return self.move_joint(joint, lo + max(0.0, min(1.0, frac)) * (hi - lo), **kw)

    def center_pose(self, joints=(0, 1, 2), require_support=True):
        """Attach the given joints toward center. First attach snaps to ~1500us — SUPPORT THE ARM."""
        if require_support:
            self._log("center_pose: SUPPORT THE ARM — first attach may snap to center.")
        for j in joints:
            self.move_joint(j, CENTER_US)
            time.sleep(0.3)

    # ---- vacuum ----
    def pump(self, on):
        return self._line(f"V {1 if on else 0}")

    # ---- safety ----
    def detach(self, joint):
        return self._line(f"D {joint}")

    def detach_all(self):
        return self._line("D")

    stop = detach_all


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="calibrated joint control smoke test")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--demo", action="store_true", help="requires barrel power + supervision")
    a = ap.parse_args()
    arm = UArmJoint(dry_run=a.dry_run).connect()
    try:
        print("loaded calibration for joints:", sorted(arm.cal.keys()))
        for j in (0, 1, 2, 3):
            print(f"  joint {j} ({JOINT_NAME[j]}): safe_us={SAFE_US[j]} "
                  f"us_to_adc(center)={arm.us_to_adc(j, 1500)}")
        if not a.dry_run:
            print("barrel powered:", arm.barrel_powered())
        if a.demo and not a.dry_run and arm.barrel_powered():
            arm.center_pose((0, 1, 2))
            arm.move_fraction(0, 0.6); arm.move_fraction(0, 0.4)
    finally:
        arm.__exit__()
