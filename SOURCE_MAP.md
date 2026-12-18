# SOURCE MAP

## Local sources (in this workspace)
| File | What it is | Value |
|---|---|---|
| `../deep-research-report-2.md` | Visual-intelligence robotic-arm architecture research (general) | Architecture, calibration, LEGO pipeline, VLA-as-assistant guidance |
| `../deep-research-report-3.md` | uArm Metal preservation/reconstruction research (specific) | Hardware ID, legacy stack, control order, troubleshooting matrix |
| `.story/` | Storybloq project memory (tickets/phases/handovers/lessons) | Living project tracking |

## Legacy code repos to clone into `repos/` (Metal-specific — Phase 2)
| Repo | URL | Purpose | Metal? |
|---|---|---|---|
| UArmForArduino | https://github.com/uArm-Developer/UArmForArduino | Arduino firmware/library, `protocol.pdf`, GCode 2.2.x | YES |
| pyuarm | https://github.com/uArm-Developer/pyuarm | Python control lib + CLI + firmware/calibrate tools | YES |
| UArmForROS | https://github.com/uArm-Developer/UArmForROS | ROS packages (legacy, Py2.7) | YES |
| uArm-Python-SDK | https://github.com/uArm-Developer/uArm-Python-SDK | NEWER — Swift/Swift Pro only | NO (do not use for Metal) |

## Primary PDFs to archive into `docs/` (links may rot — grab early)
- Getting Started with uArm v1.1 — FTDI, Arduino Uno target, RemoteControl sketch, D7 calibration.
- uArm Learning Mode Instructions v1.0 — D4/D7 semantics, EEPROM save, 17s RAM limit, 50ms sample.
- uArm Vacuum System User Guide — pump/valve truth table, pin mapping, sample code, ~1kg cup lift.
- UArmForArduino `protocol.pdf` — Metal serial/GCode protocol (contents not yet extracted in research).

## Reference stacks (Phase 7+)
- OpenCV calibration + ArUco + solvePnP (camera intrinsics, fiducials, pose).
- LDraw / BrickLink Studio (digital LEGO instructions with STEP boundaries).
- Grounding DINO / SAM (open-vocab brick finding — later assistant layer).

## Critical compatibility traps (from report-3)
1. **Stack confusion:** Metal ≠ Swift ≠ xArm. Use only Metal repos above.
2. **USB identity:** this unit is FTDI 0403:6001 (good); ROS README's CDC-ACM Mega path does not apply.
3. **Era mismatch:** pyuarm/UArmForROS are 2017-era Python 2.7-ish. Run in an isolated venv; may
   need a py2 or patched environment. Prefer raw GCode-over-serial if pyuarm won't run on Py3.13.
