# CALIBRATION LOG

## Status: initial per-joint us<->ADC characterization DONE (2026-07-03, raw firmware v2, supervised).
Robot control is in raw pulse-width space (no uArm-firmware Cartesian yet). Feedback = raw ADC
(requires barrel power). See scripts/characterize_servo.py + calibration/*.json + logs/characterize_*.

## Per-joint results (10-bit ADC; slew-limited moves)
| Servo | Joint | PWM pin | ADC pin | us explored | ADC range | slope ADC/us | Quality | Notes |
|---|---|---|---|---|---|---|---|---|
| 0 | rot (base) | D11 | A2 | 1150–1850 | 259–444 | 0.264 | CLEAN/linear | horizontal; low risk; more travel available |
| 1 | left (shoulder) | D13 | A0 | 1300–1700 | 306–399 | 0.233 | CLEAN/linear | lifts arm; support during attach |
| 2 | right (elbow) | D12 | A1 | 1300–1700 | 270–338 | 0.107 | NOISY | response FLATTENS above ~1550us; backlash/hysteresis; keep 1300–1550 reliable |
| 3 | hand (wrist) | D10 | A3 | 1440–1560 | 54–61 | ~0.058 | OPEN-LOOP | ADC does NOT track rotation; small pulse = HUGE rotation; carries tube+cable → minimize use |

## Provisional SAFE operating envelopes (conservative; extend only under supervision)
- rot   : 1150–1850 us (proven). Likely extendable toward 900–2000 (low risk) later.
- left  : 1300–1700 us (proven). Extend with arm supported.
- right : 1300–1550 us (reliable region; above 1550 ADC flattens = approaching limit/linkage).
- hand  : AVOID powered moves until cable managed; if needed, tiny deltas around 1500 only, open-loop.

## Center (1500 us) landing ADC (approx, hysteresis present)
rot~364, left~350, right~270–330 (hysteretic), hand~55.

## What this enables
Normalized joint control: map a commanded fraction/angle -> us within the safe envelope, move via the
slew-limited firmware, and (for rot/left/right) verify with live ADC. Elbow needs backlash-aware
handling; wrist is open-loop.

## Still TODO (needs supervised hardware time)
- Extend rot/left/right ranges to find true mechanical limits (watch for stall via ADC-not-responding).
- Quantify repeatability: command a us, detach/reattach, re-measure ADC drift (Phase 6).
- Decide angle convention + build forward/inverse map from us<->ADC<->physical angle (needs a protractor
  or known reference poses from the operator).
- Map the parallel-linkage geometry to Cartesian (or keep joint-space + vision closed loop for LEGO).

---
## Repeatability (Phase 6) — 2026-07-04, 5 cycles home<->test (closed-loop joints)
| Joint | mean ADC @home | std | peak-to-peak | ~us p2p |
|---|---|---|---|---|
| rot   | 352.0 | 1.79 | 5 ADC | ~19us |
| left  | 336.0 | 4.34 | 12 ADC | ~52us |
| right | 333.2 | 0.98 | 3 ADC | ~28us |
Good for a hobby arm. VERY rough physical estimate: base full range ~604 ADC ~ 180deg -> 1 ADC ~0.3deg;
std 1.8 ADC ~0.5deg; at ~200mm reach ~1.8mm. Shoulder worse (~4 ADC). => placement-in-zone realistic;
LEGO press-fit (~0.5mm) QUESTIONABLE without vision closed-loop / jigs. Matches research prediction.
(saved calibration/repeatability.json)

## Hand-taught feasible envelope (Phase 6) — 2026-07-04, servos LIMP (see N-001, safe_range.json)
| Joint | full ADC | safe ADC | span | note |
|---|---|---|---|---|
| rot   | 46..650 | 64..632 | 604 | wide/clean |
| left  | 72..651 | 89..634 | 579 | wide/clean |
| right | 6..152  | 10..148 | 146 | NARROW + SUSPECT |
| hand  | 47..48  | -       | ~0  | open-loop |

### ELBOW ANOMALY (needs investigation)
Servo 2 (right/A1) read **6..152 limp (hand-taught)** but **270..338 driven (characterization)** —
non-overlapping ranges for the same sensor. Hypotheses: (a) low-res elbow pot, (b) limp vs loaded
mechanical difference, (c) parallel-linkage coupling (elbow pose depends on shoulder), (d) intermittent
wiring. IMPACT: elbow Z-position is currently the least trustworthy axis. TODO: with shoulder HELD at a
fixed angle, re-sweep elbow driven + limp and compare; check A1 wiring/connector.

---
## Shoulder RE-CALIBRATED to correct region + closed-loop working — 2026-07-04
- ROOT CAUSE of repeated table-dives: shoulder was characterized in the CENTER region (us~1300-1700,
  adc 306-399) which is the UNDER-TABLE region. Real clearing/working region is HIGH pulse.
- Fix: (a) firmware HARD FLOOR US_FLOOR[1]=2050us (shoulder can't be commanded below -> can't dip;
  no host bug can override); (b) closed_loop.py `_interp` now EXTRAPOLATES (was clamping); (c) SAFE_US[1]
  set to (2050,2350); (d) re-characterized shoulder in the up region.
- New shoulder map: **us 2050-2350 -> adc 508-582, slope 0.247 (clean)**. Clearing pose ~adc 529 (us~2164).
- Attach-in-place + floor: attaching the shoulder now LIFTS it up out from under the table (safe dir).

### Closed-loop positioning result (base + shoulder, correct region)
| Joint | target | achieved | err | repeat std |
|---|---|---|---|---|
| base | 400 | 399/398/398 | <=2 | 0.47 ADC |
| base | 350 | 348/349 | <=2 | 0.50 ADC |
| shoulder | 570 | 572/570/572 | <=2 | 0.94 ADC |
| shoulder | 545 | 545/545 | 0 | 0.00 ADC |
=> ~0.5-1 ADC repeatability (~0.5mm tip). Placement realistic; press-fit marginal. Base+shoulder are
now reliable closed-loop axes. Elbow still open-loop/unreliable (Z axis weak). Wrist open-loop.
