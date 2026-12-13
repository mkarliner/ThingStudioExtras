// Just enough of Arduino.h to build Pololu's VL53L0X.cpp on a computer (tools/make-reference.sh).
#pragma once
#include <stdint.h>
#include <stddef.h>
typedef uint8_t byte;
typedef bool boolean;
unsigned long millis();
