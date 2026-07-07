#!/usr/bin/env python3
"""
engine.py — Stockfish (UCI) wrapper for the chess arm.

Thin, safe wrapper around python-chess's SimpleEngine. Picks the engine's move at a configurable
skill level / think time, and can evaluate a position. The engine NEVER touches the arm — it only
returns a move; the motion planner + safety wrappers turn that into physical actions.
"""
import shutil
import chess
import chess.engine


class ChessEngine:
    def __init__(self, path: str | None = None, skill_level: int = 8, movetime_s: float = 0.3):
        self.path = path or shutil.which("stockfish")
        if not self.path:
            raise RuntimeError("stockfish not found (brew install stockfish)")
        self.skill_level = max(0, min(20, skill_level))   # 0=weakest .. 20=full strength
        self.movetime_s = movetime_s
        self._eng = chess.engine.SimpleEngine.popen_uci(self.path)
        self._apply_skill()

    def _apply_skill(self):
        try:
            self._eng.configure({"Skill Level": self.skill_level})
        except Exception:
            pass  # some builds name it differently; fall back to time-limited search

    def set_skill(self, level: int):
        self.skill_level = max(0, min(20, level))
        self._apply_skill()

    def best_move(self, board: chess.Board) -> chess.Move:
        result = self._eng.play(board, chess.engine.Limit(time=self.movetime_s))
        return result.move

    def evaluate(self, board: chess.Board) -> str:
        info = self._eng.analyse(board, chess.engine.Limit(time=self.movetime_s))
        return str(info["score"])

    def close(self):
        try:
            self._eng.quit()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


if __name__ == "__main__":
    with ChessEngine(skill_level=20, movetime_s=0.2) as e:
        b = chess.Board()
        m = e.best_move(b)
        print("best:", b.san(m), "| eval:", e.evaluate(b))
