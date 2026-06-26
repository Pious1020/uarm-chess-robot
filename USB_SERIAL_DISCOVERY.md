# USB / SERIAL DISCOVERY

## Status: Phase 1 USB identity DONE. Phase 2 serial probe PENDING (safety-gated).

## USB identity (CONFIRMED)
```
USB Product Name = "FT232R USB UART"
USB Vendor Name  = "FTDI"
idVendor  = 1027    (0x0403)
idProduct = 24577   (0x6001)
Serial    = AI04K0FK
Device    = /dev/cu.usbserial-AI04K0FK   (also /dev/tty.usbserial-AI04K0FK)
Topology  = GenesysLogic USB2.1 Hub -> FT232R
```
Interpretation: uDuino / Arduino-Uno-class board via FT232R. Matches original Getting-Started docs.
NOT the CDC-ACM Mega variant. No driver install required on macOS 26.

## Baud rate (CONFIRMED from repos)
**115200** — matches UArmForArduino v2.2.1 gCode firmware and pyuarm (`baudrate=115200`). Probe
tries 115200 first, then 9600/others only as fallback if garbage. Read-only queries to try after
banner: `#1 P202` / `#2 P203` (see CONTROL_API_NOTES for the full safe query set).

## SAFETY GATE before running the probe
Opening this FTDI port toggles DTR and RESETS the board. On reset, whatever firmware is loaded
runs its setup() — which for RemoteControl/GCode firmware may **attach servos and move to a home
pose**. Therefore:

**First serial probe MUST be done with the servo POWER BARREL UNPLUGGED (USB only).**
The uDuino logic runs off USB 5V; the servos run off the barrel. No barrel power = no motion,
but we can still read the boot banner and identify firmware. This is the whole point of the
read-only probe.

## What the probe will tell us
- Whether firmware prints an identifiable banner/version on boot.
- Which baud rate produces clean text.
- Whether it speaks GCode (`ok`/`$`) vs a custom protocol vs silence.
- This selects the Phase 3 control path (pyuarm vs raw GCode vs reflash).

## Results log
(to be appended by scripts/serial_probe_readonly.py → logs/serial_probe_<timestamp>.log)

_None yet — probe not run (awaiting user to unplug servo power barrel + grant go-ahead)._
