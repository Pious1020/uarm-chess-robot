#!/usr/bin/env python3
"""
serial_probe_readonly.py  —  uArm Metal READ-ONLY firmware/protocol probe.

SAFETY: Opening an FTDI port toggles DTR and RESETS the Uno-style uDuino. On reset the loaded
firmware runs setup(), which for some uArm firmwares ATTACHES SERVOS AND MOVES TO A HOME POSE.
Therefore this probe requires the servo POWER BARREL to be UNPLUGGED (USB still connected). With
no servo power the board boots and prints its banner but cannot move. This script NEVER sends
movement/suction/motor commands — it only listens, and optionally sends benign query strings.

Usage:
    python3 serial_probe_readonly.py --list
    python3 serial_probe_readonly.py --port /dev/cu.usbserial-AI04K0FK --servo-power-unplugged
    # optional: --send-queries   (sends only harmless status/version queries, still no motion)

Exit non-zero without --servo-power-unplugged when opening a port (hard safety gate).
"""
import argparse, sys, time, datetime, os

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")

# Baud rates to try, most-likely first (GCode firmware 115200, older sketches 9600).
BAUDS = [115200, 9600, 57600, 250000, 38400]

# ONLY benign, non-motion query strings, per the OFFICIAL uArm gCode protocol (protocol.pdf).
# Format: "#<seq> <cmd>\n"; arm replies "$<seq> OK ...". These P-codes are pure READ queries —
# they cannot cause motion or suction. We deliberately send NO G-codes and NO M2xx actuation.
SAFE_QUERIES = [
    b"\n",             # nudge — provoke any banner/prompt
    b"#1 P202\n",      # get hardware version  -> $1 OK Vx.x
    b"#2 P203\n",      # get software version  -> $2 OK Vx.x
    b"#3 P201\n",      # get device name       -> $3 OK ...
    b"#4 P205\n",      # get UID
    b"#5 P220\n",      # get current coordinates (READ-ONLY, no move)
    b"#6 P231\n",      # get pump status (READ-ONLY)
]

def log_line(fh, msg):
    line = f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {msg}"
    print(line)
    fh.write(line + "\n"); fh.flush()

def list_ports():
    try:
        from serial.tools import list_ports
    except ImportError:
        print("pyserial not installed. Run: pip install pyserial", file=sys.stderr); sys.exit(2)
    ports = list(list_ports.comports())
    if not ports:
        print("No serial ports found."); return
    for p in ports:
        vidpid = f"{p.vid:04x}:{p.pid:04x}" if p.vid is not None else "----:----"
        print(f"{p.device}\tVID:PID={vidpid}\tserial={p.serial_number}\t{p.description}")

def probe(port, send_queries, dwell):
    try:
        import serial
    except ImportError:
        print("pyserial not installed. Run: pip install pyserial", file=sys.stderr); sys.exit(2)

    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(LOG_DIR, f"serial_probe_{ts}.log")
    with open(log_path, "w") as fh:
        log_line(fh, f"READ-ONLY probe start. port={port} send_queries={send_queries}")
        log_line(fh, "Servo power confirmed UNPLUGGED by operator flag. No motion commands will be sent.")
        for baud in BAUDS:
            log_line(fh, f"--- opening {port} @ {baud} (this resets the board; listening for banner) ---")
            try:
                ser = serial.Serial(port, baud, timeout=0.5)
            except Exception as e:
                log_line(fh, f"  open FAILED: {e}")
                continue
            try:
                # Give the board time to reset+boot and emit any banner.
                time.sleep(2.0)
                got = ser.read(4096)
                if got:
                    log_line(fh, f"  boot/banner bytes ({len(got)}): {got!r}")
                else:
                    log_line(fh, "  no boot output.")
                if send_queries:
                    for q in SAFE_QUERIES:
                        ser.reset_input_buffer()
                        ser.write(q); ser.flush()
                        time.sleep(dwell)
                        resp = ser.read(4096)
                        log_line(fh, f"  query {q!r} -> {resp!r}")
                # passive listen a bit more
                time.sleep(1.0)
                extra = ser.read(4096)
                if extra:
                    log_line(fh, f"  extra passive bytes: {extra!r}")
            finally:
                ser.close()
                log_line(fh, f"  closed {port} @ {baud}")
        log_line(fh, f"Probe complete. Log: {log_path}")
    print(f"\nLog written: {log_path}")

def main():
    ap = argparse.ArgumentParser(description="uArm Metal READ-ONLY serial probe (no motion).")
    ap.add_argument("--list", action="store_true", help="list serial ports and exit")
    ap.add_argument("--port", help="serial device, e.g. /dev/cu.usbserial-AI04K0FK")
    ap.add_argument("--servo-power-unplugged", action="store_true",
                    help="REQUIRED safety ack: servo power barrel is physically unplugged")
    ap.add_argument("--send-queries", action="store_true",
                    help="also send benign info queries (still no motion). Default: passive listen only")
    ap.add_argument("--dwell", type=float, default=0.4, help="seconds to wait after each query")
    args = ap.parse_args()

    if args.list:
        list_ports(); return
    if not args.port:
        ap.error("--port required (or use --list)")
    if not args.servo_power_unplugged:
        print("REFUSING: opening the port resets the board and may move servos.\n"
              "Unplug the servo POWER BARREL (keep USB), then re-run with --servo-power-unplugged.",
              file=sys.stderr)
        sys.exit(3)
    probe(args.port, args.send_queries, args.dwell)

if __name__ == "__main__":
    main()
