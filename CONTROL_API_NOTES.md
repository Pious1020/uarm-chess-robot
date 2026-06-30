# CONTROL API NOTES

## Status: pending Phase 2/3. Control path not yet selected.

## Planned safe primitives (wrapper interface — Phase 3)
```python
connect() / disconnect()
get_status() / get_position()
home_safe()
move_relative_small(dx, dy, dz)     # clamped to small delta
move_to_safe(x, y, z)               # clamped to workspace
pump_on() / pump_off() / release()
stop() / detach_servos()
```
All movement funcs enforce: workspace limits, speed limit, e-stop flag, logging, dry-run mode.

## SELECTED CONTROL PATH: raw uArm gCode over serial @ **115200**
Confirmed from `docs/uArm_gCode_Protocol_V1_EN.pdf` + UArmForArduino **v2.2.1** (uArm Metal, Genuino
Uno) + pyuarm source (`serial.Serial(baudrate=115200)`). This is Py3.13-native — no need for the
fragile 2017-era pyuarm. We drive the existing firmware directly (no reflash needed IF probe confirms
the GCode firmware is loaded).

### Wire format
- PC → arm: `#<seq> <GCODE> <PARAMS>\n`  (CAPS, space-separated, `\n`-terminated)
- arm → PC: `$<seq> OK [values]\n`  or  `$<seq> E<code>\n`
- `<seq>` is any PC-chosen integer, echoed back so replies can be matched.
- Errors: E20 unknown cmd · E21 param error · E22 address out of range.
- Timed feedback lines start with `@3` (enabled via M120).

### FULL COMMAND TABLE (from protocol.pdf)
**READ-ONLY / QUERY — safe, cannot move or actuate:**
| Cmd | Meaning | Reply |
|---|---|---|
| `P200` | servo angles | `$n OK B<b> L<l> R<r>` |
| `P201` | device name | `$n OK V...` |
| `P202` | hardware version | `$n OK V1.2` |
| `P203` | software version | `$n OK V3.2` |
| `P204` | API version | `$n OK V...` |
| `P205` | UID | `$n OK V...` |
| `P220` | current XYZ (mm) | `$n OK X.. Y.. Z..` |
| `P221` | current polar | `$n OK S.. R.. H..` |
| `P231` | pump status | `$n OK V0/1/2` (0 stop,1 on,2 grabbing) |
| `P232` | gripper status | `$n OK V0/1/2` |
| `P233` | limit switch | `$n OK V0/1` |
| `P240 N1` | digital IO read | `$n OK V0/1` |
| `P241 N1` | analog IO read | `$n OK V<adc>` |
| `M200` | is-moving? | `$n OK V0/1` |
| `M211 N0 A<addr> T<1/2/4>` | read EEPROM | `$n OK V<val>` |
| `M220 X Y Z` | XYZ→servo angles (calc only) | `$n OK B.. L.. R..` |
| `M221 B L R` | angles→XYZ (calc only) | `$n OK X.. Y.. Z..` |
| `M222 X Y Z P0/1` | reachable? (calc only) | `$n OK V0/1` |

**MOTION / ACTUATION — DO NOT SEND until SAFETY first-motion checklist met:**
| Cmd | Meaning |
|---|---|
| `G0 X Y Z F<mm/min>` | move to XYZ at speed F |
| `G201 S R H F` | polar move (stretch/rot/height) |
| `G202 N<0-3> V<0-180>` | move servo N to angle V |
| `G203` | **STOP moving** (use as software e-stop) |
| `G204 X Y Z F` | relative displacement |
| `M201 N<0-3>` | attach servo (energizes/holds) |
| `M202 N<0-3>` | detach servo (goes limp) |
| `M210 F<freq> T<s>` | buzzer |
| `M231 V1/V0` | **pump ON / OFF** (vacuum) |
| `M232 V1/V0` | gripper close/open |
| `M240 N<pin> V0/1` | set digital IO |
| `M212 ... V<val>` | **write EEPROM** (calibration — dangerous, gate hard) |
| `M120 V<s>` | enable timed Cartesian feedback |

### Servo IDs (from protocol coordinate diagram + M220 reply legend)
0 = bottom/base rotation · 1 = left (shoulder) · 2 = right (elbow) · 3 = hand/wrist.
Cartesian frame: origin at base; +Z up, +Y forward (reach), +X per diagram.

## Wrapper mapping (Phase 3 build)
| Safe primitive | gCode |
|---|---|
| get_position() | `P220` |
| get_servo_angles() | `P200` |
| get_status() | `P202/P203` + `M200` + `P231` |
| stop() | `G203` |
| detach_servos() | `M202 N0..N3` |
| home_safe() | `G0 X0 Y150 Z150 F<slow>` (pyuarm reset default — VERIFY reachable via M222 first) |
| move_relative_small() | `G204` clamped to small delta + slow F |
| move_to_safe() | `G0` clamped to workspace + slow F |
| pump_on()/off() | `M231 V1` / `M231 V0` |

## Command test table (fill during Phase 3, non-motion first)
| Command | Expected | Actual | Risk | Keep/Reject |
|---|---|---|---|---|
| `#1 P202` HW ver | `$1 OK V..` | (probe) | none | |
| `#5 P220` position | `$5 OK X.. Y.. Z..` | (probe) | none | |

## Validate NON-movement FIRST
P-series queries + M200/M222 (reachability check) before ANY G-code or M2xx actuation.

---
## ACTUAL CONTROL PATH ADOPTED (2026-07-03): RAW slew-limited firmware
Stock gCode P200/P220 return STORED (mCurAngle) not live feedback, and moveTo trusts missing
external-EEPROM calibration (caused a stall). So we control via custom `firmware_src/uarm_raw` v2:
- `W <n> <us>`: attach+ramp servo n toward pulse us (slew ~200us/s; clamps 500-2500, hand 600-2400).
- `R`: live raw ADC (0-1023) per joint — true position (requires BARREL power for pot Vref).
- `D <n>` / `D`: detach one/all (limp = soft e-stop). `V 0/1`: vacuum. `Z`: beep.
Bring-up plan: characterize us<->ADC per servo (scripts/characterize_servo.py), find safe travel,
fit linear angle map, THEN optionally reintroduce Cartesian IK with a correct calibration.
Wrist (servo3) has the vacuum tube — minimal rotation only.
