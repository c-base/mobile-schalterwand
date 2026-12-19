// Bench diagnostic only. Requires verified active-high wiring, isolated lamp
// drivers, an approved firmware backup and a safe all-zero state. Avoid LED_1,
// which also carries a no-connect marker. Confirm actual wiring before upload.
// The probe never scans switches. It leaves the registers untouched at startup.
#include <SPI.h>

constexpr uint8_t latchPin = A2;
constexpr uint8_t led2 = 1U << 0;  // Legacy R3 bit 0, labelled LED_2 at U3/QA.
constexpr uint16_t pulseMs = 250;
constexpr char request[] = "PULSE LED_2";
uint8_t matched;
bool invalid, fired;

void latch(uint8_t r3) {
  digitalWrite(latchPin, LOW);
  SPI.transfer(r3);
  SPI.transfer(0);  // R2
  SPI.transfer(0);  // R1
  digitalWrite(latchPin, HIGH);
}

void setup() {
  Serial.begin(115200);
  Serial.println(F("LAMP_PROBE LED_2 READY"));
}

void loop() {
  if (fired || !Serial.available()) return;
  const char ch = Serial.read();
  if (ch != '\n') {
    if (!invalid && matched < sizeof(request) - 1 && ch == request[matched]) {
      ++matched;
    } else {
      invalid = true;
    }
    return;
  }
  if (invalid || matched != sizeof(request) - 1) {
    invalid = false;
    matched = 0;
    return;
  }
  fired = true;
  digitalWrite(latchPin, LOW);
  pinMode(latchPin, OUTPUT);
  SPI.begin();
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  latch(0);
  latch(led2);
  delay(pulseMs);
  latch(0);
  SPI.endTransaction();
  Serial.println(F("LAMP_PROBE LED_2 DONE"));
}
