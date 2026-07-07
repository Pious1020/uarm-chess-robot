#!/usr/bin/env python3
"""
game.py — chess game state on top of python-chess, with persistent, resumable records.

ChessGame tracks the board, the move list (UCI + SAN), and persists to Memory so a game survives
restarts (power loss mid-game is expected with a hobby robot). It validates legality and reports
game-over/result. It does NOT know about the arm — that's the motion planner's job.
"""
import chess
from memory import Memory


class ChessGame:
    def __init__(self, memory: Memory, game_id: str, arm_plays: str = "white"):
        self.mem = memory
        self.id = game_id
        self.arm_plays = arm_plays                 # "white" | "black"
        self.board = chess.Board()
        self.uci_moves: list[str] = []
        self.san_moves: list[str] = []

    # ---- lifecycle ----
    @classmethod
    def new(cls, memory: Memory, game_id: str, arm_plays: str = "white") -> "ChessGame":
        g = cls(memory, game_id, arm_plays)
        memory.set_current_game(game_id)
        g.save()
        return g

    @classmethod
    def resume(cls, memory: Memory, game_id: str) -> "ChessGame":
        rec = memory.load_game(game_id)
        if rec is None:
            raise FileNotFoundError(f"no saved game {game_id}")
        g = cls(memory, game_id, rec.get("arm_plays", "white"))
        for uci in rec.get("uci_moves", []):
            g.push_uci(uci, persist=False)
        g.save()
        return g

    # ---- moves ----
    def legal_ucis(self) -> list[str]:
        return [m.uci() for m in self.board.legal_moves]

    def push_uci(self, uci: str, persist: bool = True) -> chess.Move:
        move = chess.Move.from_uci(uci)
        if move not in self.board.legal_moves:
            raise ValueError(f"illegal move {uci} in position {self.board.fen()}")
        san = self.board.san(move)
        self.board.push(move)
        self.uci_moves.append(uci)
        self.san_moves.append(san)
        if persist:
            self.save()
        return move

    def push_san(self, san: str, persist: bool = True) -> chess.Move:
        move = self.board.parse_san(san)
        return self.push_uci(move.uci(), persist=persist)

    # ---- status ----
    @property
    def arm_to_move(self) -> bool:
        white_to_move = self.board.turn == chess.WHITE
        return white_to_move == (self.arm_plays == "white")

    def is_over(self) -> bool:
        return self.board.is_game_over()

    def result(self) -> str:
        """'arm_win' | 'arm_loss' | 'draw' | 'ongoing'"""
        if not self.board.is_game_over():
            return "ongoing"
        r = self.board.result()  # '1-0','0-1','1/2-1/2'
        if r == "1/2-1/2":
            return "draw"
        arm_is_white = self.arm_plays == "white"
        arm_won = (r == "1-0" and arm_is_white) or (r == "0-1" and not arm_is_white)
        return "arm_win" if arm_won else "arm_loss"

    # ---- persistence ----
    def record(self) -> dict:
        return {
            "id": self.id,
            "arm_plays": self.arm_plays,
            "fen": self.board.fen(),
            "uci_moves": self.uci_moves,
            "san_moves": self.san_moves,
            "result": self.result(),
            "over": self.is_over(),
        }

    def save(self):
        self.mem.save_game(self.id, self.record())
        if self.is_over():
            self.mem.set_current_game(None)
            self.mem.record_result(self.result())


if __name__ == "__main__":
    m = Memory()
    g = ChessGame.new(m, "selftest", arm_plays="white")
    for uci in ["e2e4", "e7e5", "g1f3", "b8c6"]:
        g.push_uci(uci)
    print("after 4 plies:", g.san_moves, "| arm_to_move:", g.arm_to_move, "| over:", g.is_over())
    g2 = ChessGame.resume(m, "selftest")
    print("resumed:", g2.san_moves, "| fen matches:", g2.board.fen() == g.board.fen())
