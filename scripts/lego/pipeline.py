#!/usr/bin/env python3
"""
pipeline.py — LEGO instruction pipeline (Phase 9): schema, validation, build-state tracking,
step execution with verification + recovery. Deterministic core; VLM is an optional assistant layer
(instruction parsing / anomaly explanation) that NEVER issues motion directly.

Step schema (per prompt):
  { "model_name", "step_number",
    "required_parts":     [{"part_id","description","color","quantity"}],
    "target_placements":  [{"part_id","x","y","z","rotation","connection_type"}],
    "verification_requirements": [ ... ] }

The executor is injected (an object with pick_place(part, placement)->bool and
verify(placement)->bool). This lets us self-test with mocks now and plug in the real
uArm (uarm_joint) + vision (detect_bricks/workspace) later without changing the pipeline.
"""
import json, os

CONNECTION_TYPES = {"stud", "place", "adjacent", "stack"}

def validate_step(step):
    errs = []
    for k in ("model_name", "step_number", "required_parts", "target_placements"):
        if k not in step:
            errs.append(f"missing '{k}'")
    for i, p in enumerate(step.get("required_parts", [])):
        for k in ("part_id", "color", "quantity"):
            if k not in p:
                errs.append(f"required_parts[{i}] missing '{k}'")
    for i, t in enumerate(step.get("target_placements", [])):
        for k in ("part_id", "x", "y", "z"):
            if k not in t:
                errs.append(f"target_placements[{i}] missing '{k}'")
        if t.get("connection_type", "stud") not in CONNECTION_TYPES:
            errs.append(f"target_placements[{i}] bad connection_type {t.get('connection_type')}")
    return errs

def validate_model(steps):
    errs = []
    for n, s in enumerate(steps, 1):
        errs += [f"step {n}: {e}" for e in validate_step(s)]
        if s.get("step_number") != n:
            errs.append(f"step {n}: step_number={s.get('step_number')} out of order")
    return errs


class BuildState:
    """Tracks inventory, placed parts, and per-step results with recovery."""
    def __init__(self, inventory):
        self.inventory = dict(inventory)     # part_id -> count available
        self.placed = []                     # list of placement dicts actually completed
        self.log = []

    def _avail(self, part_id, qty):
        return self.inventory.get(part_id, 0) >= qty

    def run(self, steps, executor, max_retries=1):
        results = []
        for step in steps:
            errs = validate_step(step)
            if errs:
                results.append({"step": step["step_number"], "status": "invalid", "errors": errs})
                self.log.append(f"step {step['step_number']} INVALID: {errs}")
                break
            ok_step = True
            for placement in step["target_placements"]:
                pid = placement["part_id"]
                if not self._avail(pid, 1):
                    self.log.append(f"step {step['step_number']}: MISSING part {pid} in inventory")
                    ok_step = False
                    results.append({"step": step["step_number"], "part": pid,
                                    "status": "missing_part"})
                    continue
                placed_ok = False
                for attempt in range(max_retries + 1):
                    if executor.pick_place(pid, placement):
                        if executor.verify(placement):
                            placed_ok = True
                            break
                    self.log.append(f"step {step['step_number']} part {pid}: attempt {attempt} failed"
                                    f" -> recovery")
                    executor.recover(pid, placement)
                if placed_ok:
                    self.inventory[pid] -= 1
                    self.placed.append(placement)
                    results.append({"step": step["step_number"], "part": pid, "status": "placed"})
                else:
                    ok_step = False
                    results.append({"step": step["step_number"], "part": pid, "status": "failed"})
            self.log.append(f"step {step['step_number']} {'OK' if ok_step else 'INCOMPLETE'}")
            if not ok_step:
                break
        return results


class MockExecutor:
    """Stand-in for uArm+vision. Deterministic success (optionally fail step 2 to test recovery)."""
    def __init__(self, fail_once_part=None):
        self.fail_once_part = fail_once_part
        self._failed = set()
    def pick_place(self, part_id, placement):
        if part_id == self.fail_once_part and part_id not in self._failed:
            self._failed.add(part_id); return False       # simulate a missed pick, recover next try
        return True
    def verify(self, placement):
        return True
    def recover(self, part_id, placement):
        pass


def tiny_tower():
    return [
        {"model_name": "tiny_tower", "step_number": 1,
         "required_parts": [{"part_id": "3003", "description": "2x2 brick", "color": "red", "quantity": 1}],
         "target_placements": [{"part_id": "3003", "x": 0, "y": 0, "z": 0, "rotation": 0, "connection_type": "stud"}],
         "verification_requirements": ["red brick present at (0,0,0)"]},
        {"model_name": "tiny_tower", "step_number": 2,
         "required_parts": [{"part_id": "3003", "description": "2x2 brick", "color": "blue", "quantity": 1}],
         "target_placements": [{"part_id": "3003b", "x": 16, "y": 0, "z": 0, "rotation": 0, "connection_type": "adjacent"}],
         "verification_requirements": ["blue brick adjacent to red"]},
        {"model_name": "tiny_tower", "step_number": 3,
         "required_parts": [{"part_id": "3003", "description": "2x2 brick", "color": "green", "quantity": 1}],
         "target_placements": [{"part_id": "3003g", "x": 0, "y": 0, "z": 9.6, "rotation": 0, "connection_type": "stack"}],
         "verification_requirements": ["green brick stacked on red"]},
    ]


def _selftest():
    steps = tiny_tower()
    errs = validate_model(steps)
    assert not errs, f"model invalid: {errs}"
    print("model validation PASS (3 steps)")
    inv = {"3003": 1, "3003b": 1, "3003g": 1}
    # run with a simulated missed-pick on the blue part to exercise recovery
    st = BuildState(inv)
    res = st.run(steps, MockExecutor(fail_once_part="3003b"), max_retries=1)
    for r in res:
        print("  ", r)
    placed = [r for r in res if r["status"] == "placed"]
    assert len(placed) == 3, f"expected 3 placed, got {len(placed)}"
    print("build pipeline self-test PASS (3 placed, recovered 1 missed pick)")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--save-model", help="write tiny_tower model json to path")
    a = ap.parse_args()
    if a.save_model:
        json.dump(tiny_tower(), open(a.save_model, "w"), indent=2)
        print("wrote", a.save_model)
    if a.selftest or not a.save_model:
        _selftest()
