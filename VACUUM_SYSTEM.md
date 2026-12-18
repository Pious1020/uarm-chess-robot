# VACUUM SYSTEM

## Status: research-seeded, NOT yet tested on hardware (Phase 5).

## Control interface (CONFIRMED from protocol.pdf)
The firmware abstracts the whole pump+valve subsystem behind two gCodes — you do NOT drive pump and
valve separately over serial; the firmware sequences them:
- **`M231 V1`** = pump ON (grab), **`M231 V0`** = pump OFF (release/vent).
- **`P231`** = read pump status → `V0` stop, `V1` working, **`V2` = successfully grabbing an object**
  (i.e. the firmware detects a good vacuum seal — useful for pick verification!).
- Mechanical gripper variant (if ever fitted): `M232 V1/V0`, status `P232`.

> IMPORTANT: `P231 → V2` is a built-in grab-success signal. Use it in Phase 5/8 to verify a pick
> without vision. This is better than the report's truth-table guess.

## Physical model (from uArm Vacuum System User Guide, via report-3)
Underneath: air pump + solenoid valve + tubing + suction cup, 5V. The two-gCode API hides the
valve logic. Larger cup claimed up to ~1 kg; treat 0.7–1.0 kg as the claimed band.

## User-reported labels V1, V2 (the physical connectors on the shield)
These are the **hardware wiring connectors** for the vacuum subsystem (pump motor + solenoid),
NOT the serial `V1`/`V0` parameter. Likely: one connector = pump, one = valve/solenoid. Confirm by
photo + (unpowered) continuity trace before ever probing pins. Serial control is via M231 regardless.

## Safe test plan (Phase 5, after control works)
Preconditions: control wrapper validated, pump 5V path understood, tubing/cup inspected.
Test objects in ascending difficulty; record in the table below.

| Test | Command | Object | Expected | Actual | Pass/Fail | Notes |
|---|---|---|---|---|---|---|
| 1 | pump_on | scrap paper | lifts/holds | | | |
| 2 | pump_on | lightweight card | lifts | | | |
| 3 | pump_on | pawn (light chess piece) | lifts | | | |
| 4 | pump_on | knight/bishop | lifts | | | |
| 5 | pump_on | queen/king (tallest) | lifts | | | |
| 6 | release | any held | drops cleanly, no stick | | | |

Watch: pump overheating if stalled against sealed surface; incomplete release (valve not venting).

---
## TESTED WORKING 2026-07-04 (raw firmware v2, barrel power)
- Correct METAL pin logic: pump ON = D6(PUMP_EN)=HIGH, D5(VALVE_EN)=LOW; release = D6=LOW,
  D5=HIGH pulsed ~350ms then LOW. Raw fw `V1`/`V0`.
- Result: pump runs, **suction GRIPS paper/finger, releases cleanly with a distinct vent**. Confirmed.
- NOTE: Metal has NO electronic grab-detect (getPumpStatus returns only 0/1; the V2 "grabbing" state
  is MKII-only). => pick-success must be verified by VISION, not the pump signal.
- Requires barrel power (pump motor + pots on that rail). With barrel off, `V1` toggles the pin but
  the pump does not run.
- TODO (user requested): quantify max suction payload — suck object, hold against gravity, find limit
  (paper -> card -> flat tile -> 2x2 -> larger). Pairs with pick-and-place / a hanging-weight test.
