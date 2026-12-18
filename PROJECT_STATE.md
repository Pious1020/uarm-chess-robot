# PROJECT STATE — uArm Chess Robot

**Last updated:** 2026-07-06
**Goal:** a **uArm Metal** that plays **physical chess** — moves pieces with its vacuum, **Stockfish**
decides, **persistent memory** stores games/calibration/stats. (Pivoted from LEGO 2026-07-04, D-008.)
**Robot movement for chess:** none yet (software complete; awaiting supervised calibration + first game).

## One-line status
Chess software stack (`chessbot/`) COMPLETE + tested (Stockfish self-plays through the mock arm; games
persist/resume). Arm control (base+shoulder closed-loop + vacuum) works. Next = calibrate the board on
real hardware, then play the first real game.

## Confirmed facts (arm — all transfer from the LEGO era)
| Item | Value |
|---|---|
| Arm | uArm Metal, uDuino = ATmega328P, FTDI FT232R (0403:6001, serial AI04K0FK) |
| Port / baud | `/dev/cu.usbserial-AI04K0FK` @ 115200 |
| Firmware | custom RAW v2 (`firmware_src/uarm_raw`): limp boot, slew-limited ~200µs/s, live ADC, US_FLOOR={500,2050,500,600} |
| Closed-loop axes | base(0)+shoulder(1) via `scripts/closed_loop.py`, ±2 ADC (~0.5 mm) |
| Vacuum | works (`V1`/`V0`, grip+release) — ideal for light chess pieces |
| Host | macOS, Apple M3 Pro, Python 3.13 venv, Stockfish 18 (brew), python-chess |

## Chess stack (`chessbot/`) — DONE, tested with mock executor
engine.py (Stockfish, skill 0-20) · game.py (python-chess, resumable) · memory.py (persistent:
settings/calibration/stats/games) · board_map.py (square→base/shoulder ADC, 4-corner bilinear) ·
motion_planner.py (move→actions: pick/place, capture→discard, castle, en-passant, promotion→human swap) ·
executor.py (Mock + Real via closed_loop) · calibrate.py (jog teach-pendant) · play.py (demo/interactive/real).
Verified: full Stockfish self-play through the mock arm + persistence resumes to exact FEN.

## Known limits
- **Elbow (servo 2 / A1) feedback dead** (T-009) → elbow + wrist open-loop. For chess: base+shoulder
  (closed-loop) do X-Y; elbow open-loop does the small Z pick/drop. Acceptable.
- **Z/reach coupling** (parallel linkage): elbow drop shifts reach slightly — keep drop small; square
  tolerance + cup compliance absorb it; refine with shoulder compensation later.
- Hobby-arm backlash — fine for chess-square placement (unlike LEGO press-fit, which is why we pivoted).

## Next actions (supervised hardware; Storybloq tickets)
1. **T-013:** extend base/shoulder us↔ADC maps over the board workspace (`scripts/characterize_servo.py`),
   then `chessbot/calibrate.py` to teach the 4 corners + hover/pick heights + discard.
2. **T-014:** first real game — `python chessbot/play.py --real` (type opponent moves; arm replies).
3. **T-015 (optional):** iPhone vision auto-detects the opponent's move.
4. **T-009 / T-010:** elbow feedback repair; move control to the Pi 3B+.

## Try it now (no hardware)
`source .venv/bin/activate && python chessbot/play.py --demo --skill 20`

## Legacy (parked, not deleted)
LEGO build code (`scripts/lego/`, `lego_models/`, `LEGO_*.md`) and brick detection — superseded by chess.
