#!/usr/bin/env python3
"""
pose_receiver.py — receive brick 3D poses streamed by the uArmVision iOS app (Tier 2).

The iPhone app sends newline-delimited JSON UDP datagrams:
  {"t": <unix_ms>, "bricks": [{"color","u","v","depth_m","x_m","y_m","z_m","area"}, ...]}
This is what the Pi/arm-controller consumes — no pixels, just structured 3D detections in the CAMERA
frame (metres). A camera->robot (hand-eye) transform later maps these to uArm joint targets.

Usage: python pose_receiver.py [--port 5005]
Point the iOS app at THIS machine's LAN IP + this port.
"""
import socket, json, argparse, datetime


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5005)
    ap.add_argument("--host", default="0.0.0.0")
    a = ap.parse_args()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((a.host, a.port))
    print(f"listening for uArmVision UDP on {a.host}:{a.port} … (Ctrl-C to stop)")
    buf = b""
    try:
        while True:
            data, addr = s.recvfrom(65535)
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                bricks = msg.get("bricks", [])
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                print(f"[{ts}] from {addr[0]}  {len(bricks)} brick(s):")
                for b in bricks:
                    xyz = (b.get("x_m"), b.get("y_m"), b.get("z_m"))
                    print(f"    {b.get('color','?'):6s} px=({b.get('u')},{b.get('v')}) "
                          f"depth={b.get('depth_m'):.3f}m  xyz=({xyz[0]:.3f},{xyz[1]:.3f},{xyz[2]:.3f})m")
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        s.close()


if __name__ == "__main__":
    main()
