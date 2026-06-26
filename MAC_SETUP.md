# MAC SETUP

## Confirmed environment (2026-07-03)
- macOS 26.5.1 (25F80), Apple M3 Pro, arm64
- Python 3.13.7 at `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3`
- Homebrew 6.0.5 at `/opt/homebrew`
- FTDI serial works natively — port `/dev/cu.usbserial-AI04K0FK` appears with no driver install.

## Planned project Python environment (venv, isolated)
```bash
cd uarm-lego-builder
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install pyserial            # Phase 2 (serial probe + raw GCode control)
# Phase 7+:
# pip install opencv-python numpy
```
> Rationale: keep legacy/experimental deps out of the system Python. pyuarm itself is 2017-era and
> may NOT install cleanly on 3.13 — if we need it, we isolate further or use raw serial instead.

## Serial notes (macOS)
- Always use the **`cu.`** device (`/dev/cu.usbserial-AI04K0FK`), not `tty.` — `cu` = call-out,
  non-blocking, correct for talking to a device. `tty.` blocks waiting for DCD.
- Opening the port **asserts DTR → resets the Uno-style board**. See SAFETY.md: probe with servo
  power UNPLUGGED the first time.

## Tools NOT yet installed (install when a phase needs them)
- `arduino-cli` (`brew install arduino-cli`) — only if we must inspect/back-up/flash firmware.
- `avrdude` (`brew install avrdude`) — for firmware read-out/backup before any flash.

## Camera / Continuity
- iPhone can act as a webcam via Continuity Camera (AVFoundation device index).
- Dedicated iPhone 13 Pro (iPhone14,2) to be mounted overhead for the vision rig (Phase 7).
