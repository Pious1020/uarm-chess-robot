#!/usr/bin/env python3
"""
motion_planner.py — turn a chess move into an ordered sequence of abstract arm actions.

Handles every move type: quiet move, capture (remove the captured piece to the discard area FIRST),
en passant (remove the passed pawn on the correct square), castling (move king THEN rook), and
promotion (place the pawn, then flag a human swap to the promoted piece — a suction arm can't
transmute a pawn).

Actions are abstract tuples the executor turns into real arm commands:
  ("hover", "<square>"|"discard")  move+settle over a location at travel height
  ("lower",)   lower the suction cup to the board     ("raise",)   raise to travel height
  ("grip",)    vacuum on                              ("release",) vacuum off
  ("human_assist", "<text>")   pause for operator (e.g. promotion swap)
This keeps chess logic testable with a mock executor now, and hardware-independent.
"""
import chess


def _pick_place(from_sq: str, to_sq: str):
    return [("hover", from_sq), ("lower",), ("grip",), ("raise",),
            ("hover", to_sq), ("lower",), ("release",), ("raise",)]


def _remove_to_discard(sq: str):
    return [("hover", sq), ("lower",), ("grip",), ("raise",),
            ("hover", "discard"), ("lower",), ("release",), ("raise",)]


def plan_move(board: chess.Board, move: chess.Move):
    """Return (actions, human_description) for executing `move` from position `board` (pre-move)."""
    actions, desc = [], []

    # 1) Clear any captured piece first.
    if board.is_en_passant(move):
        cap = chess.square(chess.square_file(move.to_square), chess.square_rank(move.from_square))
        cap_name = chess.square_name(cap)
        actions += _remove_to_discard(cap_name)
        desc.append(f"en passant: remove pawn on {cap_name}")
    elif board.is_capture(move):
        cap_name = chess.square_name(move.to_square)
        actions += _remove_to_discard(cap_name)
        desc.append(f"remove captured piece on {cap_name}")

    # 2) Move the piece itself.
    frm, to = chess.square_name(move.from_square), chess.square_name(move.to_square)
    actions += _pick_place(frm, to)
    desc.append(f"move {frm}->{to}")

    # 3) Castling: also move the rook.
    if board.is_castling(move):
        rank = chess.square_rank(move.from_square)
        if chess.square_file(move.to_square) == 6:      # kingside (king to g-file)
            r_from = chess.square_name(chess.square(7, rank))
            r_to = chess.square_name(chess.square(5, rank))
        else:                                           # queenside (king to c-file)
            r_from = chess.square_name(chess.square(0, rank))
            r_to = chess.square_name(chess.square(3, rank))
        actions += _pick_place(r_from, r_to)
        desc.append(f"castle: rook {r_from}->{r_to}")

    # 4) Promotion: pawn now sits on the back rank — ask the operator to swap it.
    if move.promotion:
        sym = chess.piece_symbol(move.promotion).upper()
        actions.append(("human_assist", f"replace pawn on {to} with a {sym}"))
        desc.append(f"promotion to {sym} (human swap)")

    return actions, desc


if __name__ == "__main__":
    # Demo the four hard cases.
    for fen, uci, label in [
        (chess.STARTING_FEN, "e2e4", "quiet"),
        ("rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 2", "e4d5", "capture"),
        ("rnbqk2r/pppp1ppp/5n2/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4", "e1g1", "castle"),
        ("rnbqkbnr/pPpppppp/8/8/8/8/1PPPPPPP/RNBQKBNR w KQkq - 0 5", "b7a8q", "capture+promo"),
    ]:
        b = chess.Board(fen)
        acts, desc = plan_move(b, chess.Move.from_uci(uci))
        print(f"[{label}] {uci}: {len(acts)} actions | {desc}")
