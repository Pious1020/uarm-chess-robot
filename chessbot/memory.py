#!/usr/bin/env python3
"""
memory.py — persistent memory for the chess arm.

Everything that must survive restarts lives here as JSON under chessbot/memory/:
  - settings.json     : engine skill, which colour the arm plays, board orientation, speeds.
  - calibration.json  : board square -> arm coordinates (base/shoulder ADC), hover/pick Z, discard loc.
  - stats.json        : cumulative wins/losses/draws.
  - games/<id>.json   : full game record (FEN history, UCI+SAN moves, result, timestamps) — resumable.
  - current_game.txt  : id of the in-progress game (for resume).

Design: plain JSON, human-readable, easy to hand-edit or inspect. One Memory object owns the dir.
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.join(BASE, "memory")

DEFAULT_SETTINGS = {
    "arm_plays": "white",          # which colour the robot moves
    "engine_skill": 8,             # 0..20
    "engine_movetime_s": 0.3,
    "board_orientation_deg": 0,    # rotate square->arm mapping if the board is turned
    "travel_speed": "slow",
}


class Memory:
    def __init__(self, root: str = MEM):
        self.root = root
        os.makedirs(os.path.join(root, "games"), exist_ok=True)

    # ---- generic json ----
    def _path(self, name): return os.path.join(self.root, name)

    def _load(self, name, default):
        p = self._path(name)
        if os.path.exists(p):
            try:
                return json.load(open(p))
            except Exception:
                pass
        return default

    def _save(self, name, obj):
        json.dump(obj, open(self._path(name), "w"), indent=2)

    # ---- settings ----
    def settings(self) -> dict:
        s = dict(DEFAULT_SETTINGS)
        s.update(self._load("settings.json", {}))
        return s

    def save_settings(self, s: dict):
        self._save("settings.json", s)

    # ---- calibration (board -> arm) ----
    def calibration(self) -> dict:
        return self._load("calibration.json", {})

    def save_calibration(self, cal: dict):
        self._save("calibration.json", cal)

    # ---- stats ----
    def stats(self) -> dict:
        return self._load("stats.json", {"wins": 0, "losses": 0, "draws": 0})

    def record_result(self, result: str):
        s = self.stats()
        if result == "arm_win": s["wins"] += 1
        elif result == "arm_loss": s["losses"] += 1
        else: s["draws"] += 1
        self._save("stats.json", s)

    # ---- games ----
    def save_game(self, game_id: str, record: dict):
        json.dump(record, open(os.path.join(self.root, "games", f"{game_id}.json"), "w"), indent=2)

    def load_game(self, game_id: str) -> dict | None:
        p = os.path.join(self.root, "games", f"{game_id}.json")
        return json.load(open(p)) if os.path.exists(p) else None

    def set_current_game(self, game_id: str | None):
        p = self._path("current_game.txt")
        if game_id is None:
            if os.path.exists(p): os.remove(p)
        else:
            open(p, "w").write(game_id)

    def current_game(self) -> str | None:
        p = self._path("current_game.txt")
        return open(p).read().strip() if os.path.exists(p) else None

    def list_games(self) -> list[str]:
        d = os.path.join(self.root, "games")
        return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))


if __name__ == "__main__":
    m = Memory()
    print("settings:", m.settings())
    print("calibration keys:", list(m.calibration().keys()))
    print("stats:", m.stats())
    print("games:", m.list_games(), "| current:", m.current_game())
