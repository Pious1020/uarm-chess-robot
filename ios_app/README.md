# uArmVision — on-device iPhone RGB-D perception (Tier 2)

Turns the iPhone 13 Pro into a **smart RGB-D camera** for the uArm LEGO project. It captures RGB +
**LiDAR depth** via ARKit, detects LEGO bricks on-device, deprojects each to a **3D position (metres)
in the camera frame**, and streams the results as JSON over the network to the Pi/Mac. The controller
never touches a pixel — it just receives `{color, u, v, xyz_m}` per brick.

## Why on-device
- LiDAR gives metric depth (RealSense-class) — the hard part of pick-pose estimation, for free.
- A15 Neural Engine + Metal run detection faster than the Pi 3B+ could, at low latency, and only tiny
  JSON crosses the network. This offloads the weak Pi.

## Files
- `uArmVisionApp.swift` — SwiftUI app entry.
- `ContentView.swift` — camera preview + detection overlay + host/port field + status.
- `ARDepthProvider.swift` — ARKit LiDAR session; publishes RGB pixel buffer + depth map + intrinsics.
- `BrickDetector.swift` — simple on-device HSV color-blob detector (mirrors scripts/vision/detect_bricks.py).
- `Deprojector.swift` — pixel + depth + intrinsics -> 3D (X,Y,Z) metres.
- `PoseStreamer.swift` — sends detections as newline-delimited JSON over UDP (Network framework).

Receiver on the Pi/Mac: `scripts/vision/pose_receiver.py` (prints/uses the streamed 3D poses).

## Project layout (single source of truth)
The Xcode project lives at `uArmVision/uArmVision/uArmVision.xcodeproj`; its build sources are the
6 `.swift` files in `uArmVision/uArmVision/uArmVision/`. (Earlier duplicate copies at the top of
`ios_app/uArmVision/` were removed — edit ONLY the files under the `.xcodeproj`'s folder.)

## Build & run (Xcode — physical device required; LiDAR needs iPhone 12 Pro+)
The project is already created and the files are added. Remaining setup:
1. Open `uArmVision/uArmVision/uArmVision.xcodeproj` in Xcode.
2. Target **Info** tab → add **Privacy - Camera Usage Description** = "Detect LEGO bricks".
3. Signing & Capabilities → select your Apple ID team (free personal team works for on-device dev).
4. Connect the iPhone via USB, pick it as the run destination, ⌘R.
5. On the phone, enter the receiver host (Pi/Mac LAN IP) + port (default 5005), tap Connect.
6. On the Mac/Pi run `python scripts/vision/pose_receiver.py`; point the app at that machine's LAN IP.
7. Aim at the workspace; detected bricks stream as 3D poses.

Note: if Xcode also generated its own `ContentView.swift`/`uArmVisionApp.swift`, keep only ONE of each
(two `@main` App structs = build error).

## Object detection (CoreML YOLO via Vision) — ON by default
- `VisionDetector.swift` runs `yolov8n.mlpackage` (YOLOv8n, 80 COCO classes, exported with NMS) on the
  Neural Engine via Vision. `ARDepthProvider` uses it by default (swap to `BrickDetector()` for HSV
  colour blobs). The `color` field in the stream carries the YOLO class label until we train a brick model.
- **Add these two files to the Xcode target** (they exist on disk but must be referenced by the project):
  drag `yolov8n.mlpackage` AND `VisionDetector.swift` from the `uArmVision/` source folder into Xcode's
  Project Navigator, and in the dialog check **"Add to targets: uArmVision"**. Rebuild (⌘R).
- Regenerate/swap the model on the Mac: `yolo export model=yolov8n.pt format=coreml nms=True` (or a
  fine-tuned brick model), then replace `yolov8n.mlpackage` and keep the class name `yolov8n`.

## Notes / next
- 3D is in the CAMERA frame; a camera→robot (hand-eye) transform (Phase 7) maps it to uArm targets.
- Prototype/tune the detection thresholds fast in Python first (scripts/vision/detect_bricks.py), then
  mirror the tuned HSV ranges here.
