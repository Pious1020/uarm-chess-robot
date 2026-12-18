# Phase 2: USB/Serial/Firmware Discovery

## Goal
Identify comms path + firmware without unsafe commands; establish a safe control method.

## Work Completed
Read-only serial probe (silence at all bauds); avrdude identify (ATmega328P, optiboot STK500v1 @115200);
full flash+EEPROM BACKUP; string analysis identified a generic "8 channel Servo test" sketch (not uArm)
with leftover uArm firmware fragments. Extracted the complete uArm gCode protocol from protocol.pdf.
Flashed uArm gCode firmware (worked: SW V2.2.3), then after a boot-move stall incident replaced it with
a custom limp-boot RAW slew-limited firmware.

## Evidence
logs/serial_probe_*, avrdude_*, flash_*; firmware_backups/*.hex; docs/uArm_gCode_Protocol_V1_EN.pdf.

## Results
Comms fully understood (raw serial @115200). Original firmware preserved. Safe control path = custom
raw firmware (boots limp, live ADC, slew-limited).

## Risks Found
Stock gCode moveTo-on-boot + missing calibration => servo stall/overheat. USB can power servos enough
to strain with barrel out. (L-003)

## Decisions
Adopt custom raw firmware over stock gCode for uncalibrated bring-up (feedback + no auto-move).

## Blockers
None (resolved in-session).

## Acceptance Criteria Status
Comms path understood ✅ · firmware status documented ✅ · safe control method selected ✅.

## Next Phase Readiness
Ready (control established).
