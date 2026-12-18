> NOTE: project pivoted to CHESS (2026-07-04). The arm/firmware/control content below still
> applies; the application layer is now chessbot/ (not LEGO). See HANDOFF.md.

# ARCHITECTURE

## Layered target system (geometry-first, VLM-as-assistant)
```
[ Instruction source ]  digital LDraw/Studio/JSON  (physical manual = later)
        |  parse -> structured step JSON (part id, color, qty, target x/y/z/rot)
        v
[ Task logic ]  build-state model, "what step, what part, did it succeed?"   (deterministic)
        |
        v
[ Perception ]  iPhone overhead cam -> OpenCV: ArUco world frame, brick detect + pose
        |        (VLM assist only for ambiguous ID / recovery explanation)
        v
[ Planning ]   pick pose -> approach -> grasp(suction) -> move -> place -> verify   (deterministic)
        |
        v
[ SAFE CONTROL WRAPPER ]  workspace+speed limits, dry-run, e-stop, logging   <-- ALL motion passes here
        |
        v
[ uArm Metal ]  raw GCode/pyuarm over /dev/cu.usbserial-AI04K0FK -> uDuino -> servos + vacuum
```

## Compute split
- **Mac (M3 Pro):** all perception, planning, instruction parsing, VLM calls, logging.
- **uDuino:** low-level servo/vacuum actuation only (it is an Uno — 2KB SRAM, no intelligence).

## Hard rules encoded in architecture
1. LLM/VLM output NEVER goes straight to motors — it produces structured *proposals* that the
   deterministic planner + safety wrapper validate before any move.
2. Every hardware command is logged (TEST_LOG + logs/).
3. Build-state is explicit and verified after each step (compare expected vs observed).

## Known weak link
The arm itself: hobby-grade backlash + repeatability (report-2/-3). Architecture compensates with
(a) fiducial world frame, (b) later close-range visual correction, (c) alignment jigs, (d) honest
fallback to sort/place or Duplo scale if press-fit proves unrealistic (measured in Phase 6).

## Control-path decision tree (Phase 2/3 output will resolve)
```
serial probe banner?
 ├─ speaks GCode (ok/$)  -> raw GCode wrapper (primary, Py3.13 friendly)
 ├─ pyuarm connects      -> pyuarm wrapper (if it installs on Py3.13)
 ├─ RemoteControl-only   -> may reflash to GCode firmware (SAFETY gate) OR drive its serial proto
 └─ silence/garbage      -> try other baud; inspect firmware; consider reflash w/ backup
```
