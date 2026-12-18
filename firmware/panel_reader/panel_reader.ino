// Optional experimental Uno firmware. Requires owner approval, a backup and
// verification of the original wiring before installation. No host commands.
// Scanning drives the switch matrix. All lamp bits are always written as zero.
#include <SPI.h>

constexpr uint8_t latchPin = A2;
constexpr uint8_t sensePins[] = {2, 5, 3, 4};  // BL1, BL2, BL3, BL4

// From schalterwand.h and Sw1..Sw12::getWireStates in schalterwand.cpp.
// Each drive mask packs R2:R1. The four returns share one drive pair.
struct Group {
  uint16_t brown;
  uint16_t yellow;
  uint8_t switchId[4];
};
constexpr Group groups[] = {
  {0x8000, 0x0004, {5, 8, 4, 1}},
  {0x0002, 0x1000, {6, 7, 3, 2}},
  {0x4000, 0x2000, {9, 12, 11, 10}},
};

enum Position : uint8_t { HORIZONTAL = 0, DOWN = 1, UP = 2, INVALID = 3 };
constexpr uint8_t switchCount = 12;
constexpr uint8_t scanMs = 5;
constexpr uint8_t reportMs = 50;

struct SwitchState {
  uint8_t candidate = INVALID;
  uint8_t repeats = 0;
  uint8_t stable = INVALID;
  uint8_t unsettled = 0;

  void sample(uint8_t raw) {
    if (candidate != raw) {
      candidate = raw;
      repeats = 0;
    }
    if (repeats < 5) ++repeats;
    if (repeats == 5) {  // Five scans spanning 20 ms.
      stable = candidate;
      unsettled = 0;
    } else if (++unsettled >= 10) {
      stable = INVALID;  // Persistent chatter must not preserve stale input.
      unsettled = 0;
    }
  }
};

SwitchState switches[switchCount];
uint8_t frame[switchCount];
uint8_t nextLine = switchCount;
uint32_t lastScan, lastReport;

void drive(uint16_t mask) {
  digitalWrite(latchPin, LOW);
  SPI.transfer(0);                     // R3: all lamps off
  SPI.transfer(highByte(mask) & 0xF0); // R2: keep lamp bits 0..3 off
  SPI.transfer(lowByte(mask) & 0x06);  // R1: only Br2 and Y1
  digitalWrite(latchPin, HIGH);
}

uint8_t readReturns(uint16_t mask) {
  drive(mask);
  delayMicroseconds(100);  // Experimental settling time, verify on the panel.
  uint8_t active = 0;
  for (uint8_t i = 0; i < 4; ++i) {
    if (digitalRead(sensePins[i])) active |= bit(i);
  }
  drive(0);
  delayMicroseconds(100);
  return active;
}

void scan() {
  for (const Group &group : groups) {
    const uint8_t brown = readReturns(group.brown);
    const uint8_t yellow = readReturns(group.yellow);
    for (uint8_t i = 0; i < 4; ++i) {
      const uint8_t raw = bitRead(brown, i) | (bitRead(yellow, i) << 1);
      switches[group.switchId[i] - 1].sample(raw);
    }
  }
}

void report(uint8_t i) {
  Serial.print(F("SW"));
  Serial.print(i + 1);
  Serial.print(F(": "));
  switch (frame[i]) {
    case HORIZONTAL: Serial.println(F("Left or Right")); break;
    case DOWN:       Serial.println(F("Down")); break;
    case UP:         Serial.println(F("Up")); break;
    default:         Serial.println(F("Invalid")); break;  // Both active or unstable.
  }
}

void setup() {
  for (uint8_t pin : sensePins) pinMode(pin, INPUT);
  digitalWrite(latchPin, LOW);
  pinMode(latchPin, OUTPUT);
  SPI.begin();
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  drive(0);
  Serial.begin(115200);
  lastScan = lastReport = millis();
}

void loop() {
  const uint32_t now = millis();
  if (now - lastScan >= scanMs) {
    lastScan = now;
    scan();
  }
  if (now - lastReport >= reportMs && nextLine == switchCount) {
    lastReport = now;
    for (uint8_t i = 0; i < switchCount; ++i) frame[i] = switches[i].stable;
    nextLine = 0;
  }
  // Longest line is 21 bytes. Avoid blocking matrix scans on the UART.
  if (nextLine < switchCount && Serial.availableForWrite() >= 21) {
    report(nextLine++);
  }
}
