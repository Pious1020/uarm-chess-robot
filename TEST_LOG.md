# TEST LOG

Every command that touches hardware. Columns: timestamp · command · expected · actual · risk · rollback

| # | Timestamp | Command | Expected | Actual | Risk | Rollback |
|---|---|---|---|---|---|---|
| 1 | 2026-07-03 | `sw_vers`,`uname -m`,`ls /dev/cu.*` (host discovery) | env info | macOS 26.5.1, M3 Pro, port found | none | n/a |
| 2 | 2026-07-03 | `ioreg -p IOUSB -l` | USB IDs | FT232R 0403:6001 AI04K0FK | none (read) | n/a |
| 3 | 2026-07-03 | `system_profiler SPCameraDataType` | cameras | FaceTime + iPhone | none | n/a |

No serial writes, no port opens, no movement, no suction, no flashing yet.

## Pending (do NOT run until SAFETY gate met)
- serial_probe_readonly.py — open port read-only. GATE: servo power barrel unplugged.

## 2026-07-03 Phase 2 hardware session (barrel PLUGGED, workspace cleared, user GO)
| # | Command | Expected | Actual | Risk | Rollback |
|---|---|---|---|---|---|
| 4 | serial_probe_readonly.py (read-only, 6 bauds) | banner/gcode reply | SILENCE all bauds; arm still & silent | low | n/a (read-only) |
| 5 | avrdude -c arduino -n (identify) | chip id | ATmega328P sig 1E950F, optiboot STK500v1 FW4.4, 115200 OK | low (bootloader, no app run) | n/a |
| 6 | avrdude flash:r + eeprom:r (BACKUP) | dump firmware | flash 32KB + eeprom 1KB saved to firmware_backups/ | none (read) | these ARE the rollback |
| 7 | strings on flash.bin | identify fw | "8 channel Servo test!" (active) + leftover uArm fmt strings (B%f L%f R%f, X%f Y%f Z%f, S%f R%f H%f) | none | n/a |

FINDING: Board runs a generic "8 channel Servo test" sketch, NOT uArm firmware. Hardware healthy
(MCU/bootloader/serial/reset all OK). Full flash+eeprom backup captured → flashing uArm gCode
firmware v2.2.1 is now reversible.

## 2026-07-03 INCIDENT: boot-move servo stall + recovery
| # | Command | Expected | Actual | Risk | Rollback |
|---|---|---|---|---|---|
| 8 | flash Metal.ino gCode fw | working control | FLASHED OK; SW V2.2.3; queries all reply | med | flash_backup_*.hex |
| 9 | (firmware boot) moveTo(0,150,150) | move to home | STALL: bad calib → servo driven past limit → buzz loop, tip below base, brief left move; persisted after barrel unplug (USB powers servos) | HIGH (servo overheat) | kill all power |
| 10 | RECOVERY | stop + safe fw | User killed USB power (all off), servo cooled. Built + compiled firmware_src/uarm_safe_boot (no boot move, detachServo 0-3 => limp boot). Flashing via wait_and_flash_safe.sh (barrel OUT). | low (flash w/ no servo power) | flash_backup_*.hex |

LESSON L-003 recorded. See SAFETY.md updated boot-safety rule.
