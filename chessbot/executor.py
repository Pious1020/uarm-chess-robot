#!/usr/bin/env python3
"""
executor.py — run abstract arm actions.

MockExecutor: prints the plan (used for tests + dry runs, no hardware).
RealExecutor: drives the uArm via the existing closed-loop controller (base+shoulder in ADC space) +
the elbow (open-loop pulse for hover/pick Z) + the vacuum. HARDWARE-ONLY, SUPERVISED: obeys the
firmware safety floors, moves slew-limited, and pauses on ("human_assist", ...).

The RealExecutor expects a controller object exposing:
  move_to_adc(joint:int, target_adc:float)   # closed-loop (joint 0=base, 1=shoulder)
  set_us(joint:int, us:int)                  # open-loop pulse (joint 2=elbow, for Z)
  vacuum(on:bool)
  detach_all()
An adapter over scripts/closed_loop.CLController is provided in play.py.
"""
import time

BASE_JOINT, SHOULDER_JOINT, ELBOW_JOINT = 0, 1, 2


class MockExecutor:
    def __init__(self, board_map=None, verbose=True):
        self.bm = board_map
        self.verbose = verbose
        self.log = []

    def execute(self, actions, describe=None):
        if describe and self.verbose:
            print("  plan:", "; ".join(describe))
        for a in actions:
            self.log.append(a)
            if self.verbose:
                if a[0] == "hover" and self.bm and a[1] != "discard":
                    try:
                        c = self.bm.square_hover(a[1])
                        print(f"    hover {a[1]}  base={c['base_adc']:.0f} shoulder={c['shoulder_adc']:.0f}")
                        continue
                    except Exception:
                        pass
                print("    " + " ".join(str(x) for x in a))
        return True


class RealExecutor:
    def __init__(self, controller, board_map, settle=0.4, confirm=input):
        self.c = controller
        self.bm = board_map
        self.settle = settle
        self.confirm = confirm            # how to pause for human_assist

    def _hover(self, where):
        loc = self.bm.discard_hover() if where == "discard" else self.bm.square_hover(where)
        # raise to travel height first so we never drag across the board
        self.c.set_us(ELBOW_JOINT, self.bm.hover_us)
        time.sleep(self.settle)
        self.c.move_to_adc(BASE_JOINT, loc["base_adc"])
        self.c.move_to_adc(SHOULDER_JOINT, loc["shoulder_adc"])
        time.sleep(self.settle)

    def execute(self, actions, describe=None):
        if describe:
            print("  plan:", "; ".join(describe))
        for a in actions:
            kind = a[0]
            if kind == "hover":
                self._hover(a[1])
            elif kind == "lower":
                self.c.set_us(ELBOW_JOINT, self.bm.pick_us); time.sleep(self.settle)
            elif kind == "raise":
                self.c.set_us(ELBOW_JOINT, self.bm.hover_us); time.sleep(self.settle)
            elif kind == "grip":
                self.c.vacuum(True); time.sleep(0.4)
            elif kind == "release":
                self.c.vacuum(False); time.sleep(0.5)
            elif kind == "human_assist":
                self.confirm(f"    [human] {a[1]} — press Enter when done ")
            else:
                print("    ?? unknown action", a)
        return True
