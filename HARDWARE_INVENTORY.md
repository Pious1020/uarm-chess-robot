# HARDWARE INVENTORY

## A. Host computer (CONFIRMED via live discovery 2026-07-03)
| Attribute | Value |
|---|---|
| Model | Apple Silicon Mac, **M3 Pro** |
| Arch | arm64 |
| macOS | 26.5.1 (25F80) |
| Python | 3.13.7 |
| Homebrew | 6.0.5 |
| Free disk | ~205 GB |
| Cameras seen | FaceTime HD (built-in), iPhone Continuity Camera |

## B. Controller board (CONFIRMED via USB probe)
| Attribute | Value | Source |
|---|---|---|
| Board type | uDuino (Arduino Uno compatible) | report-3 |
| USB-UART chip | FTDI **FT232R** | `ioreg` USB Product Name = "FT232R USB UART" |
| VID:PID | **0x0403 : 0x6001** (1027 : 24577) | `ioreg` |
| USB serial | **AI04K0FK** | `ioreg` |
| macOS device | `/dev/cu.usbserial-AI04K0FK` (+ tty. variant) | `ls /dev/cu.*` |
| Driver | native macOS AppleUSBFTDI (no install needed) | port present without action |
| Bus path | Genesys Logic USB2.1 hub → FTDI | `ioreg` |

> NOTE: report-3 flagged a known trap — some uArm units enumerate as "Arduino Mega 2560 R3 (CDC ACM)"
> instead. THIS unit is unambiguously the FTDI/FT232R Uno-style path (0403:6001). Good — matches the
> original Getting-Started assumptions, not the ROS-README CDC-ACM edge case.

## C. Arm mechanics (from research — NEEDS PHYSICAL CONFIRMATION)
Expected per uArm Metal spec:
- 4-axis parallel-linkage arm, end-effector stays parallel to base.
- **3 base digital servos** (bottom/left/right) + **1 mini servo** (hand/wrist).
- Reach 70–340 mm, 180° working range.
- Vacuum system: pump + solenoid valve + tubing + suction cup. Lift claim ~0.7–1.0 kg.

## D. PHYSICAL INSPECTION — labels & condition (TO FILL with user + photos)
User reports visible markings: **M1, M2, M3, V1, V2**. Hypothesis mapping (VERIFY, do not act on):

| Label | Hypothesized function | Confidence | How to verify |
|---|---|---|---|
| M1 | Bottom/base rotation servo | Low | Move-one-servo test in Phase 4 + photo of wiring |
| M2 | Left (shoulder) servo | Low | same |
| M3 | Right (elbow) servo | Low | same |
| V1 | Vacuum pump line | Low | Vacuum guide truth table (Phase 5) |
| V2 | Vacuum solenoid valve line | Low | same |
| (hand) | Mini wrist servo | Low | Phase 4 |

### Physical items still to document (photos → photos/)
- [ ] Power supply: voltage/current rating printed on the brick.
- [ ] Whether power barrel is currently plugged into the shield.
- [ ] Servo condition (any looseness, grinding when moved BY HAND while UNPOWERED).
- [ ] Vacuum tubing integrity + suction cup condition (cracks, hardening).
- [ ] Any physical D4 / D7 buttons on the shield (learning-mode buttons).
- [ ] Overall mechanical binding when gently articulated by hand, unpowered.

## E. Peripherals owned (user-reported)
- Breadboard + basic electronic components (for pin probing / logic-level checks later).
- Basic soldering capability.
- iPhone 13 Pro dedicated as camera (iPhone14,2). (Continuity cam currently showing is a different
  iPhone — confirm which device is the dedicated one for vision rig.)
- Comfortable disassembling/reassembling the arm.

## Next physical action requested from user
See PROJECT_STATE + handover: photos of (1) power supply label, (2) controller shield showing
M1/M2/M3/V1/V2 and D4/D7, (3) vacuum pump/valve/tubing, (4) whether power barrel is connected.

## Physical constraints learned during bring-up (2026-07-03)
- **Servo 3 (hand/wrist) carries the VACUUM TUBE.** Rotating it winds/strains the tube. Keep wrist
  rotations small; user detached the tube during characterization. Do NOT do full wrist sweeps with
  the tube attached.
- Servo motion via raw `writeMicroseconds` is FAST (full slew). Bring-up firmware now slew-rate
  limits all moves (~200 us/s) so nothing jumps. See firmware_src/uarm_raw (v2).
- Feedback ADC baseline (barrel ON, arm rested): rot~327 left~465 right~93 hand~464 (10-bit).
