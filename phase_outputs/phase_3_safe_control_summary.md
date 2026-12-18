# Phase 3: Safe Control Setup

## Goal
Establish a safe software control path + validate non-movement, then first controlled motion.

## Work Completed
Built RAW firmware v2 (limp boot, ~200us/s slew limiting, live ADC, W/D/R/V/Z cmds). Characterized all
4 joints (us<->ADC maps -> calibration/*.json). Built scripts/uarm_joint.py: calibrated joint wrapper
with per-joint SAFE us envelopes, closed-loop verify (servos 0/1/2), open-loop guard (wrist), detach/
e-stop, pump, fraction moves, logging. Validated calibration logic dry-run.

## Evidence
calibration/servo{0..3}_*_cal.json, logs/characterize_*, CALIBRATION_LOG.md, scripts/uarm_joint.py.

## Results
rot/left/right track cleanly (slope 0.23-0.26 ADC/us). Elbow noisy/backlash >1550us. Wrist open-loop
(no usable feedback; carries tube+cable) — minimize use.

## Risks Found
(1) raw writeMicroseconds too fast -> added firmware slew limiting. (2) wrist small-pulse = huge
rotation (open-loop). (L-004/005). First-attach snaps once to ~1500us (support arm for left/right).

## Decisions
Joint-space control now; Cartesian deferred until repeatability + reference-pose calibration (Phase 6).

## Blockers
Extending ranges + repeatability + vacuum need SUPERVISED hardware time (user stepped away).

## Acceptance Criteria Status
Safe control wrapper exists ✅ · non-movement validated ✅ · first-motion done (supervised) ✅ ·
first-motion checklist in SAFETY ✅.

## Next Phase Readiness
Software ready through Phase 9 scaffolding; hardware phases (5/6/7-physical) gated on supervision.
