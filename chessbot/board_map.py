#!/usr/bin/env python3
"""
board_map.py — map chess squares to arm coordinates (base+shoulder ADC), calibrated from corners.

The arm's two reliable closed-loop axes are base rotation (ADC on A2) and shoulder (ADC on A0). A
fixed/open-loop elbow pulse sets travel ("hover") height; a "pick" pulse lowers the suction cup to the
board. Calibration = the operator jogs the arm to hover over the FOUR corner squares (a1,h1,a8,h8) and
records each (base_adc, shoulder_adc). We bilinearly interpolate the other 60 squares. Plus a discard
location off-board for captured pieces. All stored in persistent Memory (calibration.json).

For a board small relative to arm reach, bilinear from 4 corners is a good first approximation; the
operator can add more reference squares later for accuracy.
"""
import chess
from memory import Memory

CORNERS = ["a1", "h1", "a8", "h8"]


class BoardMap:
    def __init__(self, memory: Memory):
        self.mem = memory
        self.cal = memory.calibration()

    # ---- calibration state ----
    def is_calibrated(self) -> bool:
        c = self.cal.get("corners", {})
        return all(k in c for k in CORNERS) and "hover_us" in self.cal and "pick_us" in self.cal

    def set_corner(self, square_name: str, base_adc: float, shoulder_adc: float):
        if square_name not in CORNERS:
            raise ValueError(f"corner must be one of {CORNERS}")
        self.cal.setdefault("corners", {})[square_name] = {"base": base_adc, "shoulder": shoulder_adc}
        self.mem.save_calibration(self.cal)

    def set_z(self, hover_us: int, pick_us: int):
        """Elbow pulse for travel height (hover) and for touching the board (pick)."""
        self.cal["hover_us"] = hover_us
        self.cal["pick_us"] = pick_us
        self.mem.save_calibration(self.cal)

    def set_discard(self, base_adc: float, shoulder_adc: float):
        self.cal["discard"] = {"base": base_adc, "shoulder": shoulder_adc}
        self.mem.save_calibration(self.cal)

    # ---- lookups ----
    def _corner(self, name, axis):
        return self.cal["corners"][name][axis]

    def square_hover(self, square_name: str) -> dict:
        """Bilinear-interpolated (base_adc, shoulder_adc) to hover over a square."""
        sq = chess.parse_square(square_name)
        u = chess.square_file(sq) / 7.0     # a..h -> 0..1
        v = chess.square_rank(sq) / 7.0     # 1..8 -> 0..1
        def bil(axis):
            a1 = self._corner("a1", axis); h1 = self._corner("h1", axis)
            a8 = self._corner("a8", axis); h8 = self._corner("h8", axis)
            return ((1 - u) * (1 - v) * a1 + u * (1 - v) * h1 +
                    (1 - u) * v * a8 + u * v * h8)
        return {"base_adc": bil("base"), "shoulder_adc": bil("shoulder")}

    def discard_hover(self) -> dict:
        d = self.cal.get("discard")
        if not d:
            raise RuntimeError("no discard location calibrated")
        return {"base_adc": d["base"], "shoulder_adc": d["shoulder"]}

    @property
    def hover_us(self) -> int:
        return int(self.cal["hover_us"])

    @property
    def pick_us(self) -> int:
        return int(self.cal["pick_us"])


if __name__ == "__main__":
    # Demo with a synthetic calibration in a TEMP dir (never pollutes real memory/calibration.json).
    import tempfile
    m = Memory(root=tempfile.mkdtemp())
    bm = BoardMap(m)
    bm.set_corner("a1", 300, 520); bm.set_corner("h1", 440, 520)
    bm.set_corner("a8", 300, 560); bm.set_corner("h8", 440, 560)
    bm.set_z(hover_us=1500, pick_us=1700); bm.set_discard(260, 500)
    print("DEMO calibration (temp dir, not saved to real memory):")
    for sq in ["a1", "h8", "e4", "d5"]:
        print(" ", sq, "->", {k: round(v, 1) for k, v in bm.square_hover(sq).items()})
