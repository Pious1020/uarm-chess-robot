# PHASE LOG

## Phase 0 — Preserve & understand — ✅ 2026-07-03
Created project tree, ingested both deep-research reports, built SOURCE_MAP + SAFETY + STORYBOARD +
TODO, discovered Storybloq exists and adopted it. No movement.

## Phase 1 — Hardware inventory & Mac discovery — ✅ 2026-07-03
Live read-only discovery: identified host (M3 Pro, macOS 26.5.1, Py3.13, brew), confirmed controller
is FTDI FT232R (0403:6001, serial AI04K0FK) on `/dev/cu.usbserial-AI04K0FK`, native driver. Cameras
enumerated. Python deps gap noted (no pyserial/opencv). Physical arm labels/power still to be
photographed by user. No movement.

## Phase 2 — USB/serial/firmware discovery — 🔵 IN PROGRESS 2026-07-03
Wrote read-only serial probe (safety-gated: servo power must be unplugged). Awaiting user go-ahead +
repo clones. Not yet run.

---
(subsequent phases appended as they complete)

## Phase 2 — USB/serial/firmware — ✅ 2026-07-03
Identified ATmega328P/optiboot@115200; extracted full gCode protocol (protocol.pdf); found board ran a
generic "8ch servo test" sketch; backed up flash+eeprom; flashed uArm gCode (worked) then, after a
boot-move servo-stall incident, replaced with custom limp-boot RAW slew-limited firmware. Control via
raw serial established.

## Phase 3 — Safe control — ✅ 2026-07-03
Built raw firmware v2 (limp boot, ~200us/s slew, live ADC). Characterized joints 0-3 (us<->ADC maps,
calibration/*.json). Built calibrated joint wrapper scripts/uarm_joint.py (safe envelopes, closed-loop
verify for 0/1/2, open-loop wrist). Incidents + fixes logged (L-003/004/005).

## Phase 7 — Vision (SCAFFOLDED) — 2026-07-03
opencv installed; ArUco gen + homography + brick detection + intrinsics + camera helper written &
self-tested offline. Physical rig/calibration pending (T-008).

## Phase 9 — Instruction pipeline (SCAFFOLDED) — 2026-07-03
Schema+validator+BuildState+executor interface + tiny_tower model; self-test passes with recovery.
