// Just enough of Arduino's Wire.h for Pololu's VL53L0X.cpp, talking to the simulated sensor in reference.cpp.
#pragma once
#include "Arduino.h"
class TwoWire {
 public:
  void beginTransmission(uint8_t address);
  size_t write(uint8_t value);
  uint8_t endTransmission(bool stop = true);
  uint8_t requestFrom(uint8_t address, uint8_t count, uint8_t stop = 1);
  int read();
};
extern TwoWire Wire;
