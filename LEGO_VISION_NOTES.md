> **LEGACY / PARKED.** The project pivoted from LEGO-building to CHESS (2026-07-04, D-008). This
> document is kept for reference but is not the current direction. See PROJECT_STATE.md / HANDOFF.md /
> chessbot/.

# LEGO VISION NOTES

## Status: not started (Phase 7).

## Rig plan
iPhone 13 Pro overhead, fixed mount, good diffuse lighting, fixed tray + one baseplate, few known
bricks. Continuity Camera or wired capture into AVFoundation → OpenCV.

## Pipeline (classical first)
intrinsics (chessboard, >=10 views) → distortion coeffs → ArUco world frame → perspective transform
→ color threshold + contours → brick rectangle detect → pose (solvePnP) → map cam→robot coords.

## Detection stages (incremental)
workspace/baseplate → markers → color blobs → brick rectangles → basic classify → pose → pick from
fixed loc → pick from tray → verify placement → detect failure.

## VLM assist (later, not for motion)
Grounding DINO / SAM for open-vocab "find the red 2x4"; VLM to explain anomalies / propose recovery.

_(no calibration data yet)_

---
## Scaffolding built + self-tested (2026-07-03, no camera needed yet)
opencv 5.0.0 + numpy 2.5.0 in venv. Scripts under scripts/vision/:
- `gen_aruco.py` — generates DICT_4X4_50 markers ids 0-3 + sheet -> datasets/aruco/. DONE.
- `workspace.py` — 4-marker image->table-plane homography; pixel_to_world/world_to_pixel. Self-test PASS.
- `detect_bricks.py` — HSV color seg -> contours -> minAreaRect brick candidates (cx,cy,w,h,angle).
  Self-test PASS (red/blue/green on synthetic frame). Tune COLOR_RANGES/MIN_AREA under real lighting.
- `calibrate_intrinsics.py` — chessboard intrinsics -> calibration/camera_intrinsics.json (needs >=10 imgs).
- `camera.py` — AVFoundation capture; `--list` probes indices (grant macOS cam permission first).
Pipeline logic validated end-to-end offline. REMAINING (hardware): mount iPhone, permission, indices,
capture chessboard+ArUco, run intrinsics + homography, then table->robot hand-eye (T-008).
