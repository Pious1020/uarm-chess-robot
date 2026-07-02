#!/usr/bin/env python3
"""
detect_bricks.py — classical-CV LEGO brick detection (Phase 7 baseline).

HSV color segmentation -> contours -> min-area rectangles -> brick candidates with pixel centroid,
size, and orientation. Optionally maps centroids to table mm via workspace.Workspace. VLM/open-vocab
detection is a later assistant layer; this deterministic detector is the first pass.

Run self-test (no camera): python detect_bricks.py --selftest
On a saved frame:          python detect_bricks.py --image path.png
"""
import cv2, numpy as np, argparse, os

# HSV ranges for common LEGO colors (tune under your lighting). H:0-179 in OpenCV.
COLOR_RANGES = {
    "red":    [((0, 120, 70), (10, 255, 255)), ((170, 120, 70), (179, 255, 255))],
    "blue":   [((100, 120, 60), (130, 255, 255))],
    "green":  [((40, 80, 60), (85, 255, 255))],
    "yellow": [((20, 120, 120), (35, 255, 255))],
}
MIN_AREA = 400          # px^2, filter noise (tune for camera resolution/height)

def detect(frame, min_area=MIN_AREA):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    out = []
    for color, ranges in COLOR_RANGES.items():
        mask = np.zeros(hsv.shape[:2], np.uint8)
        for lo, hi in ranges:
            mask |= cv2.inRange(hsv, np.array(lo), np.array(hi))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in cnts:
            area = cv2.contourArea(c)
            if area < min_area:
                continue
            (cx, cy), (w, h), ang = cv2.minAreaRect(c)
            out.append({"color": color, "cx": round(cx, 1), "cy": round(cy, 1),
                        "w": round(w, 1), "h": round(h, 1), "angle": round(ang, 1),
                        "area": round(area, 1)})
    return sorted(out, key=lambda d: -d["area"])

def annotate(frame, dets):
    for d in dets:
        cv2.circle(frame, (int(d["cx"]), int(d["cy"])), 4, (255, 255, 255), -1)
        cv2.putText(frame, d["color"], (int(d["cx"]) + 6, int(d["cy"])),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return frame

def _make_synthetic():
    img = np.full((400, 600, 3), 40, np.uint8)
    cv2.rectangle(img, (80, 80), (160, 140), (40, 40, 220), -1)     # red brick (BGR)
    cv2.rectangle(img, (300, 100), (420, 160), (220, 120, 40), -1)  # blue brick
    cv2.rectangle(img, (200, 250), (260, 330), (40, 200, 40), -1)   # green brick
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--save")
    a = ap.parse_args()
    frame = _make_synthetic() if a.selftest or not a.image else cv2.imread(a.image)
    if frame is None:
        print("no image"); return
    dets = detect(frame)
    print(f"detected {len(dets)} brick candidate(s):")
    for d in dets:
        print("  ", d)
    if a.selftest:
        colors = {d["color"] for d in dets}
        assert {"red", "blue", "green"} <= colors, f"self-test missing colors: got {colors}"
        print("detect_bricks self-test PASS (red, blue, green found)")
    if a.save:
        cv2.imwrite(a.save, annotate(frame, dets)); print("annotated ->", a.save)

if __name__ == "__main__":
    main()
