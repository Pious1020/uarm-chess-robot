/*
 * uarm_safe_boot.ino  —  SAFE-BOOT uArm Metal gCode firmware
 * Based on UArmForArduino Metal.ino (gCode fw v2.2.x) with ONE safety change:
 *   - REMOVED the setup() moveTo(0,150,150) that stalled a servo when calibration is off.
 *   - Servos are DETACHED right after init, so the arm boots LIMP and moves NOTHING
 *     until a deliberate serial command attaches a servo / issues a move.
 * Everything else (gCode serial protocol, queries, pump, buttons) is unchanged.
 * Full gCode command set still works: e.g. #1 P220 (position), #2 M201 N0 (attach), G0/G202 moves.
 */
#include "uArm.h"

#define USE_SERIAL_CMD  1

unsigned long tickStartTime = millis();
static void Init();

void setup()
{
    Serial.begin(115200);
    Init();                 // attaches servos + reads angles; issues NO move

    // SAFETY: go limp immediately. No moveTo here (that was the stall cause).
    detachServo(0);
    detachServo(1);
    detachServo(2);
    detachServo(3);

    Serial.println("@1");   // report ready (limp, awaiting commands)
}

void loop()
{
    run();
}

void tickTimeOut() {}

////////////////////////////////////////////////////////////
// DO NOT EDIT (verbatim from Metal.ino)
static void Init()
{
    uArmInit();
    service.init();
#if USE_SERIAL_CMD == 1
    serialCmdInit();
#endif
}

void run()
{
#if USE_SERIAL_CMD == 1
    handleSerialCmd();
#endif
    manage_inactivity();
}

void tickTaskRun()
{
    tickTimeOut();
    buttonPlay.tick();
    buttonMenu.tick();
#ifdef MKII
    ledRed.tick();
    service.btDetect();
#endif
}

void manage_inactivity(void)
{
#if USE_SERIAL_CMD == 1
    getSerialCmd();
#endif
    service.run();
    if(millis() - tickStartTime >= TICK_INTERVAL)
    {
        tickStartTime = millis();
        tickTaskRun();
    }
}
