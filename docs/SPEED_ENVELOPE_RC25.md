# RC25: 80% upstream motion envelope

Owner requested this increase on 2026-11-29 and reports all prior tests verified.
This is an owner report for the previous configuration, not a measurement at the new limits.

## Exact reference

The original Source-Robotics repository links the current Python API. Its
[robot definition](https://github.com/PCrnjak/PAROL6-python-API/blob/6f17f41a6e8c0c828befb7830259a53b578e2b48/parol6/PAROL6_ROBOT.py) defines stock pulse rates
[15000,25000,32000,10000,10000,27000], 32 microsteps, 200 full steps/rev,
and reductions [6.4,20,20*38/42,4,4,10]. Acceleration is 3 times velocity.
The original board's 50000-step/s initialization is not a six-axis angular motion envelope.

Convert stock pulses to degrees first, multiply by 0.8, then use the owner's
[114,356,161,36,36,89] pulses/degree. Never apply stock pulse rates directly.

| Joint | Old °/s | New °/s | Old °/s² | New °/s² |
| --- | ---: | ---: | ---: | ---: |
| J1 | 45 | 105.468750 | 120 | 316.406250 |
| J2 | 45 | 56.250000 | 120 | 168.750000 |
| J3 | 45 | 79.578947 | 120 | 238.736842 |
| J4 | 45 | 112.500000 | 120 | 337.500000 |
| J5 | 45 | 112.500000 | 120 | 337.500000 |
| J6 | 45 | 121.500000 | 120 | 364.500000 |

Cartesian limits: 160 mm/s, 80 deg/s, 440 mm/s², 220 deg/s².
Jerk remains 10 times acceleration, matching the API relationship.
Jogging retains its additional 80% scaling. Program SPEED=1 and ACCEL=1 request
the new configured maximum. Existing programs with the same fractions are faster.
Ready fractions remain .50/.25; homing rates remain 12/3.6/2.52 deg/s.
Joint position limits, currents, sensor behavior and J6 freewheel are preserved.

## Matched deployment

Host and firmware both require UPSTREAM_80_ENVELOPE; profile CRC 715F0746.
Both profile copies share SHA256 9cd6c8c17e541a9e6d69dcd686dbb7a5414c46ae30a6f446dbfec503286cc394.
The physical calibration identity remains 35C6EEA7: no flash calibration rewrite.
Firmware: SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc25-upstream80/firmware.bin.
SD-staged and hash-verified 2026-11-29, not verified flashed. Do not restart the hardware host against
an older image. No motion commands were issued. Physical speed/thermal/tracking
acceptance at the new settings is pending.

## Recovery

Pre-change files and the complete prior working-tree diff are preserved at
C:/Users/mattj/.cache/parol6-recovery/before-upstream80-20261129-210523.
Restore its host/profile/firmware source files together, rebuild the prior
firmware variant, and restart the matched host after installation. Original
RC24 images remain in dist; the original non-freewheel RC24 also restores J6 hold.
Do not restore source over later edits without comparing them first.

## Offline validation

212 regression checks passed plus Ready endpoint/reentry checks. The native tracking
harness now reads production speed/acceleration constants. Added tests compare
upstream angular conversions, owner step units, firmware arrays, Cartesian limits,
and rejection of old motion-envelope capabilities. PlatformIO/ELF verification
passed; firmware is 64,620 bytes, SHA256 d3ca2a234f2f9e9719c9f8a11f2c87d07ba16c4696f63a743a3013c602c0d36c.
These offline checks do not measure torque margin or real pulse-loop timing.
