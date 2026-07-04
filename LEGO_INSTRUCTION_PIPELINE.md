> **LEGACY / PARKED.** The project pivoted from LEGO-building to CHESS (2026-07-04, D-008). This
> document is kept for reference but is not the current direction. See PROJECT_STATE.md / HANDOFF.md /
> chessbot/.

# LEGO INSTRUCTION PIPELINE

## Status: not started (Phase 9+). Digital-first.

## Sources (priority)
LDraw (has explicit STEP boundaries) → BrickLink Studio (Instruction Maker) → Rebrickable → official
PDF→images → hand-written JSON for a tiny model.

## Step schema
```json
{
  "model_name": "", "step_number": 1,
  "required_parts": [{"part_id":"","description":"","color":"","quantity":1}],
  "target_placements": [{"part_id":"","x":0,"y":0,"z":0,"rotation":0,"connection_type":"stud"}],
  "verification_requirements": []
}
```

## Tiny first model
brick on base → second brick adjacent → third stacked/nearby. Track expected/required/available/
selected part, target loc, placement result, verification, recovery action.

## Phase 11 (PDF/image → JSON via VLM)
Verify step#, part, color, qty, placement, orientation, prior state. Mark uncertainty, never guess.

_(no plans authored yet)_

---
## Implemented + self-tested (2026-07-03)
`scripts/lego/pipeline.py`: schema validator (validate_step/validate_model), `BuildState` tracker
(inventory, placed parts, per-step verify + recovery/retry), injectable executor interface
(pick_place/verify/recover) so the SAME pipeline runs on mocks now and real uArm+vision later.
Self-test PASS: validates tiny_tower, runs 3-step build, recovers a simulated missed pick, 3 placed.
Model saved: `lego_models/tiny_tower.json` (red 2x2 -> blue adjacent -> green stacked).
NEXT: wire executor.pick_place -> uarm_joint + vision (detect_bricks/workspace); executor.verify ->
re-detect placed brick; add VLM assist for PDF/image step parsing (Phase 11).
