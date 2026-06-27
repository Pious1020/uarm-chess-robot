/*
 * uarm_raw.ino v2 — standalone RAW firmware for uArm Metal WITH SLEW-RATE LIMITING.
 * NO uArm library / NO calibration. Direct servo control (ramped, never jumps) + live raw ADC.
 * Boots with all servos DETACHED (limp) => zero motion on power-up/reset.
 *
 * Slew limit: W sets a TARGET pulse; the loop moves the actual pulse toward it by RAMP_STEP us
 * every RAMP_MS ms (~200 us/s default) so all motion is slow & controllable. Only exception is the
 * unavoidable initial snap to the Servo library's ~1500us default on first attach — so position the
 * big (left/right) joints near center BY HAND before attaching.
 *
 * Pin map (METAL): servos rot=D11 left=D13 right=D12 hand=D10 ;
 *                  feedback pots rot=A2 left=A0 right=A1 hand=A3 ;
 *                  pump_en=D6 valve_en=D5 ; buzzer=D3.
 *
 * Serial 115200, newline-terminated:
 *   R            -> "R rot=.. left=.. right=.. hand=.. att=b3b2b1b0 cur=.. tgt=.."  (live)
 *   W <n> <us>   -> attach servo n if needed; ramp toward <us> (clamped to servo range)
 *   D <n>        -> detach servo n (limp).   D  -> detach ALL (soft e-stop)
 *   P <n>        -> report just servo n's current us + its ADC
 *   V <0|1>      -> vacuum off/on   ;   Z -> buzzer beep
 */
#include <Servo.h>

const uint8_t SERVO_PIN[4] = {11, 13, 12, 10};   // rot, left, right, hand
const uint8_t ADC_CH[4]    = {2,  0,  1,  3};    // A2, A0, A1, A3
const int US_MIN[4] = {500, 500, 500, 600};
const int US_MAX[4] = {2500,2500,2500,2400};
// HARD SAFETY FLOOR per joint (us): firmware refuses to command below this, so no host-side bug can
// drive a lifting joint into the table. servo1(shoulder): >=2050us keeps the tip clear of the table
// (clearing pose ~2164us=adc529; under-table ~1700us=adc399). Adjust deliberately only after re-cal.
const int US_FLOOR[4] = {500, 2050, 500, 600};
const uint8_t PUMP_EN = 6, VALVE_EN = 5, BUZZER = 3;

const int RAMP_STEP = 2;             // us per tick
const unsigned long RAMP_MS = 10;    // tick interval -> ~200 us/s

Servo servo[4];
bool attached[4] = {false,false,false,false};
int  curUs[4]    = {1500,1500,1500,1500};
int  tgtUs[4]    = {1500,1500,1500,1500};
unsigned long lastRamp = 0;

int adc(int i){ return analogRead(ADC_CH[i]); }

void reportADC() {
  Serial.print("R rot="); Serial.print(adc(0));
  Serial.print(" left="); Serial.print(adc(1));
  Serial.print(" right=");Serial.print(adc(2));
  Serial.print(" hand="); Serial.print(adc(3));
  Serial.print(" att="); for (int i=3;i>=0;i--) Serial.print(attached[i]?'1':'0');
  Serial.print(" cur="); for (int i=0;i<4;i++){ Serial.print(curUs[i]); Serial.print(i<3?',':' '); }
  Serial.print("tgt="); for (int i=0;i<4;i++){ Serial.print(tgtUs[i]); Serial.print(i<3?',':' '); }
  Serial.println();
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_EN, OUTPUT);  digitalWrite(PUMP_EN, LOW);
  pinMode(VALVE_EN, OUTPUT); digitalWrite(VALVE_EN, LOW);
  pinMode(BUZZER, OUTPUT);   digitalWrite(BUZZER, LOW);
  Serial.println("RAW v2 READY (limp, slew-limited)");
}

String buf;
void handle(String s) {
  s.trim();
  if (s.length()==0) return;
  char c = s.charAt(0);
  if (c=='R') { reportADC(); return; }
  if (c=='Z') { digitalWrite(BUZZER,HIGH); delay(80); digitalWrite(BUZZER,LOW); Serial.println("OK beep"); return; }
  if (c=='V') {
    int v=(s.length()>1)?s.substring(1).toInt():0;
    if (v) { digitalWrite(PUMP_EN,HIGH); digitalWrite(VALVE_EN,LOW); }        // METAL: pump ON, valve closed (hold)
    else   { digitalWrite(PUMP_EN,LOW);  digitalWrite(VALVE_EN,HIGH); delay(350); digitalWrite(VALVE_EN,LOW); } // vent to release, then de-energize
    Serial.print("OK pump="); Serial.println(v?1:0); return;
  }
  if (c=='P') { int n=s.substring(1).toInt(); if(n<0||n>3){Serial.println("ERR n");return;} Serial.print("P "); Serial.print(n); Serial.print(" cur="); Serial.print(curUs[n]); Serial.print(" tgt="); Serial.print(tgtUs[n]); Serial.print(" adc="); Serial.println(adc(n)); return; }
  if (c=='D') {
    if (s.length()==1) { for(int i=0;i<4;i++){ if(attached[i]){servo[i].detach();attached[i]=false;} } Serial.println("OK detach all"); return; }
    int n=s.substring(1).toInt(); if(n<0||n>3){Serial.println("ERR n");return;}
    if (attached[n]){servo[n].detach();attached[n]=false;} Serial.print("OK detach "); Serial.println(n); return;
  }
  if (c=='W') {
    int sp1=s.indexOf(' '); int sp2=s.indexOf(' ',sp1+1);
    if (sp1<0||sp2<0){Serial.println("ERR fmt");return;}
    int n=s.substring(sp1+1,sp2).toInt(); int us=s.substring(sp2+1).toInt();
    if (n<0||n>3){Serial.println("ERR n");return;}
    if (us<US_MIN[n]) us=US_MIN[n]; if (us>US_MAX[n]) us=US_MAX[n];
    if (us<US_FLOOR[n]) us=US_FLOOR[n];   // HARD table-clearance floor (can't be overridden by host)
    if (!attached[n]) { servo[n].attach(SERVO_PIN[n], US_MIN[n], US_MAX[n]); attached[n]=true; curUs[n]=us; servo[n].writeMicroseconds(us); }  // attach AT commanded us (call with ~current pos to avoid snap)
    tgtUs[n]=us;   // loop ramps curUs -> tgtUs slowly
    Serial.print("OK W "); Serial.print(n); Serial.print(" tgt="); Serial.println(us);
    return;
  }
  Serial.println("ERR cmd");
}

void rampTick() {
  for (int i=0;i<4;i++) {
    if (!attached[i]) continue;
    if (curUs[i]==tgtUs[i]) continue;
    int d = tgtUs[i]-curUs[i];
    int step = (d>0)? min(RAMP_STEP,d) : max(-RAMP_STEP,d);
    curUs[i]+=step;
    servo[i].writeMicroseconds(curUs[i]);
  }
}

void loop() {
  while (Serial.available()) {
    char ch=(char)Serial.read();
    if (ch=='\n'||ch=='\r'){ if(buf.length()){ handle(buf); buf=""; } }
    else { buf+=ch; if(buf.length()>40) buf=""; }
  }
  unsigned long now=millis();
  if (now-lastRamp >= RAMP_MS) { lastRamp=now; rampTick(); }
}
