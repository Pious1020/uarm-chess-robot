#!/usr/bin/env python3
"""
workspace.py — image <-> table-plane mapping from 4 ArUco markers.

Place DICT_4X4_50 markers ids 0..3 at known table (world) coordinates in mm. Detect them in an
overhead image, build a homography H (image px -> world mm), and map any pixel to table coordinates.
World frame here is the TABLE plane (mm). A separate table->robot transform (Phase 6/7 hand-eye)
will map these to uArm joint targets once we have known reference poses.

Usage:
  from workspace import Workspace
  ws = Workspace(); ok = ws.update(frame)          # detect markers, build H
  x_mm, y_mm = ws.pixel_to_world(px, py)
"""
import cv2, numpy as np

# World coordinates (mm) of each marker's CENTER on the table. EDIT to match your physical layout.
# Example: a 200x150 mm rectangle, origin at marker id0.
WORLD_MARKERS = {
    0: (0.0,   0.0),
    1: (200.0, 0.0),
    2: (200.0, 150.0),
    3: (0.0,   150.0),
}

class Workspace:
    def __init__(self, dictionary=cv2.aruco.DICT_4X4_50):
        self.dict = cv2.aruco.getPredefinedDictionary(dictionary)
        self.params = cv2.aruco.DetectorParameters()
        self.detector = cv2.aruco.ArucoDetector(self.dict, self.params)
        self.H = None            # image px -> world mm
        self.H_inv = None

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        corners, ids, _ = self.detector.detectMarkers(gray)
        centers = {}
        if ids is not None:
            for c, i in zip(corners, ids.flatten()):
                centers[int(i)] = c.reshape(4, 2).mean(axis=0)
        return centers

    def update(self, frame):
        centers = self.detect(frame)
        pts_img, pts_world = [], []
        for mid, world in WORLD_MARKERS.items():
            if mid in centers:
                pts_img.append(centers[mid]); pts_world.append(world)
        if len(pts_img) < 4:
            return False
        H, _ = cv2.findHomography(np.array(pts_img, np.float32), np.array(pts_world, np.float32))
        if H is None:
            return False
        self.H = H; self.H_inv = np.linalg.inv(H)
        return True

    def pixel_to_world(self, px, py):
        if self.H is None:
            raise RuntimeError("call update(frame) first (need 4 markers)")
        v = self.H @ np.array([px, py, 1.0])
        return float(v[0] / v[2]), float(v[1] / v[2])

    def world_to_pixel(self, x, y):
        if self.H_inv is None:
            raise RuntimeError("call update(frame) first")
        v = self.H_inv @ np.array([x, y, 1.0])
        return float(v[0] / v[2]), float(v[1] / v[2])


def _selftest():
    """Synthetic: 4 known image points -> known world -> round-trip a test pixel."""
    ws = Workspace()
    img_pts = np.array([[100, 100], [500, 100], [500, 400], [100, 400]], np.float32)
    world_pts = np.array([WORLD_MARKERS[i] for i in range(4)], np.float32)
    ws.H, _ = cv2.findHomography(img_pts, world_pts); ws.H_inv = np.linalg.inv(ws.H)
    x, y = ws.pixel_to_world(300, 250)     # center-ish
    bx, by = ws.world_to_pixel(x, y)
    print(f"pixel(300,250) -> world({x:.1f},{y:.1f})mm -> back to pixel({bx:.1f},{by:.1f})")
    assert abs(bx - 300) < 1 and abs(by - 250) < 1, "round-trip failed"
    print("workspace self-test PASS")

if __name__ == "__main__":
    _selftest()
