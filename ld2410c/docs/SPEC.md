# LD2410C node: SPEC (v1)

The part of the HLK-LD2410C's serial protocol the node uses. Read this before changing anything it defines; run the
vectors in the same change; change the spec only with Mike's permission in the session.

Source: Hi-Link, *HLK-LD2410C Serial Communication Protocol*, V1.07, read 2026-12-24 at
`make.net.za/wp-content/datasheets/HLK%20LD2410C%20Serial%20Communication%20Protocol%20v1.07.pdf`. Where the manual is
silent or contradicts itself, "Decided here" says what the node does.

The message the node sends and the wording of its failures are in the bundle README, and `test/node_test.py` and
`test/compile_test.py` check them.

## 1. The wire

256000 baud unless changed in the sensor, 8 data bits, no parity, 1 stop bit, 3.3 V. Numbers are little-endian.

| Frame | Header | Then | Tail |
|---|---|---|---|
| command, and its answer | `FD FC FB FA` | length (2 bytes), that many bytes | `04 03 02 01` |
| report | `F4 F3 F2 F1` | length (2 bytes), that many bytes | `F8 F7 F6 F5` |

A command is a word (2 bytes) and its value. Its answer is the word with `0x0100` added, a status (2 bytes, 0 for
success) and any data.

## 2. Commands used

The sensor obeys a command only between *open* and *close*, and sends no reports then.

| Step | Word | Value | Answer after the status |
|---|---|---|---|
| open | `0x00FF` | `01 00` | not used |
| read firmware | `0x00A0` | none | type (2), version (2), build (4): `00 01 02 01 16 24 06 22` is 1.02.22062416 |
| read settings | `0x0061` | none | `AA`, the last gate N, furthest moving gate, furthest still gate, N+1 moving sensitivities, N+1 still sensitivities (1 byte each), hold time in seconds (2) |
| read resolution | `0x00AB` | none | 0: 75 cm gates; 1: 20 cm (2) |
| write settings | `0x0060` | fields 0, 1, 2: furthest moving gate, furthest still gate, hold time | none |
| write settings | `0x0064` | fields 0, 1, 2: gate, moving sensitivity, still sensitivity | none |
| engineering reports | `0x0062` | none | none |
| close | `0x00FE` | none | none |

A field is its number (2 bytes) and its value (4 bytes). Settings survive a power cycle; engineering reports don't.

## 3. Reports

| Bytes | Meaning |
|---|---|
| 0 | 1: engineering; 2: basic |
| 1 | `AA` |
| 2 | state: 0 none, 1 moving, 2 still, 3 both; 4 to 6 while it measures background noise |
| 3-4, 5 | moving target: distance in cm, energy |
| 6-7, 8 | still target: distance in cm, energy |
| 9-10 | detection distance in cm |
| engineering only: 11, 12 | furthest moving gate, furthest still gate |
| then | moving energy for each gate, still energy for each gate, 1 byte each |
| then | light, OUT, 1 byte each |
| last two | `55 00` |

## 4. Decided here

- **How many gates.** The manual says as many as bytes 11 and 12 give. Its example, and ESPHome's component with any
  setting, have nine of each in a 35-byte report. So: nine of each when the report is 35 bytes, else as bytes 11 and 12
  say.
- **Light and OUT.** The manual calls these bytes reserved in its table, and light and OUT in a note. The node reads
  them as ESPHome does: light 0 to 255, OUT high when the byte is 1.
- **Leftover distances.** The manual's own example has a moving distance of 81 cm in a report whose state is "still". So
  a distance counts only when the state has that target.
- **Gates 0 and 1, still.** The manual says these can't be set. The node writes back what it read and doesn't check
  them.
- **Furthest gates** from 2 to 8, the manual's range for the command; elsewhere it says 1 to 8.

## 5. Timing (the node's, not the manual's)

An answer is waited for 500 ms; *open* is tried 4 times, for a sensor that is still starting; reports are missed after
2 s; five basic reports in a row mean the sensor has restarted; a failed set-up is tried again after 5 s.

## 6. Vectors

`vectors/frames.json`: commands, reports, firmware and settings answers, each with its meaning. Those marked `manual`
are the manual's own bytes. `test/vectors_test.py` runs them.
