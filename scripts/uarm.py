#!/usr/bin/env python3
"""
uarm.py — deterministic safe control wrapper for uArm Metal (gCode firmware v2.2.x).

Design goals (post servo-stall incident, see SAFETY.md / L-003):
  - ALL motion goes through clamps + logging. No raw motion elsewhere.
  - Work in SERVO-ANGLE space by default (independent of Cartesian calibration).
  - Cartesian moves are GATED OFF (allow_cartesian=False) until calibration is validated.
  - "gentle engage": read each joint's current angle, then hold it there, to avoid attach-jerk.
  - dry_run mode: format + log commands without sending.
  - e-stop: stop() sends G203 and detaches servos.

Protocol (protocol.pdf): "#<seq> <CMD>\n" -> "$<seq> OK ..." / "$<seq> E<code>".
Servos: 0 bottom/base, 1 left, 2 right, 3 hand/wrist.
"""
import serial, time, datetime, os

PORT_DEFAULT = "/dev/cu.usbserial-AI04K0FK"
BAUD = 115200
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")

# Conservative servo-angle safety envelope (degrees). Real range is 0-180 but we keep away from the
# mechanical extremes where stalls happen until per-joint limits are characterized.
ANGLE_MIN, ANGLE_MAX = 20.0, 160.0
MAX_ANGLE_STEP = 15.0          # largest single servo delta the wrapper will issue
DEFAULT_SPEED = 100            # mm/min for Cartesian (kept low); angle moves are firmware-timed

SERVO_NAMES = {0: "bottom/base", 1: "left", 2: "right", 3: "hand/wrist"}


class UArmError(Exception):
    pass


class UArm:
    def __init__(self, port=PORT_DEFAULT, dry_run=False, allow_cartesian=False, verbose=True):
        self.port = port
        self.dry_run = dry_run
        self.allow_cartesian = allow_cartesian
        self.verbose = verbose
        self.ser = None
        self._seq = 0
        self._estop = False
        os.makedirs(LOG_DIR, exist_ok=True)
        self._log_path = os.path.join(
            LOG_DIR, f"uarm_control_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        self._log_fh = open(self._log_path, "a")

    # ---------- logging ----------
    def _log(self, msg):
        line = f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {msg}"
        if self.verbose:
            print(line)
        self._log_fh.write(line + "\n"); self._log_fh.flush()

    # ---------- connection ----------
    def connect(self, wait_ready=2.2):
        self._log(f"connect {self.port} @ {BAUD} (dry_run={self.dry_run})")
        if self.dry_run:
            return self
        self.ser = serial.Serial(self.port, BAUD, timeout=0.6)
        time.sleep(wait_ready)                 # boot; safe-boot fw comes up limp
        banner = self.ser.read(4096)
        self._log(f"boot banner: {banner!r}")
        ver = self._cmd("P203", expect_ok=False)
        self._log(f"software version: {ver}")
        return self

    def disconnect(self):
        if self.ser:
            self.ser.close()
        self._log("disconnected")

    def __enter__(self):
        return self.connect()

    def __exit__(self, *a):
        try:
            self.detach_servos()
        finally:
            self.disconnect()

    # ---------- low-level command ----------
    def _cmd(self, gcode, expect_ok=True, risky=False):
        """Send one gCode. risky=True means it can cause motion/actuation -> blocked by e-stop."""
        if self._estop and risky:
            raise UArmError("E-STOP engaged; motion command refused")
        self._seq += 1
        seq = self._seq
        wire = f"#{seq} {gcode}\n"
        tag = "RISKY" if risky else "query"
        self._log(f"TX[{tag}] {wire!r}")
        if self.dry_run:
            self._log("  (dry_run: not sent)")
            return "$DRYRUN OK"
        self.ser.reset_input_buffer()
        self.ser.write(wire.encode()); self.ser.flush()
        time.sleep(0.35)
        resp = self.ser.read(4096).decode(errors="replace").strip()
        self._log(f"RX {resp!r}")
        if expect_ok and (" E2" in f" {resp}" or resp.endswith("E20") or "E21" in resp or "E22" in resp):
            raise UArmError(f"firmware error for '{gcode}': {resp}")
        return resp

    # ---------- queries (safe, no motion) ----------
    def get_position(self):
        return self._cmd("P220", expect_ok=False)      # $ OK X.. Y.. Z..

    def get_angles(self):
        """Returns dict {0:b,1:l,2:r,3:h} parsed from P200 -> '$ OK B.. L.. R.. H..'."""
        r = self._cmd("P200", expect_ok=False)
        vals = {}
        for key, sid in (("B", 0), ("L", 1), ("R", 2), ("H", 3)):
            for tok in r.replace("$", " ").split():
                if tok.startswith(key) and tok[1:].replace(".", "").replace("-", "").isdigit():
                    vals[sid] = float(tok[1:]); break
        return vals

    def get_pump_status(self):
        return self._cmd("P231", expect_ok=False)      # V0 stop, V1 on, V2 grabbing

    def is_reachable(self, x, y, z):
        r = self._cmd(f"M222 X{x} Y{y} Z{z} P0", expect_ok=False)
        return r.endswith("V1")

    # ---------- motion (clamped, logged, e-stop aware) ----------
    def move_servo(self, servo, angle, _relative_of=None):
        angle = max(ANGLE_MIN, min(ANGLE_MAX, float(angle)))
        self._log(f"move_servo {servo}({SERVO_NAMES.get(servo,'?')}) -> {angle:.1f} deg")
        return self._cmd(f"G202 N{servo} V{angle:.1f}", risky=True)

    def move_servo_relative(self, servo, delta):
        cur = self.get_angles().get(servo)
        if cur is None:
            raise UArmError(f"could not read current angle for servo {servo}")
        delta = max(-MAX_ANGLE_STEP, min(MAX_ANGLE_STEP, float(delta)))
        target = cur + delta
        self._log(f"move_servo_relative {servo}: {cur:.1f} {'+' if delta>=0 else ''}{delta:.1f} -> {target:.1f}")
        return self.move_servo(servo, target)

    def gentle_engage(self):
        """Attach each servo AT its current angle to establish control with minimal motion."""
        angles = self.get_angles()
        self._log(f"gentle_engage: current angles = {angles}")
        for sid in (0, 1, 2, 3):
            a = angles.get(sid)
            if a is None:
                self._log(f"  servo {sid}: no angle read, skipping"); continue
            self.move_servo(sid, a)      # command current -> holds ~in place
            time.sleep(0.15)
        self._log("gentle_engage done (arm now holding current pose)")

    # ---------- Cartesian (GATED until calibration validated) ----------
    def move_to(self, x, y, z, speed=DEFAULT_SPEED, check_reachable=True):
        if not self.allow_cartesian:
            raise UArmError("Cartesian moves disabled (allow_cartesian=False) until calibration validated")
        if check_reachable and not self.is_reachable(x, y, z):
            raise UArmError(f"({x},{y},{z}) reported UNREACHABLE by firmware")
        self._log(f"move_to X{x} Y{y} Z{z} F{speed}")
        return self._cmd(f"G0 X{x} Y{y} Z{z} F{speed}", risky=True)

    # ---------- vacuum ----------
    def pump_on(self):
        self._log("pump_on")
        return self._cmd("M231 V1", risky=True)

    def pump_off(self):
        self._log("pump_off")
        return self._cmd("M231 V0", risky=True)

    release = pump_off

    # ---------- safety ----------
    def stop(self):
        self._estop = True
        self._log("STOP (G203 + detach)")
        try:
            self._cmd("G203", expect_ok=False)
        finally:
            self.detach_servos(force=True)

    def clear_estop(self):
        self._estop = False
        self._log("e-stop cleared")

    def detach_servos(self, force=False):
        self._log("detach all servos (limp)")
        for sid in (0, 1, 2, 3):
            # detach must work even under e-stop
            self._seq += 1
            wire = f"#{self._seq} M202 N{sid}\n"
            self._log(f"TX[detach] {wire!r}")
            if not self.dry_run:
                self.ser.write(wire.encode()); self.ser.flush(); time.sleep(0.1)
                self._log(f"RX {self.ser.read(4096).decode(errors='replace').strip()!r}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="uArm safe control smoke test")
    ap.add_argument("--port", default=PORT_DEFAULT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--action", default="status",
                    choices=["status", "engage", "detach"],
                    help="status: queries only (no motion). engage/detach: motion (needs servo power).")
    args = ap.parse_args()
    arm = UArm(port=args.port, dry_run=args.dry_run)
    arm.connect()
    try:
        print("position:", arm.get_position())
        print("angles  :", arm.get_angles())
        print("pump    :", arm.get_pump_status())
        if args.action == "engage":
            arm.gentle_engage()
        elif args.action == "detach":
            arm.detach_servos()
    finally:
        arm.disconnect()
