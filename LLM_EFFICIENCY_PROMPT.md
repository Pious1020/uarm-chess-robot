# Efficiency-Optimization Prompt — uArm Chess Robot

> Give this file to a large, capable LLM. Attach the repository (or at least the files listed in
> "File map" below). Ask it to return a prioritized, concrete optimization plan. Everything it needs
> to understand the project is here.

---

## ROLE
You are a senior robotics + edge-ML + systems-optimization engineer. Your job is to make this
end-to-end system **more efficient** — lower latency, less compute/power/memory, faster end-to-end
cycle time, smaller/faster models, simpler code, and a better "what runs where" split — WITHOUT
breaking safety or reducing capability. Challenge architecture choices. Be specific and quantitative.

## THE PROJECT (what it is)
Revive a discontinued **uArm Metal** (4-axis desktop robotic arm with a vacuum suction end-effector)
to **play physical chess**: the arm moves pieces on a real board with suction, **Stockfish** picks the
moves, and **persistent memory** stores games (resumable), board calibration, and stats. (It pivoted
from an earlier LEGO-building goal; chess suits the hardware far better — flat 8×8 grid, light pieces,
square tolerance, only 2 closed-loop axes + suction needed.) Staged, safety-first. The arm is
hobby-grade: backlash, ~0.5 mm repeatability on its two good axes, suction (not a gripper), no force
feedback. Chess code lives in `chessbot/`; the LEGO code is parked. Optimize the CHESS system.

## HARDWARE
- **Arm:** uArm Metal. Controller = "uDuino" = ATmega328P (Arduino-Uno-class, 2 KB SRAM, 32 KB flash),
  FTDI FT232R USB-serial @115200. 4 servos: 0 base-rotate, 1 shoulder, 2 elbow, 3 wrist. Each servo
  has an analog potentiometer position-feedback line (A0/A1/A2/A3). Vacuum = pump + solenoid valve on
  digital pins. Feedback pots are powered from the servo/barrel supply (not USB).
  - Servo 2 (elbow) feedback is currently BROKEN (frozen ADC) — awaiting a physical repair. It and the
    wrist run open-loop. So today: 2 reliable closed-loop axes (base, shoulder) + suction.
- **Dev machine:** Mac (Apple M3 Pro). Runs development, model training/export, heavy tooling.
- **Target controller:** Raspberry Pi 3B+ (quad Cortex-A53 @1.4 GHz, **1 GB RAM** — the main compute
  bottleneck). Intended to be the always-on robot controller.
- **Smart camera:** iPhone 13 Pro (A15 Neural Engine + **LiDAR** metric depth). Used as an RGB-D
  sensor AND on-device perception unit.

## CURRENT ARCHITECTURE (hybrid)
```
iPhone 13 Pro  — ARKit LiDAR depth + RGB + on-device CoreML YOLO detection
   │ (streams tiny JSON: {label, pixel, depth_m, xyz_m} over UDP)
Raspberry Pi 3B+ / Mac — receives detections, deterministic planning + safety, serial control
   │ (raw ASCII serial @115200)
uArm Metal (custom Arduino firmware) — slew-limited servo moves + live ADC feedback + vacuum
```
Design rule: LLM/VLM/vision output NEVER drives motors directly; all motion passes deterministic
safety wrappers. Geometry-first (classical CV for calibration), models as an assist layer.

## CURRENT STATE (what works)
- Custom Arduino firmware `firmware_src/uarm_raw`: boots limp (no motion on power-up), slew-limited
  (~200 µs/s), live ADC over a tiny ASCII protocol (`R` read, `W n us` move, `D` detach, `V` vacuum),
  and a HARD per-joint pulse floor so no host bug can drive a joint into the table.
- Closed-loop position control on base+shoulder (`scripts/closed_loop.py`): hits targets within ±2 ADC.
- Vacuum works (grip + release). Joint calibration (us↔ADC maps) in `calibration/`.
- Vision: iPhone app streams detections; Mac can also receive iPhone RGB-D via Record3D. Detection =
  CoreML YOLOv8x (80 classes, 260 MB) with a YOLO-World open-vocab option (48 MB) staged.
- Chess stack `chessbot/` (Stockfish + python-chess + persistent memory + motion planner) COMPLETE + tested.

## KEY CONSTRAINTS (do not violate)
1. **Safety:** never remove or weaken the firmware pulse floors / limp-boot / slew limiting. No motion
   command may bypass the deterministic wrapper. Keep everything reversible.
2. **Pi 3B+ has 1 GB RAM** — heavy models / ROS 2 / big frameworks are impractical on it. Prefer
   offloading perception to the iPhone and keeping the Pi lean.
3. **Hobby-arm reality:** ~0.5 mm repeatability, backlash, suction-only, 2 good axes. Don't propose
   solutions that assume industrial precision.
4. Prefer classical + deterministic control for motion; ML as an assist layer.

## WHAT "EFFICIENT" MEANS HERE (optimize across these)
1. **Perception latency & throughput** — iPhone detection FPS, depth sampling, JSON stream rate/size,
   end-to-end sensor→decision latency.
2. **Compute / power / memory** — right-size the detection model (YOLOv8x@260 MB is likely overkill;
   n/s/m/l tradeoff; INT8/FP16 quantization; CoreML compute-unit selection; thermal/battery on phone;
   the 1 GB Pi budget).
3. **End-to-end cycle time** — perception → plan → pick → place, including serial/ramp time and
   closed-loop convergence iterations.
4. **Network** — UDP payload shape/frequency, whether to push vs pull, dropping redundant frames.
5. **Control-loop** — serial round-trips, ramp/slew rates, closed-loop settling (currently polls ADC),
   backlash compensation strategy for cheap accuracy gains.
6. **Code** — simplify/merge the many small Python scripts; reduce duplication; better structure.
7. **Architecture** — is the iPhone/Pi/Mac split optimal? Should perception stay fully on the phone?
   Should the Pi be skipped in favor of phone↔arm direct, or Mac-as-controller? Justify.

## FILE MAP (attach these; paths relative to the `uarm-lego-builder/` project root)
- `PROJECT_STATE.md`, `ARCHITECTURE.md`, `CONTROL_API_NOTES.md`, `CALIBRATION_LOG.md` — status + design.
- `firmware_src/uarm_raw/uarm_raw.ino` — the Arduino firmware (control protocol + safety).
- `scripts/closed_loop.py` — feedback position controller (main control logic).
- `scripts/uarm_joint.py`, `scripts/characterize_servo.py`, `scripts/teach_range.py`,
  `scripts/repeatability.py` — control + calibration utilities.
- `scripts/vision/` — `record3d_receive.py` (iPhone RGB-D on Mac), `detect_bricks.py` (OpenCV),
  `workspace.py` (homography), `pose_receiver.py` (receives phone detections), `yolo_world.py`
  (open-vocab export), `calibrate_intrinsics.py`, `camera.py`.
- `ios_app/uArmVision/uArmVision/uArmVision/` — the SwiftUI iPhone app: `ARDepthProvider.swift`
  (ARKit LiDAR + orchestration), `VisionDetector.swift` (CoreML YOLO via Vision), `Deprojector.swift`
  (pixel+depth→3D), `PoseStreamer.swift` (UDP JSON), `ContentView.swift` (UI + box overlay).
- `chessbot/` — chess brain: engine.py (Stockfish), game.py+memory.py (state+persistent memory),
  board_map.py (square->arm coords), motion_planner.py (move->actions), executor.py, play.py.

## DELIVERABLE (what to return)
1. **Top 5 highest-impact optimizations**, each with: the change, WHY it helps, expected quantified
   impact (latency/FPS/MB/mW/lines), effort (S/M/L), and any risk/tradeoff.
2. **Per-layer recommendations** (iPhone / network / Pi / firmware / control / vision / code), concrete
   and specific — include code or config snippets/diffs where useful.
3. **Model strategy:** which detection model + precision + compute units for this use case, and why;
   when to prefer YOLO-World vs a fine-tuned chess-piece model (for optional vision move-detection).
4. **Architecture verdict:** keep or change the iPhone/Pi/Mac split — with reasoning.
5. **Anything that's currently wasteful or over-built**, and what to cut.
Prioritize by impact/effort. Respect the constraints above. Be concrete, not generic.
