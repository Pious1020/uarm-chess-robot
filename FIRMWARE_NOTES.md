# FIRMWARE NOTES

## Status: UNKNOWN which firmware is currently on the board. Phase 2 probe will tell us.

## Candidate firmwares (uArm Metal, from UArmForArduino history)
- **GCode Protocol firmware** (release tagged ~2.2.1) — talks GCode-style over serial @ likely 115200.
  Preferred target because it maps cleanly to a raw-serial Python wrapper.
- **RemoteControl / Standard sketch** — original getting-started firmware; 3 modes (MouseControl,
  Calibration, Learning). May move servos to home on boot.
- **Learning-mode firmware** — D4/D7 record/replay, EEPROM save (17s RAM @ 50ms sampling).

## Boot behavior warnings (report-3 troubleshooting)
- Continuous tone on power-up = board not programmed properly.
- Servo overheating / locked home after calibration = misassembly or bad calibration → power off.
- On reset (serial open toggles DTR), firmware setup() runs → may attach + home servos → MOTION.
  → First probe with servo power UNPLUGGED (see SAFETY / USB_SERIAL_DISCOVERY).

## Firmware backup / flash policy
- KEEP existing firmware if it talks to us (avoid flashing entirely).
- If flash needed: `avrdude` read-out backup first (`-U flash:r:backup.hex:i`), verify, document
  rollback .hex, get human OK. Uno bootloader read-out may or may not succeed — document if it can't.

## CONFIRMED from cloned repo (not yet from the board itself)
- Target library: **UArmForArduino v2.2.1**, `architectures=avr`, board = **Genuino/Arduino Uno**.
- Protocol: **uArm gCode** (see docs/uArm_gCode_Protocol_V1_EN.pdf + CONTROL_API_NOTES.md).
- Baud: **115200** (pyuarm `serial.Serial(baudrate=115200)`).
- Query firmware identity live (read-only, safe): `#1 P202` (HW), `#2 P203` (SW), `#4 P205` (UID).

## To fill after probe (Phase 2 run)
- [ ] Does the board respond to gCode `P` queries at 115200? (→ GCode firmware present, no reflash)
- [ ] Firmware SW version string (from P203)
- [ ] Whether firmware moves on boot (observe with servo power UNPLUGGED = safe to learn this)
- [ ] Calibration state (later, via M211 EEPROM read)

## RESOLVED 2026-07-03 — firmware flashed & verified
- Prior firmware: generic "8 channel Servo test" sketch (not uArm). Backed up to firmware_backups/.
- Flashed: UArmForArduino Metal.ino (gCode fw). Board now reports **SW V2.2.3, HW V2.1, API V2.2.3**.
- Boot behavior: setup() runs moveTo(0,150,150) then prints `@1` ready → ARM MOVES TO HOME ON EVERY
  RESET/PORT-OPEN. Keep workspace clear whenever connecting.
- Verified live: P220 position, P200 servo angles, P221 polar, P231 pump all reply correctly.
- Quirk: M200 (is-moving) returns E20 (unimplemented in this fw) → track motion via position polling.
- Calibration OFF ~17mm (P220 Y=133 vs home 150). Recalibration needed for precision (Phase 6).
