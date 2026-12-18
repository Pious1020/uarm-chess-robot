# TODO — uArm Chess Robot

## Done
- [x] Chess software stack (`chessbot/`): Stockfish, game+persistent memory, board_map, motion planner,
      mock+real executor, calibrate tool, play loop. Tested via mock self-play + persistence resume.

## Next (supervised hardware)
- [ ] **T-013** Extend base/shoulder us↔ADC maps over the CHESS BOARD workspace
      (`scripts/characterize_servo.py`), add appropriate shoulder floor.
- [ ] **T-013** Run `chessbot/calibrate.py` — teach 4 corners (a1,h1,a8,h8) + hover/pick heights + discard.
- [ ] **T-014** First real game: `python chessbot/play.py --real` — verify pick reliability, per-square
      placement, capture→discard, castling; tune heights + settle times.
- [ ] Tune Z/reach coupling (shoulder compensation on the pick drop) if placement drifts.

## Later / optional
- [ ] **T-015** iPhone vision auto-detects the opponent's move (board+piece detection) → no typing.
- [ ] **T-009** Repair elbow (A1) feedback wire (nice-to-have; open-loop Z works for chess).
- [ ] **T-010** Move control to the Pi 3B+ for an always-on chess robot.
- [ ] Persist ELO/skill per opponent; opening book; clock.

## Legacy (parked)
LEGO build/vision pipeline — superseded by chess.
