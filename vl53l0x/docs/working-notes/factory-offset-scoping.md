# VL53L0X factory offset: fork Pololu's library? (scoping, 2026-12-16)

**Status: proposed by Mike; first sensor measured, and the factory data doesn't explain its error (Result, below).** Mike, 2026-12-16: the node needs calibration because the
library doesn't read the factory calibration; fork the library to get it, and offer the change back to the author.

## What the code says

Read in Pololu 1.3.1 (9f3773cb) and ST's API as carried by Adafruit_VL53L0X (99a130ca). ST's own current download
(STSW-IMG005) has not been checked.

There are two pieces of factory data, not one:

1. **The offset register, 0x28** (`ALGO_PART_TO_PART_RANGE_OFFSET_MM`, signed, quarter millimetres). ST's API reads
   it as "the current device offset" without having written it, so the chip appears to load it by itself at power-up.
   Pololu's library names the register but never reads or writes it, and neither does our port. If so, this offset is
   already being applied.
2. **The factory's reading of a target at 400 mm**, NVM words 0x75 and 0x76. `VL53L0X_apply_offset_adjustment` turns
   it into a correction (400 minus the reading) and adds it to 0x28. Pololu's library doesn't do this. But ST's API
   calls it only under `#ifdef USE_IQC_STATION`, which nothing in Adafruit's copy defines: an ordinary build doesn't
   apply it either.

So "ST's full API corrects each chip by an offset stored in it; Pololu's doesn't", as `how-it-works.md` had it, was
at best half right. Corrected there 2026-12-16.

An ST employee says soldering the sensor to its board can change the factory offset
(https://community.st.com/imaging-sensors-49/vl53l0x-performoffsetcalibration-program-example-30990). Then no stored
value is right, and measuring against a known distance is the only fix.

## Upstream

pololu/vl53l0x-arduino: last push 2022-04, not archived. Issue #51 (2021, open) is this symptom, about 80 mm long;
Pololu asked about the protective film, a second sensor, and whether Adafruit's library shows the same. Issue #14
(2017, open) asks for cover-glass calibration: no plans then, but kept open as a nice feature to add.

## The measurement

`tools/read-factory-offset.py`, on the board with the sensor that reads 50 mm long, film off, after a power cycle.

| Correction printed | Means | Then |
|---|---|---|
| about -50 mm | the stored correction explains the error | fork: apply the 400 mm correction in `init()` or as an opt-in call; port it; PR citing #51 |
| near 0, or none stored | reading factory data can't fix it | no fork for this. Offer offset get/set upstream, or a calibrate-at-known-distance step in the node |
| something else | partly explains it | try it on a second sensor before deciding |

One sensor isn't enough for a pull request: repeat on a second breakout, and run Adafruit's library on the first, which
is what Pololu will ask for.

## Result: first sensor (Mike, 2026-12-16, kitchen-sink board)

```
offset register 0x28:        40.25 mm
factory reading at 400 mm:   411.94 mm
correction that would add:   -11.94 mm
```

- The register holds a value nothing in Pololu's library or our port wrote, so the chip loaded it.
- ST's extra correction would take the register to 28.31 mm, and so this sensor's error from about 50 mm to about
  38 mm. It isn't the fix.
- A lead, not a finding: 40.25 + 11.94 = 52.19, close to the error. The sensor reads as if the register's 40 mm
  shouldn't be there. One sensor, measured by ruler, can't tell that from coincidence.

Next: a second breakout, with the same script and the same three distances; then Adafruit's library on this sensor.
Both sensors long through our driver but right through Adafruit's points at the set-up sequence, which is worth a fork
and a pull request. Only this one long points at this sensor or its board, and **offset (mm)** is the answer.

## If we fork

- The pin in `test/POLOLU_VERSION` moves to the fork's commit, and `reference.cpp`, `sensor_model.py` and
  `reference.json` gain the NVM words and register 0x28. The rule "the driver writes what Pololu's library writes"
  then means the fork, until upstream takes it.
- Apply it once per power-up, not once per `start()`: 0x28 survives a board reset, so adding the correction again
  would double it. Work from the stored original, or write an absolute value.
- **offset (mm)** stays, for cover windows and reflow shift. Existing flows with a hand-set value would be corrected
  twice: say so in the release note.
