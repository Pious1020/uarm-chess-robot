# FINAL DEMO PLAN — uArm Chess Robot

Ship whichever level the hardware honestly supports (each = reproducible commands + safety checklist).

- **Demo A — software (works now):** `python chessbot/play.py --demo` — Stockfish self-plays a full
  game through the arm logic; games persist + resume. No hardware.
- **Demo B — single real move:** after `chessbot/calibrate.py`, the arm picks one piece with the vacuum
  and places it on the target square. Supervised.
- **Demo C — arm plays a real move in a game:** `play.py --real`; human types opponent move, arm
  computes (Stockfish) + physically executes its reply (incl. a capture → discard).
- **Demo D — full supervised game:** arm plays a complete game vs a human, handling captures/castling/
  promotion (promotion = human swaps the piece on the flagged square).
- **Demo E — hands-off:** iPhone vision auto-detects the opponent's move (no typing).

Record for each: hardware setup, calibration file, exact commands, expected behaviour, known limits
(elbow open-loop Z, square tolerance), troubleshooting, and the safety checklist (barrel e-stop).
