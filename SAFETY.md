# SAFETY

Governing document. Read before any serial write, movement, suction, probing, or firmware action.

## Emergency stop plan (physical)
1. **Primary E-STOP:** unplug the arm's **power supply barrel jack** (kills servo power instantly).
   Keep this within arm's reach at all times during any powered test.
2. **Secondary:** unplug the USB cable at the Mac (stops new commands; servos may hold last pose).
3. **Software:** `stop()` / `detach_servos()` in the wrapper releases servo hold (arm goes limp —
   support it first so it doesn't drop).
4. Keep one hand free and never place fingers between the linkage bars during motion.

## Standing rules (from prime directive)
- Assume the arm can move unexpectedly the instant it is powered / a servo is attached.
- Clear workspace: no hands, face, cables, chess pieces, pets, or liquids in the arm's 340 mm reach sphere.
- No full-speed / full-range motion until low-power, low-range motion is validated.
- Never guess power/motor/vacuum pins — identify from markings, docs, or safe software queries.
- Do not flash firmware until current firmware + board identity + rollback path are documented.
- Treat all legacy code as untrusted until inspected. No un-reviewed internet scripts.
- Log every command: timestamp, command, expected, actual, risk level, rollback.

## Stop conditions (halt immediately, unplug power, document)
Unexpected motion · overheating servo · grinding/buzzing/binding · cable pull · burning smell ·
smoke/spark · repeated command failure · position mismatch vs command · anything unpredictable.

## Firmware-flash gate
Flashing is BLOCKED until ALL true:
- [ ] Current firmware identified (which sketch/version).
- [ ] Board fully identified (Uno-compatible, bootloader intact).
- [ ] Backup attempted (or explicitly documented as impossible — FT232R/Uno AVR can often be
      read out via `avrdude -U flash:r:backup.hex:i`; verify before relying on it).
- [ ] Rollback plan written (the exact known-good .hex to restore).
- [ ] Explicit human confirmation obtained.

## FIRST-MOTION CHECKLIST (Phase 4 gate — do not move until every box is checked)
- [ ] Arm on stable, flat surface, bolted/weighted or held so it cannot tip.
- [ ] 340 mm-radius workspace fully cleared.
- [ ] Power supply verified (correct voltage/rating — see HARDWARE_INVENTORY power row).
- [ ] Power barrel within immediate reach for E-STOP unplug.
- [ ] USB cable secure and strain-relieved.
- [ ] Human hands, face, loose clothing clear.
- [ ] Wrapper in place with workspace + speed limits + dry-run tested.
- [ ] Command MEANING confirmed against protocol doc (we know exactly what will move and how far).
- [ ] Motion magnitude = smallest possible; speed = minimum.
- [ ] Logging enabled to TEST_LOG.md + logs/.
- [ ] A second person present OR a clear solo abort routine rehearsed.

## Vacuum / pump safety
- Do not run the pump until control line + 5V power path are understood (Phase 5).
- Pump running dry (no load) is generally fine briefly; do not stall it against a sealed surface
  for long periods. Watch for pump overheating.

## Current status
No power-on motion attempted. Arm is connected via USB only (data). Whether servo power (barrel)
is connected is UNKNOWN — treat as if it could be live.

## UPDATE 2026-07-03 — firmware boot-move hazard (post-incident)
- The stock Metal.ino gCode firmware MOVES TO HOME on every boot/reset/port-open. With wrong
  calibration this STALLS a servo (buzz, overheat risk, tip below base). Happened once; recovered.
- USB 5V alone can power the servos enough to keep a stalled servo straining even with the power
  barrel unplugged. THE definitive stop is to remove ALL power: unplug USB **and** barrel.
- MITIGATION IN PLACE: we now run `firmware_src/uarm_safe_boot` which boots with servos DETACHED
  (limp) and moves nothing until commanded. Keep this as the standing firmware.
- Rule: NEVER issue a Cartesian moveTo until calibration is validated. Prefer per-servo angle moves
  (G202) at mid-range angles + low speed first. Always keep a hand near the power for E-stop.
