# Phase 1: Hardware Inventory & Mac Discovery

## Goal
Identify physical arm, controller, host, connected devices — without moving the robot.

## Work Completed
Live read-only host + USB + camera discovery. Built HARDWARE_INVENTORY, MAC_SETUP, USB_SERIAL_DISCOVERY.

## Evidence Collected
- Host: macOS 26.5.1 (25F80), Apple M3 Pro arm64, Python 3.13.7, Homebrew 6.0.5, ~205GB free.
- Controller: FTDI FT232R USB UART, VID:PID 0x0403:0x6001, serial AI04K0FK, via GenesysLogic hub.
- Serial port: /dev/cu.usbserial-AI04K0FK (native macOS driver, no install).
- Cameras: FaceTime HD + iPhone Continuity.
- Deps gap: no pyserial, no opencv, no arduino-cli.

## Commands / Tests Run
sw_vers, uname -m, sysctl cpu, ls /dev/cu.*, ioreg -p IOUSB, system_profiler SPUSB/SPCamera,
python3/pip3/brew version checks. All read-only (TEST_LOG #1-3).

## Results
Controller unambiguously the FTDI/Uno path (not the CDC-ACM Mega trap). Comms path is clear.

## Files Created or Updated
HARDWARE_INVENTORY.md, MAC_SETUP.md, USB_SERIAL_DISCOVERY.md, PROJECT_STATE.md, TEST_LOG.md.

## Risks Found
Opening the FTDI port resets the Uno → firmware may home servos → motion risk even on a "read-only"
probe. Mitigation: probe with servo power barrel unplugged (D-004).

## Decisions Made
D-004 (motion-free probe), reinforced D-003 control order.

## Blockers
Physical labels (M1/M2/M3/V1/V2, D4/D7), power-supply rating, servo/vacuum condition — need user photos.

## Acceptance Criteria Status
Hardware inventory ✅ · Mac documented ✅ · Serial device identified ✅ · No movement ✅.

## Next Phase Readiness
Ready for Phase 2 (probe) once user unplugs servo power + grants go-ahead.

## Tasks Created for Smaller Agents
None yet.

## Human Actions Needed
Photos of shield/power/vacuum; unplug servo power barrel for motion-free probe; confirm vision iPhone.
