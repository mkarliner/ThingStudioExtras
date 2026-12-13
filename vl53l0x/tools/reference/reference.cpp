// Reference run of Pololu's vl53l0x-arduino against a simulated sensor, for test/vectors_test.py.
//
// Built and run by tools/make-reference.sh, which writes test/vectors/reference.json: for each range profile, the
// registers the library leaves in the simulated sensor after init(), the profile's settings (in the order of
// Pololu's Single.ino) and one readRangeSingleMillimeters(); and the timeout arithmetic for a spread of inputs.
// test/sensor_model.py is the same simulated sensor in Python: change the two together.
//
// The simulated sensor: registers keyed by (page, register), page being the last value written to 0xFF (0xFF
// itself is page 0). Multi-byte transfers step the register. Starting values are in reset(). Three registers act:
//  - writing page 0 register 0x00 (SYSRANGE_START) with bit 0 set stores it with bit 0 clear and sets page 0
//    register 0x13 (RESULT_INTERRUPT_STATUS) to 0x07: the measurement is done at once;
//  - writing page 0 register 0x0B (SYSTEM_INTERRUPT_CLEAR) with bit 0 set clears 0x13;
//  - reading page 7 register 0x83 while it holds 0x00 sets it to 0x10 first: the SPAD info is ready at once.

#include <cstdio>
#include <map>
#include <utility>
#include <vector>
#define private public
#include "VL53L0X.cpp"
#undef private

static std::map<std::pair<int, int>, int> regs;
static int page = 0;
static std::vector<uint8_t> tx;
static int rd_reg = 0;
static int rd_left = 0;
static unsigned long now = 0;

unsigned long millis() { return now++; }
TwoWire Wire;

static void reset() {
  regs.clear();
  page = 0;
  regs[{0, 0xC0}] = 0xEE;              // IDENTIFICATION_MODEL_ID
  regs[{1, 0x91}] = 0x3C;              // stop variable
  regs[{7, 0x92}] = 0x89;              // SPAD info: 9 aperture SPADs
  const int spads[6] = {0x0F, 0xF8, 0xAA, 0x55, 0xFF, 0x3C};
  for (int i = 0; i < 6; i++) regs[{0, 0xB0 + i}] = spads[i];
  regs[{0, 0x84}] = 0x11;              // GPIO_HV_MUX_ACTIVE_HIGH
  regs[{0, 0x14}] = 0x58;              // RESULT_RANGE_STATUS: range complete (11 << 3)
  regs[{0, 0x1E}] = 0x01;              // range: 300 mm
  regs[{0, 0x1F}] = 0x2C;
}

static int key_page(int reg) { return reg == 0xFF ? 0 : page; }

static void store(int reg, int value) {
  if (reg == 0xFF) { regs[{0, 0xFF}] = value; page = value; return; }
  if (page == 0 && reg == 0x00 && (value & 1)) { regs[{0, 0x00}] = value & ~1; regs[{0, 0x13}] = 0x07; return; }
  if (page == 0 && reg == 0x0B && (value & 1)) { regs[{0, 0x0B}] = value; regs[{0, 0x13}] = 0x00; return; }
  regs[{key_page(reg), reg}] = value;
}

static int fetch(int reg) {
  if (page == 7 && reg == 0x83 && regs[{7, 0x83}] == 0) regs[{7, 0x83}] = 0x10;
  return regs[{key_page(reg), reg}];
}

void TwoWire::beginTransmission(uint8_t) { tx.clear(); }
size_t TwoWire::write(uint8_t v) { tx.push_back(v); return 1; }
uint8_t TwoWire::endTransmission(bool) {
  if (tx.empty()) return 0;
  int reg = tx[0];
  for (size_t i = 1; i < tx.size(); i++) store(reg + (int)i - 1, tx[i]);
  rd_reg = reg;
  return 0;
}
uint8_t TwoWire::requestFrom(uint8_t, uint8_t n, uint8_t) { rd_left = n; return n; }
int TwoWire::read() { rd_left--; return fetch(rd_reg++); }

struct Profile { const char* name; float limit; int pre; int fin; uint32_t budget; };
static const Profile PROFILES[] = {
  {"default", 0.25f, 14, 10, 33000}, {"long", 0.1f, 18, 14, 33000},
  {"accuracy", 0.25f, 14, 10, 200000}, {"speed", 0.25f, 14, 10, 20000},
};

static void dump_regs() {
  printf("[");
  bool first = true;
  for (auto& kv : regs) {
    printf("%s[%d,%d,%d]", first ? "" : ",", kv.first.first, kv.first.second, kv.second);
    first = false;
  }
  printf("]");
}

int main() {
  printf("{\"source\":\"pololu/vl53l0x-arduino 1.3.1 (9f3773cb48d4e4e844d689cfc529a06f96d1d264)\",\n\"profiles\":{\n");
  for (size_t i = 0; i < sizeof(PROFILES) / sizeof(PROFILES[0]); i++) {
    const Profile& p = PROFILES[i];
    reset();
    VL53L0X s;
    bool ok = s.init();
    ok = ok && s.setSignalRateLimit(p.limit);
    ok = ok && s.setVcselPulsePeriod(VL53L0X::VcselPeriodPreRange, p.pre);
    ok = ok && s.setVcselPulsePeriod(VL53L0X::VcselPeriodFinalRange, p.fin);
    ok = ok && s.setMeasurementTimingBudget(p.budget);
    uint16_t mm = s.readRangeSingleMillimeters();
    printf("%s\"%s\":{\"ok\":%s,\"mm\":%u,\"budget_us\":%u,\"registers\":", i ? ",\n" : "", p.name,
           ok ? "true" : "false", mm, s.measurement_timing_budget_us);
    dump_regs();
    printf("}");
  }
  printf("\n},\n");

  const uint32_t mclks[] = {0, 1, 2, 3, 100, 255, 256, 257, 511, 512, 1000, 4096, 65535, 65536, 100000, 1048576,
                            2147483647u};
  const uint16_t regs16[] = {0x0000, 0x0001, 0x00FF, 0x0100, 0x01FE, 0x0296, 0x0A3C, 0x0F01, 0x10FF, 0xFFFF};
  const uint32_t us[] = {0, 1, 500, 1000, 12345, 33000, 200000, 4294967u};
  const int periods[] = {8, 10, 12, 14, 16, 18};
  printf("\"decode_timeout\":[");
  for (size_t i = 0; i < sizeof(regs16) / 2; i++)
    printf("%s[%u,%u]", i ? "," : "", regs16[i], VL53L0X::decodeTimeout(regs16[i]));
  printf("],\n\"encode_timeout\":[");
  for (size_t i = 0; i < sizeof(mclks) / 4; i++)
    printf("%s[%u,%u]", i ? "," : "", mclks[i], VL53L0X::encodeTimeout(mclks[i]));
  printf("],\n\"mclks_to_us\":[");
  bool first = true;
  for (int p : periods)
    for (uint32_t m : mclks) {
      uint16_t m16 = (uint16_t)m;
      printf("%s[%u,%d,%u]", first ? "" : ",", m16, p, VL53L0X::timeoutMclksToMicroseconds(m16, p));
      first = false;
    }
  printf("],\n\"us_to_mclks\":[");
  first = true;
  for (int p : periods)
    for (uint32_t u : us) {
      printf("%s[%u,%d,%u]", first ? "" : ",", u, p, VL53L0X::timeoutMicrosecondsToMclks(u, p));
      first = false;
    }
  printf("]\n}\n");
  return 0;
}
