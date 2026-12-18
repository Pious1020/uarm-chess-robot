# STORYBOARD (uArm Chess Robot)

> Project pivoted LEGO -> CHESS (2026-07-04). Primary tracker is Storybloq (.story/). Chess phase =
> tickets T-012 (done), T-013 calibrate, T-014 first game, T-015 vision. See HANDOFF.md / chessbot/.

---

# STORYBOARD

Primary tracker is Storybloq (`.story/`). This is the human-readable mirror.

Epic: **uArm Metal LEGO Builder**

| Phase (Storybloq) | Project phases | Status |
|---|---|---|
| discovery | 0 Preserve, 1 Hardware/Mac inventory | ✅ complete |
| comms | 2 Serial/firmware, 3 Safe control wrapper | 🔵 in progress (T-002) |
| motion-vac | 4 First motion, 5 Vacuum, 6 Calibration | ⏳ blocked on comms + human gate |
| vision | 7 Camera + workspace calibration | ⏳ |
| build | 8 Pick/place, 9 JSON instr, 10 Vision build, 11 PDF parse | ⏳ |
| advanced | 12 Guidebook, 13 Page-turn, 14 Demo, 15 Report | ⏳ |

## Active tickets
- **T-001** ✅ Phase 0-1 scaffold + inventory — COMPLETE.
- **T-002** 🔵 Phase 2 read-only serial probe + firmware ID — IN PROGRESS (probe script written;
  awaiting user to unplug servo power barrel, then run).
- **T-003** ⏳ Phase 3 safe control wrapper.
- **T-004** ⏳ Phase 4 first safe movement — HUMAN-GATED.

## Immediate human action needed
1. Photos: power-supply label, controller shield (M1/M2/M3/V1/V2, D4/D7), vacuum pump/valve/tubing.
2. Confirm/unplug the **servo power barrel** so the first serial probe is motion-free.
3. Confirm which iPhone is the dedicated vision camera.
