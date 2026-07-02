#!/usr/bin/env python3
"""
camera.py — overhead camera helper (macOS AVFoundation / Continuity Camera / iPhone).

The dedicated iPhone 13 Pro (Continuity Camera) or FaceTime HD appear as VideoCapture indices.
NOTE: opening a camera on macOS triggers a one-time OS permission prompt — run interactively the
first time. Indices are not stable across reconnects; confirm with --list when the rig changes.

Usage:
  python camera.py --list                 # probe indices 0..3
  python camera.py --index 1 --snap out.png
  python camera.py --index 1 --preview    # q to quit
"""
import cv2, argparse, sys

def probe(max_idx=4):
    found = []
    for i in range(max_idx):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ok, frame = cap.read()
            if ok and frame is not None:
                found.append((i, frame.shape[1], frame.shape[0]))
        cap.release()
    return found

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--snap"); ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    if a.list:
        got = probe()
        print("cameras (index, w, h):", got or "none (grant camera permission / connect device)")
        return
    cap = cv2.VideoCapture(a.index)
    if not cap.isOpened():
        print(f"cannot open camera index {a.index}"); sys.exit(1)
    if a.snap:
        ok, frame = cap.read(); cap.release()
        if ok:
            cv2.imwrite(a.snap, frame); print("saved", a.snap)
        return
    if a.preview:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            cv2.imshow("uarm-cam (q quits)", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        cap.release(); cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
