#!/bin/bash
# Waits for the uArm USB port to appear, then IMMEDIATELY flashes the safe-boot firmware,
# aiming to catch the optiboot bootloader window before the (bad) app firmware runs.
export PATH="/opt/homebrew/bin:$PATH"
PORT=/dev/cu.usbserial-AI04K0FK
ROOT=/Users/piousvir/developer/work/soltechinc/self_replicating/uarm-lego-builder
OUT="$ROOT/firmware_backups/build_safe_boot"
LOG="$ROOT/logs/flash_safe_$(date +%Y%m%d_%H%M%S).log"
echo "Watching for $PORT (barrel must stay UNPLUGGED)..." | tee "$LOG"
found=0
for i in $(seq 1 900); do
  if [ -e "$PORT" ]; then found=1; break; fi
  sleep 0.2
done
if [ "$found" != "1" ]; then echo "TIMEOUT: port never appeared." | tee -a "$LOG"; exit 1; fi
echo "Port detected -> flashing SAFE-BOOT firmware immediately..." | tee -a "$LOG"
arduino-cli upload -b arduino:avr:uno -p "$PORT" --input-dir "$OUT" -v 2>&1 | tail -18 | tee -a "$LOG"
rc=${PIPESTATUS[0]}
echo "upload rc=$rc  log=$LOG" | tee -a "$LOG"
exit $rc
