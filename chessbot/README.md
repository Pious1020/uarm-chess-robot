# chessbot — uArm plays physical chess with Stockfish

The project pivoted from LEGO-building to **chess-playing**: the uArm uses its **vacuum** to move
pieces on a real board, **Stockfish** picks the moves, and everything persists across restarts. Chess
is a far better fit for this hobby arm — flat 8×8 grid, light pieces, square tolerance, and only the
two reliable closed-loop axes (base + shoulder) + suction are needed.

## Pipeline
```
opponent move (typed / vision)  ─┐
                                 ├─> ChessGame (python-chess, persistent)
Stockfish (engine.py) ───────────┘        │
                                          ▼
                             motion_planner.py  (move -> arm actions:
                             pick/place, capture->discard, castle, en passant, promotion)
                                          │
                                          ▼
                             executor.py  ── MockExecutor (test/dry-run)
                                          └─ RealExecutor -> closed-loop base+shoulder (ADC)
                                                            + elbow open-loop Z + vacuum
                             board_map.py: square -> (base_adc, shoulder_adc) via corner calibration
```

## Modules
- `engine.py` — Stockfish (UCI) wrapper: `best_move`, `evaluate`, skill 0–20.
- `game.py` — game state on python-chess; validates legality; resumable records.
- `memory.py` — persistent store: settings, calibration, stats, games, current-game pointer.
- `board_map.py` — square → arm coords, bilinear from the 4 taught corners.
- `motion_planner.py` — move → abstract action list (handles all special moves).
- `executor.py` — MockExecutor (no hardware) / RealExecutor (drives the arm).
- `calibrate.py` — SUPERVISED jog teach-pendant to teach corners + heights on the real arm.
- `play.py` — main loop (demo self-play / interactive / real).

## Run
```bash
source ../.venv/bin/activate
python play.py --demo --max-moves 8 --skill 20     # Stockfish self-play through the MOCK arm (no hardware)
python engine.py     # engine sanity     python game.py   # game+persistence     python board_map.py  # mapping demo

# On the real arm (SUPERVISED, powered, board cleared, calibrated):
python calibrate.py                                 # teach the board once
python play.py --real                               # you type opponent moves; the arm replies
python play.py --resume                             # continue the saved game
```

## Status
- Software stack COMPLETE + tested with the mock executor (full self-play game, all move types).
- Persistent memory works (games resume to exact FEN).
- NOT yet run on hardware: needs (1) base/shoulder maps extended to cover the board workspace
  (`scripts/characterize_servo.py`), (2) `calibrate.py` to teach corners+heights, (3) a supervised
  first real game. Elbow feedback is still broken (used open-loop for Z here — fine for chess).
- Vision (auto-detect opponent moves via the iPhone) is a later add-on; for now moves are typed.

## Known limitations to refine on hardware
- Elbow Z-drop shifts reach slightly (parallel linkage) — keep the drop small; add shoulder
  compensation later. Square tolerance + suction-cup compliance absorb the rest.
- Promotion needs a human to swap the pawn for the promoted piece (flagged as a `human_assist`).
