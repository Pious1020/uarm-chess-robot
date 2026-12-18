# uArm Chess Robot

A discontinued uArm Metal hobby arm, revived with custom firmware and closed-loop control, that moves physical chess pieces with its vacuum cup while Stockfish chooses the moves.

> The folder is named `uarm-lego-builder/` for legacy reasons. The project pivoted from LEGO assembly
> to chess on 2026-07-04: a flat 8x8 grid, light pieces, and square-sized placement tolerance suit this
> arm far better than press-fit bricks, and chess needs only the two reliable closed-loop axes (base and
> shoulder) plus suction. The arm, firmware, vacuum, vision and calibration work carried over.

## What it does

- Plays chess on a real board: Stockfish picks a move, a motion planner turns it into pick/place
  actions, and the arm executes them with the vacuum gripper.
- Handles captures (piece to a discard area), castling and en passant. Promotion asks a human to swap
  the piece.
- Persists settings, calibration, statistics and games, so a game resumes at the exact position after a
  restart.
- Runs fully without hardware through a mock executor.

## Tech stack

- Firmware: Arduino C++ for the uArm's uDuino board (ATmega328P), built and flashed with `arduino-cli`.
- Host: Python 3.13 on macOS, `pyserial` for the arm link, `python-chess` and Stockfish (Homebrew) for
  the game, OpenCV and NumPy for vision experiments.
- Optional iPhone app (`ios_app/`): Swift/SwiftUI with ARKit LiDAR depth, streaming detections over UDP.

## Hardware

uArm Metal, uDuino (ATmega328P), FTDI FT232R USB serial (`0403:6001`) at 115200 baud on macOS
(`/dev/cu.usbserial-*`). Custom "RAW v2" firmware: limp boot, slew-limited motion, live ADC position
feedback, hard servo safety floors. Base and shoulder run closed-loop to about 0.5 mm; the elbow's
feedback potentiometer is dead, so elbow and wrist run open-loop (acceptable for the small chess Z move).

## Architecture

Deterministic control and safety wrappers own all motion. Stockfish and vision are decision and
perception layers and never drive motors directly.

- `firmware_src/uarm_raw/` - RAW v2 arm firmware. `firmware_src/uarm_safe_boot/` - the stock
  UArmForArduino gCode firmware (v2.2.x) with one safety change, used for recovery. It needs the
  upstream uArm library headers, which are not in this repository.
- `scripts/` - host-side arm control: `uarm.py` (safe serial control wrapper), `closed_loop.py` (ADC feedback loop
  for base and shoulder), servo characterization, range teaching, repeatability tests, and `vision/`
  (camera, ArUco, color-blob and YOLO-World detection, pose receiver).
- `chessbot/` - the chess application: `engine.py` (Stockfish, skill 0-20), `game.py` (python-chess,
  resumable), `memory.py` (persistent state under `chessbot/memory/`), `board_map.py` (square to
  base/shoulder ADC via 4-corner bilinear map), `motion_planner.py` (move to actions), `executor.py`
  (mock and real), `calibrate.py` (jog teach pendant), `play.py` (entry point). See `chessbot/README.md`.
- `calibration/` - per-servo calibration, safe range, safe home pose and repeatability results (JSON).
- `ios_app/` - iPhone RGB-D perception app for optional automatic move detection. See `ios_app/README.md`.
- Legacy LEGO work (parked): `scripts/lego/`, `lego_models/`, `LEGO_*.md`.

## Build and run

Host environment:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pyserial python-chess opencv-python numpy
brew install stockfish
```

Watch Stockfish play itself through the mock arm (no hardware needed):

```bash
python chessbot/play.py --demo --skill 20
```

Real game, supervised and only after board calibration:

```bash
python chessbot/calibrate.py
python chessbot/play.py --real          # add --resume to continue a saved game
```

Firmware (read `SAFETY.md` and `FIRMWARE_NOTES.md` first; back up the existing flash with `avrdude`):

```bash
arduino-cli compile -b arduino:avr:uno --build-path firmware_backups/build_raw firmware_src/uarm_raw/uarm_raw.ino
arduino-cli upload  -b arduino:avr:uno -p /dev/cu.usbserial-XXXX --input-dir firmware_backups/build_raw
```

There is no pinned dependency file; the package list above comes from the imports in `chessbot/` and
`scripts/`. Vision scripts additionally use `ultralytics`, `coremltools`, `Pillow` and `record3d`.

## Status

- The chess software stack is complete and tested against the mock executor: Stockfish self-plays a
  full game through the arm logic, and persistence resumes to the exact FEN.
- Arm control (base and shoulder closed-loop, vacuum grip and release) works on hardware.
- Chess has not yet run on the real arm. Next steps are extending the servo-to-ADC maps over the board
  workspace, teaching board corners and pick heights, then a first supervised game.

## Limitations

- Hobby-class arm with backlash and limited repeatability; fine for chess squares, not for LEGO
  press-fit tolerances.
- Elbow feedback is dead, so Z is open-loop, and the parallel linkage couples Z with reach.
- Opponent moves are typed in; vision-based move detection is optional and not integrated yet.
- Scripts contain machine-specific serial ports and paths.

## Not in this repository

Third-party source clones (`repos/`), model weights (`weights/`, `models/`, the Core ML package in
`ios_app/`), firmware backups and build output (`firmware_backups/`), logs, datasets, photos and videos
are kept locally and excluded by `.gitignore`. The Xcode project under `ios_app/uArmVision/uArmVision/` is a separate nested
git repository locally and is not yet included here; only `ios_app/README.md` is tracked.

## Documentation

`HANDOFF.md` (full handoff), `PROJECT_STATE.md`, `SAFETY.md`, `DECISION_LOG.md`, `ARCHITECTURE.md`,
`CALIBRATION_LOG.md`, `FIRMWARE_NOTES.md`, `CONTROL_API_NOTES.md`, `VACUUM_SYSTEM.md`, `TEST_LOG.md`.
