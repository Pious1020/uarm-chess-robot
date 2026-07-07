#!/usr/bin/env python3
"""
play.py — main chess-arm loop: Stockfish decides, the planner + executor move the pieces.

Modes:
  --demo            engine plays BOTH sides through the MOCK executor (exercises the full pipeline,
                    no hardware) — good self-test.
  (default)         interactive: you enter the human's moves; the arm (Stockfish) replies and executes.
  --real            drive the actual arm (needs calibration + a supervised, powered, cleared board).
  --resume          continue the saved in-progress game.

Persistence: every move is saved to chessbot/memory (resumable across restarts).
"""
import argparse, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memory import Memory          # noqa: E402  (run as a script from chessbot/)
from game import ChessGame         # noqa: E402
from board_map import BoardMap     # noqa: E402
from engine import ChessEngine     # noqa: E402
from motion_planner import plan_move  # noqa: E402
from executor import MockExecutor, RealExecutor  # noqa: E402


class ControllerAdapter:
    """Adapts scripts/closed_loop.CLController to the executor interface (real hardware only)."""
    def __init__(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, os.path.join(root, "scripts"))
        from closed_loop import CLController  # noqa
        self.c = CLController().connect()

    def move_to_adc(self, joint, target): self.c.move_to_adc(joint, target)
    def set_us(self, joint, us): self.c._W(joint, int(us))
    def vacuum(self, on): self.c.ser.write((b"V1\n" if on else b"V0\n")); self.c.ser.flush()
    def detach_all(self): self.c.detach_all()


def make_executor(mem, real):
    bm = BoardMap(mem)
    if real:
        if not bm.is_calibrated():
            raise SystemExit("Board not calibrated. Run chessbot/calibrate.py first.")
        return RealExecutor(ControllerAdapter(), bm)
    return MockExecutor(bm)


def arm_move(game, engine, executor):
    move = engine.best_move(game.board)
    actions, desc = plan_move(game.board, move)
    print(f"  ARM ({game.arm_plays}) plays {game.board.san(move)}")
    executor.execute(actions, desc)
    game.push_uci(move.uci())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="engine vs engine through the mock executor")
    ap.add_argument("--real", action="store_true", help="drive the actual arm (calibrated+supervised)")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--skill", type=int, default=None)
    ap.add_argument("--max-moves", type=int, default=8, help="demo move cap")
    a = ap.parse_args()

    mem = Memory()
    st = mem.settings()
    if a.skill is not None:
        st["engine_skill"] = a.skill; mem.save_settings(st)

    engine = ChessEngine(skill_level=st["engine_skill"], movetime_s=st["engine_movetime_s"])
    executor = make_executor(mem, a.real)

    gid = mem.current_game() if a.resume else None
    game = ChessGame.resume(mem, gid) if gid else ChessGame.new(mem, _new_id(mem), st["arm_plays"])
    print(f"game {game.id} | arm plays {game.arm_plays} | skill {st['engine_skill']} | fen {game.board.fen()}")

    try:
        if a.demo:
            for _ in range(a.max_moves):
                if game.is_over(): break
                arm_move(game, engine, executor)  # engine plays whoever is to move
            print(f"demo end: {game.san_moves}  result={game.result()}")
        else:
            while not game.is_over():
                if game.arm_to_move:
                    arm_move(game, engine, executor)
                else:
                    mv = input(f"  human move (uci, or 'quit') [{game.board.fen()}]: ").strip()
                    if mv in ("quit", "q", ""): break
                    try:
                        game.push_uci(mv)
                    except ValueError as e:
                        print("   ", e)
            if game.is_over():
                print("game over:", game.board.result(), "->", game.result())
    finally:
        engine.close()


def _new_id(mem):
    n = len(mem.list_games()) + 1
    return f"game{n:03d}"


if __name__ == "__main__":
    main()
