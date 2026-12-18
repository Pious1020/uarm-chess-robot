# DECISION LOG

Format: date · decision · rationale · reversibility

## 2026-07-03
- **D-001** Use Storybloq (`.story/`) as primary project tracker; mirror key state into markdown
  docs for portability. · Repo already had `.story` initialized per CLAUDE.md. · Reversible.
- **D-002** Project root = `uarm-lego-builder/` inside `self_replicating/`. · Matches prime-directive
  structure; keeps research reports adjacent. · Reversible.
- **D-003** Control-path priority order: existing firmware serial → raw GCode-over-serial →
  pyuarm (if it runs on Py3.13) → Arduino reflash → ROS last. · report-3 "least risky order";
  pyuarm is 2017-era and may not run on Py3.13, so raw GCode is a strong primary. · Reversible.
- **D-004** First serial probe done with **servo power barrel UNPLUGGED**, USB only. · Opening FTDI
  port resets the Uno board; firmware may drive servos to home on boot → motion risk. USB-only power
  runs logic but not servos, giving a banner read with zero motion. · Safety-critical, keep.
- **D-005** Treat true LEGO press-fit as UNPROVEN/likely-hard on this hobby arm; plan measured
  fallbacks (sort/place, Duplo, jigs, human-press). · Both research reports flag hobby-arm backlash/
  repeatability. Decide empirically in Phase 6. · Reversible pending data.
- **D-006** No firmware flashing until backup + rollback + human OK (SAFETY gate). Prefer to KEEP
  existing firmware and talk to it, precisely to avoid needing a flash. · Preservation + risk. · Keep.

## 2026-07-04
- **D-007 (PROPOSED, pending)** Consider moving the uArm's USB to a Raspberry Pi as the dedicated
  robot controller (Mac/cloud for heavy VLM). · Aligns with report-2 (SBC for control+vision, MCU as
  endpoint); makes a self-contained always-on robot; frees the Mac. · Portability is HIGH: raw-serial
  control (pyserial), arduino-cli + avrdude all run on Pi (ARM Linux). Changes needed: port name
  becomes /dev/ttyUSB0; camera moves from iPhone Continuity (Mac-only) to Pi Cam / USB webcam;
  re-verify flashing + install venv/opencv on Pi (Pi 4/5 fine for classical CV; heavy models like
  SAM/GroundingDINO stay on Mac/cloud). · Reversible. DECIDE after elbow repair. Recommended shape:
  HYBRID (Pi = arm control + camera + OpenCV + safety; Mac/cloud = VLM instruction parsing).

- **D-008 (2026-07-04) PIVOT to CHESS.** Reframe the project from LEGO-building to a chess-playing arm
  (vacuum moves pieces, Stockfish decides, persistent memory). · Chess plays to the arm's strengths
  (flat grid, light pieces, tolerance, 2 closed-loop axes + suction) whereas LEGO press-fit needed
  precision this hobby arm lacks. All arm/firmware/vacuum/vision/calibration work TRANSFERS; only the
  application layer changes. New code in `chessbot/`. LEGO code parked (not deleted). · Reversible but
  intended as the new direction.
