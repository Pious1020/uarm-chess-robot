#!/usr/bin/env python3
"""
calibrate_intrinsics.py — camera intrinsics from chessboard images (OpenCV standard workflow).

Capture >=10 photos of a printed chessboard at varied angles/positions into datasets/calib_imgs/,
then run this to produce camera matrix + distortion coeffs -> calibration/camera_intrinsics.json.
Used to undistort frames before ArUco/pose work (workspace.py, pick pose estimation).

Usage:
  python calibrate_intrinsics.py --dir datasets/calib_imgs --cols 9 --rows 6 --square-mm 25
"""
import cv2, numpy as np, argparse, glob, os, json

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(BASE, "datasets", "calib_imgs"))
    ap.add_argument("--cols", type=int, default=9, help="inner corners per row")
    ap.add_argument("--rows", type=int, default=6, help="inner corners per column")
    ap.add_argument("--square-mm", type=float, default=25.0)
    a = ap.parse_args()

    pattern = (a.cols, a.rows)
    objp = np.zeros((a.cols * a.rows, 3), np.float32)
    objp[:, :2] = np.mgrid[0:a.cols, 0:a.rows].T.reshape(-1, 2) * a.square_mm
    objpoints, imgpoints = [], []
    files = sorted(glob.glob(os.path.join(a.dir, "*.png")) + glob.glob(os.path.join(a.dir, "*.jpg")))
    if not files:
        print(f"no images in {a.dir}. Capture >=10 chessboard photos there first "
              f"(camera.py --snap).")
        return
    shape = None
    for f in files:
        img = cv2.imread(f); gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); shape = gray.shape[::-1]
        ok, corners = cv2.findChessboardCorners(gray, pattern, None)
        if ok:
            corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1),
                                       (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001))
            objpoints.append(objp); imgpoints.append(corners)
            print("found corners:", os.path.basename(f))
        else:
            print("NO corners:", os.path.basename(f))
    if len(objpoints) < 5:
        print(f"only {len(objpoints)} usable images; need >=5 (>=10 recommended)."); return
    ret, K, dist, _, _ = cv2.calibrateCamera(objpoints, imgpoints, shape, None, None)
    out = {"image_size": shape, "rms_reproj_error": float(ret),
           "camera_matrix": K.tolist(), "dist_coeffs": dist.ravel().tolist(),
           "n_images": len(objpoints), "square_mm": a.square_mm}
    outpath = os.path.join(BASE, "calibration", "camera_intrinsics.json")
    json.dump(out, open(outpath, "w"), indent=2)
    print(f"RMS reproj error: {ret:.3f}px (want < ~0.5). saved -> {outpath}")

if __name__ == "__main__":
    main()
