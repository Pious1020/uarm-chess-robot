# HANDOFF — uArm Chess-Playing Robot

**Purpose:** hand this project to a fresh LLM/engineer with zero prior context and continue exactly
where we left off. Read top-to-bottom first. Deeper detail is in the per-topic docs (§5) and the
Storybloq project memory (`.story/`). The folder is named `uarm-lego-builder/` for legacy reasons —
**the project is now a chess-playing arm** (it pivoted from LEGO; all the arm/vision infra transferred).

_Last updated: 2026-07-06. Root: `.../SOLTECHINC/self_replicating/uarm-lego-builder/`._

---

## 1. What this project is
Make a discontinued **uArm Metal** (4-axis desktop arm with a **vacuum suction** end-effector) **play
physical chess**: the arm moves pieces on a real board with suction, **Stockfish** chooses the moves,
and **persistent memory** stores games (resumable), calibration, and stats. Chess suits this hobby-grade
arm well — flat 8×8 grid, light pieces, square tolerance, and only the **two reliable closed-loop axes
(base + shoulder) + suction** are needed (no press-fit precision, unlike the abandoned LEGO goal).

## 2. Hardware
- **Arm:** uArm Metal. Controller "uDuino" = **ATmega328P** (Uno-class, 2 KB SRAM, 32 KB flash), **FTDI
  FT232R** USB-serial. Mac port `/dev/cu.usbserial-AI04K0FK`, baud **115200**.
  - Servos: **0 base-rotate, 1 shoulder, 2 elbow, 3 wrist**. Pot feedback pins **A2=rot(0), A0=left/
    shoulder(1), A1=right/elbow(2), A3=hand/wrist(3)**. Control pins rot=D11, left=D13, right=D12,
    hand=D10. **Vacuum: PUMP_EN=D6, VALVE_EN=D5.** Buzzer=D3.
  - Feedback pots are powered by the **barrel/servo supply, NOT USB** (barrel unplugged → pots read 0,
    which is normal). **Power = two plugs:** USB (logic) + barrel (servos/pump/pots). Full stop/e-stop =
    unplug **both**.
- **Mac** (Apple M3 Pro): dev + control + engine. Python 3.13 venv at `.venv/`. Stockfish via Homebrew.
- **Raspberry Pi 3B+** (1 GB RAM): intended always-on controller (not set up yet — ticket T-010).
- **iPhone 13 Pro** (A15 + **LiDAR**): RGB-D smart camera / on-device detection (for optional auto
  move-detection — ticket T-015).

## 3. Architecture
```
opponent move (typed now; iPhone vision later) ─┐
                                                ├─> ChessGame (python-chess, PERSISTENT)
Stockfish (UCI) ────────────────────────────────┘        │
                                                          ▼   motion_planner: move -> arm actions
                                                          ▼   (pick/place, capture->discard, castle,
                                                          ▼    en passant, promotion->human swap)
                                    executor ── Mock (test) / Real -> closed-loop base+shoulder (ADC)
                                                                     + elbow open-loop Z + vacuum
                          board_map: square -> (base_adc, shoulder_adc) from 4 taught corners
```
**Safety rule:** engine/vision output NEVER drives motors directly — every motion goes through the
deterministic control wrapper + firmware safety limits.

## 4. CURRENT STATUS
### Works
- **Chess software stack (`chessbot/`) — COMPLETE + tested with the mock executor.** Stockfish
  self-plays a full game through the arm logic; games persist and **resume to the exact FEN**. All move
  types (quiet/capture/castle/en-passant/promotion) plan correctly.
- **Arm firmware** `firmware_src/uarm_raw/uarm_raw.ino` = "RAW v2": boots **limp** (no motion on
  power-up), **slew-limited** (~200 µs/s), live ADC, ASCII protocol, and a **hard per-joint pulse floor**
  `US_FLOOR={500,2050,500,600}` (shoulder ≥2050 µs so no host bug can dive it into the table).
- **Closed-loop position control** on base(0)+shoulder(1): `scripts/closed_loop.py` hits targets within
  **±2 ADC (~0.5 mm)**. **Vacuum** grip+release works (`V1`/`V0`) — great for light chess pieces.
- **Vision infra** (reused from LEGO era): iPhone app `ios_app/uArmVision` runs YOLO-World on-device +
  streams 3D detections; OpenCV geometry/ArUco/homography scripts in `scripts/vision/`.

### Broken / limited
- **Elbow (servo 2 / A1) feedback is DEAD** (frozen ADC — a wire let go during handling; ticket T-009).
  Elbow + wrist run **open-loop**. For chess that's fine: base+shoulder (closed-loop) do X-Y; the elbow
  is used **open-loop for the small Z pick/drop**. So today: 2 closed-loop axes + open-loop Z + suction.
- **Not yet run on real hardware for chess** — needs calibration (see §7 next steps).
- **Z/reach coupling:** lowering the elbow also shifts reach slightly (parallel linkage). Keep the
  hover→pick drop small; square tolerance + suction-cup compliance absorb it. Refine with shoulder
  compensation later.

## 5. Repo layout / file map
- **CHESS code — `chessbot/`** (the project now):
  - `engine.py` Stockfish (UCI) wrapper — best_move, evaluate, skill 0–20.
  - `game.py` game state (python-chess), legality, resumable records.
  - `memory.py` persistent store: `memory/settings.json`, `memory/calibration.json`, `memory/stats.json`,
    `memory/games/<id>.json`, `memory/current_game.txt`.
  - `board_map.py` square → (base_adc, shoulder_adc) via 4-corner bilinear interpolation.
  - `motion_planner.py` move → abstract action list (all special moves).
  - `executor.py` MockExecutor (no hardware) / RealExecutor (drives the arm).
  - `calibrate.py` SUPERVISED jog teach-pendant to teach corners + heights + discard on the real arm.
  - `play.py` main loop — `--demo` (engine self-play, mock), interactive, `--real`, `--resume`.
  - `README.md` chess subsystem docs.
- **Arm firmware:** `firmware_src/uarm_raw/uarm_raw.ino` (active). `uarm_safe_boot/` (limp-boot gcode
  variant). `firmware_backups/` = ORIGINAL flash+eeprom dumps (rollback).
- **Arm control (Python, `scripts/`):** `closed_loop.py` (feedback position controller — used by the
  chess RealExecutor), `characterize_servo.py` (us↔ADC mapping), `teach_range.py`, `repeatability.py`,
  `uarm_joint.py`, `serial_probe_readonly.py`, `wait_and_flash_safe.sh`.
- **Vision (`scripts/vision/`):** `pose_receiver.py`, `record3d_receive.py`, `yolo_world.py`,
  `workspace.py` (ArUco homography), `gen_aruco.py`, `calibrate_intrinsics.py`, `camera.py`,
  `detect_bricks.py` (legacy). `models/` = CoreML YOLO models. iOS app under `ios_app/uArmVision/`.
- **Calibration (`calibration/`):** `servo{0,1}_*_cal.json` (base/shoulder us↔ADC — the ones chess
  uses), `safe_range.json`, `safe_home_pose.json`, `repeatability.json`.
- **Docs:** `PROJECT_STATE.md` (start here), `SAFETY.md` (read before motion), `CONTROL_API_NOTES.md`,
  `CALIBRATION_LOG.md`, `HARDWARE_INVENTORY.md`, `FIRMWARE_NOTES.md`, `VACUUM_SYSTEM.md`,
  `USB_SERIAL_DISCOVERY.md`, `MAC_SETUP.md`, `ARCHITECTURE.md`, `DECISION_LOG.md`, `TODO.md`,
  `LIMITATIONS.md`, `LLM_EFFICIENCY_PROMPT.md`. **Legacy (LEGO, parked):** `LEGO_VISION_NOTES.md`,
  `LEGO_INSTRUCTION_PIPELINE.md`, `scripts/lego/`, `lego_models/`.

## 6. Arm control protocol (RAW v2 firmware, serial 115200)
- `R` → `R rot=<adc> left=<adc> right=<adc> hand=<adc> att=b3b2b1b0 cur=.. tgt=..` (live).
- `W <n> <us>` → attach servo n AT the commanded pulse (**NEVER center** — that dives into the table)
  and slew toward it. Clamped to US_MIN/MAX and US_FLOOR.
- `D <n>` detach one / `D` detach all (limp = soft e-stop). `V 1`/`V 0` vacuum. `Z` buzzer.
- Base us1150–1850→adc259–444; **shoulder us2050–2350→adc508–582 (the up/clearing region, NOT center)**.
- **Attach-in-place** (safety pattern): read live ADC → compute pulse from the calibration map → attach
  AT that pulse (hold current pose), never snap to center.

## 7. How to run (Mac, project root)
```bash
source .venv/bin/activate
export SSL_CERT_FILE="$(python -m certifi)"        # needed before any model download (macOS SSL fix)

# CHESS (no hardware — works now):
python chessbot/play.py --demo --skill 20          # Stockfish self-plays through the MOCK arm
python chessbot/engine.py                           # engine sanity
python chessbot/game.py                             # game + persistence

# CHESS on the real arm (SUPERVISED, powered, board cleared, calibrated):
python chessbot/calibrate.py                        # teach board corners + heights (once)
python chessbot/play.py --real                      # you type opponent moves; the arm replies w/ vacuum
python chessbot/play.py --resume                    # continue the saved game

# ARM bring-up utilities:
python scripts/closed_loop.py --demo               # closed-loop base+shoulder demo
python scripts/characterize_servo.py --servo 1 --center 2200 --span 150 --step 30

# FIRMWARE (arduino-cli):
arduino-cli compile -b arduino:avr:uno --build-path firmware_backups/build_raw firmware_src/uarm_raw/uarm_raw.ino
arduino-cli upload  -b arduino:avr:uno -p /dev/cu.usbserial-AI04K0FK --input-dir firmware_backups/build_raw
```

## 8. SAFETY (non-negotiable — see `SAFETY.md`)
Assume the arm can move when powered. Clear the board area; keep a hand near the **barrel** (e-stop).
NEVER attach a servo at center 1500 µs (dives into the table). NEVER weaken US_FLOOR / limp-boot /
slew-limiting, and never let engine/vision output bypass the wrapper. First real moves = supervised,
small, slow, watching live ADC.

## 9. Next steps (Storybloq tickets)
- **T-013 (next, supervised):** extend base/shoulder us↔ADC maps over the **board workspace**
  (`scripts/characterize_servo.py`), then `chessbot/calibrate.py` to teach the 4 corners + hover/pick
  heights + discard. Verify board_map lands the cup on each square.
- **T-014:** first real supervised game (`play.py --real`) — verify pick reliability on pieces,
  per-square placement, capture→discard, castling; tune heights + settle times.
- **T-015:** optional — auto-detect the opponent's move via the iPhone (board+piece detection) so moves
  aren't typed.
- **T-009:** repair the elbow feedback wire (nice-to-have; open-loop Z works for chess without it).
- **T-010:** move control to the Pi 3B+ for an always-on chess robot.

## 10. Gotchas / lessons (`.story/` lessons L-002..L-007, notes N-001..N-006)
- Opening the FTDI port RESETS the board (DTR) → the stock firmware auto-moved + stalled a servo → we
  run the custom limp-boot RAW firmware.
- Feedback pots need barrel power (0 readings ≠ broken calibration).
- Shoulder's working region is HIGH pulse (~2050–2350), NOT center (center = under the table).
- macOS Python model downloads fail on SSL until `SSL_CERT_FILE=$(python -m certifi)`.
- Stockfish install = `brew install stockfish` (Stockfish 18); python-chess = `pip install chess`.
- Elbow A1 feedback is dead — used open-loop for Z; fine for chess.

## 11. Where deeper context lives
- **Storybloq** (`.story/`): tickets (chess phase = T-012 done, T-013/014/015 open; arm = T-009/010),
  notes (N-006 pivot, N-001 safe range, N-002 elbow fault, N-004 vision stack), lessons, handovers,
  snapshots. Tools `mcp__storybloq__*` (start with `storybloq_status`).
- Per-topic docs in §5. Research background: `../deep-research-report-2.md`, `../deep-research-report-3.md`.

## 12. Immediate next action
Run `python chessbot/play.py --demo` to see the chess logic drive the arm end-to-end (no hardware).
Then, in a supervised powered session, do the board calibration (T-013) and play the first real game
(T-014). Ask the operator before any powered motion.
