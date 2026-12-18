> NOTE: project pivoted to CHESS (2026-07-04). The arm/firmware/control content below still
> applies; the application layer is now chessbot/ (not LEGO). See HANDOFF.md.

# LIMITATIONS (living — honest)

## Hardware (expected, to be measured)
- Hobby-class arm: backlash + limited repeatability (Swift successor was only ~5mm; Metal repeatability
  never clearly published). True LEGO press-fit tolerance (<~0.5mm) likely NOT met → press-fit at
  risk. To be quantified in Phase 6.
- Suction end-effector: good for flat/light picks; stud-precise insertion + press force is doubtful.
- Legacy stack (pyuarm/ROS) is 2017-era Python-2.7-ish; may not run on Py3.13 → may fall back to raw
  serial.
- No firmware backup guaranteed possible on Uno bootloader (document if not).

## Known-unknowns
- Current firmware identity, calibration state, power rating, exact pin map — pending Phase 1-2.

## Adaptation options if press-fit fails (D-005)
sort/place demo · Duplo scale · alignment jigs/funnels · compliant end-effector · human-assisted press
· use arm as instruction-following demonstrator rather than full assembler.
