# PAROL6 retained project knowledge

> Current configuration: [docs/CURRENT_BUILD.md](docs/CURRENT_BUILD.md).
> Agent continuation: [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md).
> This file contains a chronological review: later amendments supersede older
> settings, including RC7/RC18 homing, speed and standby descriptions below.
> RC25 upstream80 is current. On 2026-12-09 the owner reported all latest software/firmware tests successful; see the acceptance ledger for evidence scope.
> Generated upstream docs were pruned; see [cleanup](docs/REPOSITORY_CLEANUP.md).

## Purpose and provenance

This file is the durable, project-local reference produced after a complete
review of the official Source Robotics PAROL6 repository. It is an orientation
and conflict map, not a replacement for the source files.

- Upstream: `https://github.com/Source-Robotics/PAROL6-Desktop-robot-arm.git`
- Branch: `main`
- Commit: `77597de127a844990965189f0e6062e2551a2842`
- Commit date: `2026-07-07T12:27:20+02:00`
- Commit subject: `BOM update`
- Nearest description: `V1-38-g77597de`
- Local acquisition date: 2026-07-21, America/Toronto
- Audit: 7,849 tracked files; 7,670 text files; 641,352 text lines; 179 binary
  files; zero read errors.
- PDF audit: all 101 pages of the assembly manual plus the one-page BOM,
  print-table, and mounting-plate PDFs were text-extracted and visually
  reviewed.
- Binary audit: all five XLSX workbooks were scanned cell-by-cell; all 48 STL
  meshes were parsed facet-by-facet for geometry bounds; repository images were
  visually reviewed; the ST-Link ZIP archive was inventoried.

The complete source remains in this checkout, so future work can retrieve exact
details without depending on conversational memory.

## Source precedence and version boundaries

Use this order unless a task explicitly targets an older artifact:

1. Current source or current Markdown file at the pinned commit.
2. Current official documentation linked from the repository.
3. Current STL/CAD/manufacturing file for geometry.
4. Assembly manual version 1.2 rev1, dated 2023-10-27, for assembly sequence and
   pictorial routing.
5. `BOM/BOM_PDF_Legacy.pdf` only for legacy comparison.
6. `PAROL6 control board test code` only for board diagnostics, never as the
   production motion-control authority.

The assembly manual explicitly says that the GitHub BOM, STL files, printing
table, and documentation are the more current external references. Do not
assume values in the 2023 manual override current firmware or the current BOM.

## Owner-selected build configuration

This section is authoritative for the robot being built in this project. These
are deliberate owner selections and take precedence over upstream PAROL6
hardware and printing choices whenever they conflict. Preserve the upstream
values elsewhere in this document for comparison and design adaptation.

### Electronic hardware

| Function | Selected hardware |
| --- | --- |
| Main controller | BIGTREETECH Octopus Pro V1.1 H723 |
| Host computer | Owner's personal computer |
| Host-computer role | GUI, inverse kinematics, trajectory generation, and other high-level processing |
| Joint 1 motor | NEMA 17 `3-17HE19-2004S` |
| Joint 1 motor control | MKS SERVO42C with magnetic encoder feedback |
| Joint 2 motor | NEMA 17 `3-17HE19-2004S` |
| Joint 2 motor control | MKS SERVO42C with magnetic encoder feedback |
| Joint 3 motor | NEMA 17 `5-17HS15-1504S-X1` |
| Joint 3 driver | BIGTREETECH TMC2209 |
| Joint 4 motor | NEMA 17 `5-17HS15-1504S-X1` |
| Joint 4 driver | BIGTREETECH TMC2209 |
| Joint 5 motor | NEMA 17 `5-17HS15-1504S-X1` |
| Joint 5 driver | BIGTREETECH TMC2209 |
| Joint 6 motor | NEMA 17 `17HE08-1004S` |
| Joint 6 driver | BIGTREETECH TMC2209 |
| Gripper | Deferred from the current control-software scope; planned MG90S 360-degree servo motor |

### Owner-verified as-built home-input routing

The assembled robot's three mechanical home-switch cables are intentionally
handled in firmware with this verified physical routing. This overrides older
plan and guide tables that assigned J2/J3/J5 sequentially to STOP1/STOP2/STOP4.

| Physical joint switch | Octopus connector | MCU pin | Firmware logical input |
| --- | --- | --- | --- |
| J2 | STOP2 | PG10 | J2 |
| J3 | STOP4 | PG12 | J3 |
| J5 | STOP1 | PG9 | J5 |

Owner observation on 2026-08-25 before remapping: physical J2 appeared as J3,
physical J3 appeared as J5, and physical J5 appeared as J2. Firmware 0.8.5 and
later apply the inverse mapping so the host software sees the correct joint.

**Owner homing amendment — 2026-08-25:** J2 and J3 normally rest with their
mechanical home switches active. Firmware 0.8.6 and later must not accept an
active input alone as proof of home. It performs an active-start release,
bounded seek, backoff, and slow re-latch. The repeatable latch edge is 0 degrees
and automatically becomes the home-side soft limit for J2/J3. The operator
captures only the opposite travel limit. The calibration JSON retains the raw
home direction, raw logical-positive direction, derived joint-space home
direction, and automatic home-limit side.

Firmware 0.8.7 increases the active-start release ceiling from 5 degrees to 30
degrees. This is not a commanded fixed travel: motion remains opposite the
configured home direction and stops immediately when the debounced input
clears. Reaching the ceiling while still active stops homing with a fault.

Firmware 0.8.8 adds a J2 gravity-lift profile: a 350 pulse/s ceiling (about
0.98 joint degrees/s at 356 pulses/degree) and a 900 pulse/s^2 acceleration
ceiling. Servo42C current remains local in `CR_OPEN`; the first owner test uses
`Ma=1600 mA`, with `MStep=32`, active-low enable, and Servo42C ACC disabled.
Do not exceed the 2.0 A/phase motor rating or increase current without staged
temperature checks, especially in the owner's PLA+ structure.

**Commander Home incident amendment — 2026-09-14:** The owner reported that
J2 was resting on its home switch when Home was pressed, then the shoulder
appeared to drive toward the switch and buzzed. The switch input indicator was
not visible, so the electrical input state and exact failed homing phase are
not confirmed. The RC18 candidate enforces the selected J2 home direction
(raw-negative) and active-low polarity from the calibrated owner profile before
any home stage can schedule motion; a mismatch faults without pulses. It also
uses the documented 350 pulse/s and 900 pulse/s^2 homing ceiling and reports
raw/debounced sensor levels plus joint/phase/reason on a homing fault. RC18 is
offline-only and has not been flashed or physically validated. This guard does
not prove the switch, wiring, or input circuit is functional; maintain physical
support and keep motor power off until the input can be checked and any test is
performed at low speed with immediate access to power cut. The offline RC18
image is 64,268 bytes with SHA256
`3f51bb3e74f49753d0cfa37426ac9d694dde81fe9809d0f830ae9723ffef0547`; PlatformIO
and the ELF verifier passed, along with 8 firmware source checks and 41
focused host/protocol tests. Native C++ runtime checks were skipped because no
native compiler was installed. The image was later copied to the removable
FAT32 FIRMWARE card as `D:\firmware.bin`; read-back size/hash matched and the
existing `FIRMWARE.CUR` was preserved at staging time. This did not verify an
MCU flash. The Commander UI was subsequently restarted attach-only, without
Reset, Home, or robot motion. On 2026-09-14, Windows then reported COM3 and
COM4 only as `CM_PROB_PHANTOM`, .NET enumerated no live serial ports, and the
controller logged `FileNotFoundError` opening COM4. The card was no longer
mounted as D:. RC18 retains the configured USB CDC build flags and `Serial`
startup; the current evidence shows no OS-visible serial device and does not
distinguish a disconnected/unpowered USB link from firmware failing to boot or
enumerate. The P6B1 handshake and RC18 installation state remain unverified.

This is a hybrid motor-control arrangement: J1-J2 use MKS SERVO42C hardware
with magnetic encoder feedback, while J3-J6 use TMC2209 drivers. The J1-J2
encoders close the loop at the motor shaft; they can improve motor-position
accuracy and missed-step detection/correction, but they do not directly measure
the joint output after the gearbox, belt, couplers, or backlash. Their exact
revision, encoder alignment/calibration procedure, step/direction behavior, and
available fault or position-reporting interface must be verified before the
production controller depends on them.

**Owner software amendment — 2026-08-19:** The installed J1/J2 Servo42C boards
are to be operated in local `CR_OPEN` mode for the current release. Encoder
polling, display, and encoder-dependent faulting are disabled. The encoder data
model and dormant integration code remain in the software so a future,
hardware-qualified re-enable does not require a protocol redesign.

**Owner Commander amendment — 2026-08-27:** Commander RC7 applies the same
reviewed 80% motion envelope to J1-J6: 36 joint degrees/s and 96 joint
degrees/s^2, derived from the reviewed full envelope of 45 degrees/s and
120 degrees/s^2. The firmware enforces these as hard maxima; the Commander
speed percentage scales within them. The owner Cartesian-ready default work
pose is `[0, 30, 30, 20, -170, 30]` degrees. `HOME` still ends at the
owner-calibrated standby pose `[0, 0, 0, 0, -130, 0]`, while Reset to Default
homes if necessary and then moves to the work pose to avoid the standby's
near-singular Cartesian seed. The open-loop Servo42C starting currents are
J1 `Ma=1600 mA` and gravity-loaded J2 `Ma=1800 mA`; 2000 mA is the installed
motor's per-phase ceiling, not the sustained default. The live hardware must
not connect until matching RC7 firmware and its profile CRC are installed.

The upstream PAROL6 production firmware targets the custom STM32F446RE PAROL
control board with six TMC5160 drivers, so its pin map, SPI driver setup, enable
logic, current configuration, homing behavior, and packet implementation are
reference material rather than directly deployable firmware for this build. A
controller-specific port and electrical verification are required before
energizing the selected hardware.

The owner will run the high-level software on a personal computer rather than a
dedicated Intel Compute Stick. Gripper support is intentionally excluded from
the current software implementation. A future MG90S 360-degree-servo gripper
phase must begin by verifying the exact servo variant and whether its command is
continuous speed/direction or absolute position; no upstream CAN-gripper
behavior should be assumed for it.

### Printer and material

| Item | Selected configuration |
| --- | --- |
| Printer | Bambu Lab P2S |
| Nozzle | 0.4 mm standard-flow nozzle |
| Material | SUNLU PLA+ 2.0 |

The owner's selected material is PLA+, while upstream requires/recommends PETG
because enclosed motors and gearboxes can become hot. For this build, do not
silently reuse upstream PETG temperature assumptions. Motor/driver current,
holding current, ventilation, enclosure temperatures, duty cycle, and measured
part temperatures must be validated for SUNLU PLA+ 2.0 before sustained or
high-load operation. The upstream print table may be used as a geometry and
strength starting point, but PETG temperatures and behavior do not transfer
directly to PLA+.

## Safety and licensing

- The repository describes PAROL6 as experimental engineering hardware, not a
  consumer product.
- Hazards include unexpected motion, pinch/crush points, motor and driver heat,
  electrical shock, property damage, serious injury, and death.
- Use an emergency stop, physical guarding, software limits, PPE, and qualified
  robotics/electrical practices.
- The 2023 manual says the system is not certified for CE, FCC, UL, RoHS, WEEE,
  or EU EMC compliance.
- README, firmware, STL files, and repository license state GPLv3. The 2023
  manual says the PAROL6 STEP files and the PAROL6 control board design are not
  open source. The URDF package separately declares BSD, which is a packaging
  inconsistency that must not be generalized to the whole repository.
- Read `SAFETY_WARNING_AND_DISCLAIMER.md` before physical work.

## Repository map

- `BOM/`: current Markdown BOM, legacy PDF, and 60 reference images.
- `Building instructions/`: 101-page assembly manual and PETG guidance.
- `STL/`: 41 manufacturing/end-effector STL files plus two mounting-plate STEP
  files and one mounting-plate drawing PDF.
- `Print table/`: source XLSX and rendered PDF for printing recommendations.
- `PAROL6 control board main software/`: current STM32F446RE production firmware
  and bundled libraries.
- `PAROL6 control board test code/`: factory/diagnostic firmware variant.
- `PAROL6_URDF/`: ROS package, URDF, inertial data, and seven meshes.
- `Extras/LEAP motion control code/`: Leap Motion UDP teleoperation,
  visualization, inverse kinematics, and a stripped commander/serial bridge.
- `en.stsw-link009.zip`: signed Windows ST-Link USB driver package for Windows
  7/8/10, 32/64 bit.

## Mechanical specification

Repository-linked docs describe:

- 6 revolute degrees of freedom.
- Approximately 400 mm reach with the standard gripper.
- Nominal payload: 1 kg near the base, 0.5 kg across the full workspace.
- Robot weight: approximately 5.5 kg.
- PETG printed structure.
- Approximately 40 W power consumption.
- Stepper motors with planetary and belt reductions.
- Open-loop position sensing by three mechanical limit switches plus three
  inductive sensors.

Kinematic dimensions used by the Leap code, in metres after conversion:

| Parameter | Millimetres | Metres |
| --- | ---: | ---: |
| a1 | 110.50 | 0.11050 |
| a2 | 23.42 | 0.02342 |
| a3 | 180.00 | 0.18000 |
| a4 | 43.50 | 0.04350 |
| a5 | 176.35 | 0.17635 |
| a6 | 62.80 | 0.06280 |
| a7 | 45.25 | 0.04525 |

The Leap DH alpha sequence is `[-pi/2, pi, pi/2, -pi/2, pi/2, pi]`.

## Current purchasing BOM

The authoritative purchasing list is `BOM/BOM.md`. Key counts:

### Fasteners

| Fastener | Quantity | Note |
| --- | ---: | --- |
| M4 x 10 mm | 20 | ISO 4762 socket head |
| M3 x 8 mm low head | 10 | 2 mm head height |
| M3 x 8 mm | 50 | ISO 4762 socket head |
| M3 x 14 mm | 30 | ISO 4762 socket head |
| M3 nut | 10 | BOM incorrectly repeats a screw standard |
| M3 x 25 mm | 10 | ISO 4762 socket head |
| M2 x 10 mm | 10 | ISO 4762 socket head |
| M3 x 16 mm | 10 | ISO 4762 socket head |
| M3 x 6 mm | 10 | Phillips pan head |
| M3 x 12 mm | 30 | ISO 4762 socket head |
| M3 x 35 mm | 10 | ISO 4762 socket head |
| M4 x 16 mm | 30 | ISO 4762 socket head |
| M4 x 14 mm | 10 | ISO 4762 socket head |
| M4 x 50 mm | 10 | ISO 4762 socket head |
| M3 x 15 mm | 2 | tapered/countersunk head |

### Motion hardware

- Two NEMA 17 EG precision planetary gearboxes, 20:1.
- One NEMA 17 EG precision planetary gearbox, 10:1.
- One NEMA 17 motor, 16 Ncm, 42 x 42 x 20 mm.
- Three NEMA 17 motors, 45 Ncm, 42 x 42 x 40 mm.
- Two NEMA 17 motors, 65 Ncm, 42 x 42 x 60 mm.
- Belts: one each HTD3-396, HTD3-342, HTD3-201, and HTD3-246; all 6 mm
  wide.
- Pulleys: two HTD3M 12-tooth, 5 mm bore, 10 mm width; one HTD3M 15-tooth,
  5 mm bore, 10 mm width.
- Three shaft couplers with 8 mm shaft holes and M4 mounting holes.

### Bearings

- One AXK3552, 35 x 52 x 4 mm, with both thrust washers/plates.
- Five NSK HR32906J tapered bearings for J3/J4/J5.
- Four NSK HR32907J tapered bearings for J1/J2.
- Twenty 3 x 8 x 4 mm ball bearings and twenty 3 x 10 x 4 mm ball bearings
  for belt tensioning.

### Electronics and pneumatics

- One PAROL6 control board and six TMC5160 driver modules.
- Two units of thermal cement only if installing drivers on a board without
  drivers.
- One 12 mm illuminated 3-6 V on/off button and one 200 mm four-pin JST-PH
  2.0 cable.
- One 40 mm 5 V fan; BOM names Noctua NF-A4x20 5V.
- One GX16 two-pin male/female power connector pair.
- One M8 female four-pin electric-gripper connector.
- One 24 V, 5 A power supply.
- Three ZW12-3 mechanical limit switches.
- One 4 mm NPN-NO inductive sensor, one GX-F8A sensor, and one M5 NPN-NO
  inductive sensor.
- One normally-closed E-stop and one PG7 cable gland.
- Four M3 x 6 mm brass inserts.
- Four PM-style pneumatic fittings for 4 mm tube.
- One MHZ2-16D pneumatic gripper, two PC4-M5 fittings, one 24 V 5/2 valve,
  and nominally 5 m of 4 x 2.5 mm tube.
- One female XT30, one ST-Link/programming adapter with pin order SWCLK,
  SWDIO, GND, 3V3, 5V, and one USB-B cable.
- Optional vacuum end effector: one suction cup, one vacuum generator, and one
  4-to-6 mm coupler.

Current BOM anomalies to preserve:

- The M3 nut row incorrectly cites DIN 912 / ISO 4762, which is a screw
  standard.
- The pneumatic-tube row says quantity `5 meters` but its description says
  `1 meter, 4x2.5mm`; procure 5 m unless current assembly requirements prove
  otherwise.
- Several reference images show closed-loop or cable-system components that are
  not rows in the current open-loop BOM. A reference image is not by itself a
  purchasing requirement.
- MG-series gearboxes are offered as cheaper substitutions with more backlash.

## Printing and fabrication

- Print structural parts in PETG. PETG guidance: hot end 220-250 C, heated bed
  60-90 C, layer fan, enclosure optional, adhesive may help.
- Manual printer reference: Prusa MK2S.
- The print table describes suggestions, not mandatory settings.
- Common table settings: honeycomb infill, 15% cooling, `0.2 LA` layer setting,
  six top layers, four bottom layers, and three perimeters.
- Per-part infill ranges from 15% to 80%; support requirements range from none
  to minimal, with the elbow marked as requiring substantial support.
- The spreadsheet has known mass for only 26 rows, totaling 1,312.65 g, and
  known print time for 24 rows, totaling 108.05 h. These are incomplete totals,
  not whole-robot filament/time estimates.
- `STL/mounting plates/small_base.pdf` is an A3, 1:2 drawing in millimetres. It
  calls out four 5.20 mm holes, 15 mm corner radii, a 10 mm central hole, eight
  M5 tapped holes 10 mm deep, and six M4 tapped holes 10 mm deep.

Printable STL geometry bounds are in millimetres:

| File | Triangles | X x Y x Z bounds (mm) |
| --- | ---: | --- |
| BASE/Electronics_case_v1_1.STL | 127600 | 109 x 59.8 x 130.5 |
| BASE/fan_cover.STL | 91082 | 53 x 59.8 x 22.5 |
| BASE/J1_bottom_lid.STL | 27992 | 62.316 x 62.850 x 5 |
| BASE/lid_electronics.STL | 47184 | 105.4 x 107.1 x 10.3 |
| BASE/main_base_blocker.STL | 375652 | 118 x 107 x 70.5 |
| ELBOW/Elbow_lid_1.STL | 198094 | 64.5 x 66.731 x 8 |
| ELBOW/Elbow_lid_2.STL | 8408 | 48 x 28.555 x 2.7 |
| ELBOW/Elbow_part.STL | 145072 | 64.5 x 102 x 107.2 |
| ELBOW/J4_bearing_backplate.STL | 32400 | 38 x 38 x 5.5 |
| ELBOW/J4_limiter.STL | 3452 | 10.334 x 11.719 x 6 |
| ESTOP/ESTOP_BOTTOM.STL | 57952 | 48 x 48 x 24 |
| ESTOP/ESTOP_TOP.STL | 33034 | 48 x 21 x 48 |
| FOREARM/HTD3_48_J5_pulley.STL | 185322 | 45 x 45 x 26.3 |
| FOREARM/J4_output_pulley.STL | 213736 | 45 x 45 x 60.35 |
| FOREARM/J5_belt_lid.STL | 362010 | 121 x 57 x 15.3 |
| FOREARM/J5_electronics_lid.STL | 20688 | 50.3 x 71.418 x 37.728 |
| FOREARM/J5_part.STL | 131560 | 133.8 x 71.418 x 74 |
| GRIPPER_ATTACHMENTS/Gripper_ARMS.STL | 11560 | 21 x 10.5 x 14 |
| Horizontal/Pneumatic_gripper_holder_custom.stl | 22990 | 55 x 55 x 20 |
| Horizontal/Pneumatic_gripper_holder_horizontal.stl | 21334 | 55 x 55 x 20 |
| GRIPPER_ATTACHMENTS/Pneumatic_gripper_holder.STL | 51280 | 54.1 x 54.1 x 38.6 |
| GRIPPER_ATTACHMENTS/vacuum_gripper_holder.STL | 43066 | 54.1 x 54.1 x 37 |
| SHOULDER/J1_backplate.STL | 44110 | 46 x 7 x 46 |
| SHOULDER/J1_belt_cover_rework.STL | 50008 | 114.927 x 179.92 x 20 |
| SHOULDER/J1_rotation_shaft.STL | 23140 | 35 x 40.7 x 35 |
| SHOULDER/J1_turret_motor_holder.STL | 53222 | 55.476 x 20 x 55 |
| SHOULDER/J1_turret_rework_blocker.STL | 207164 | 113.527 x 174.52 x 75 |
| SHOULDER/J1_wires_cover_rework.STL | 11564 | 8.827 x 105.8 x 6.5 |
| SHOULDER/J2_limit_switch_cover.STL | 12814 | 40.264 x 21.093 x 5 |
| SHOULDER/J2_stopper_block.STL | 20792 | 39.519 x 46.132 x 11.155 |
| UPPER_ARM/38_pulley_J3.STL | 168790 | 40 x 40 x 37.6 |
| UPPER_ARM/42_pulley.STL | 102994 | 15.598 x 41 x 41 |
| UPPER_ARM/J2_bearing_backplate.STL | 81802 | 47 x 5.8 x 47 |
| UPPER_ARM/J2_cover.STL | 89162 | 60 x 12 x 60 |
| UPPER_ARM/J2_shaft.STL | 40376 | 35 x 47.8 x 35 |
| UPPER_ARM/J3_limit_switch_cover.STL | 25872 | 40.432 x 32.289 x 7 |
| UPPER_ARM/Upper_arm.STL | 677342 | 102.033 x 230.7 x 28 |
| UPPER_ARM/Upper_arm_cover.STL | 39058 | 101.38 x 157.744 x 16.7 |
| UPPER_ARM/Upper_arm_wires_cover.STL | 23080 | 39.266 x 32.970 x 7 |
| UTILITY/connectors_4_alu_profiles.STL | 5804 | 30 x 30 x 30 |
| WRIST/wrist.STL | 273930 | 56.999 x 54.1 x 81 |

Some STL origins are far from zero, notably `Upper_arm_wires_cover.STL`; use
the mesh geometry and slicer placement rather than assuming a zeroed CAD origin.

## Assembly sequence and routing

Required build direction is wrist to base because all conductors and pneumatic
tubes pass through the arm:

1. Wrist/J6.
2. Forearm/J5.
3. Elbow/J4.
4. Upper arm/J3.
5. Shoulder/J2/J1 turret.
6. Base and electronics.
7. Belts, covers, selected gripper, and E-stop.

The manual states that another build order will not work reliably because of
internal routing.

### Wire preparation

All listed starting lengths are 1 m:

| Circuit | Conductors |
| --- | ---: |
| J1 motor | 4 |
| J1 sensor | 3 |
| J2 motor | 4 |
| J2 limit switch | 2 |
| J3 motor | 4 |
| J3 limit switch | 2 |
| J4 motor | 4 |
| J4 sensor | 3 |
| J5 motor | 4 |
| J5 limit switch | 2 |
| J6 motor | 4 |
| J6 sensor | 3 |
| Pneumatics | two 1 m tubes |
| Gripper cable | four conductors, arranged as two twisted pairs |

- Label joints and bundle progressively with cloth/fabric or insulating tape.
- Leave approximately 8 cm of conductor beyond the base for termination.
- Leave approximately 15 cm of pneumatic tube beyond the base.
- Gripper M8 pinout: pin 1 = 24 V, pin 2 = CANH, pin 3 = GND, pin 4 = CANL.
- Inductive-sensor colors: black signal, blue negative, brown positive.
- Button JST harness length: 80 mm.
- GX16-to-XT30 power harness: at least 110 mm; polarity must match the manual.
- Board-route hole 1: J1/J3/J5 steppers and limits 2/1/5.
- Board-route hole 2: J2/J4/J6 steppers, limits 6/3/4, CAN, and pneumatic
  tubes.

### Assembly practices

- The printed M3 pilot holes are intentionally about 2.7-2.8 mm so the screw
  forms threads directly in PETG.
- Do not repeatedly disassemble printed threads; cured cyanoacrylate can be
  used to restore a slipping printed hole before retapping.
- Use blue threadlocker for metal-to-metal fasteners and especially shaft
  couplers. Align a coupler set screw with the gearbox keyway; allow several
  hours to cure.
- Use the gearbox-supplied screws to attach gearbox to motor.
- Belt tension bearings must be installed in pairs. The manual permits mixed
  3 x 8 x 4 and 3 x 10 x 4 bearings on M3 screws roughly 14-20 mm long.
- If a belt is loose, additional paired tension bearings may be added.
- Do not spin J5 indefinitely without a gripper; internal routing and physical
  limits still apply.
- The J1 rotation blocker is mandatory; omitting it risks wire damage from more
  than one base rotation.
- Tools listed: screwdriver set, drill, soldering iron, Allen-key set, torque
  screwdriver, rubber hammer, hammer, and pliers.
- Consumables listed: blue threadlocker, lithium grease, insulating tape,
  solder, heat-shrink, wire harness, and cloth/fabric tape.

## Production firmware platform

Source: `PAROL6 control board main software/`.

- MCU/board target: generic STM32F446RE.
- Framework: Arduino through PlatformIO `ststm32`.
- Upload/debug: ST-Link.
- USB CDC VID/PID: 0x0483/0x5740.
- Configured serial speed: 3,000,000 baud.
- Configured development port: COM8.
- Six TMC5160 drivers, SPI at approximately 45 MHz (`SPI_CLOCK_DIV4` from a
  180 MHz source comment).
- Six AccelStepper instances.
- Microstepping: 32.
- Sense resistance: 0.075 ohm.

Current constants in production firmware:

| Joint | Max-current constant (mA) | Driver request uses 85% (mA) | Hold multiplier | Reduction |
| --- | ---: | ---: | ---: | ---: |
| J1 | 2000 | 1700 | 0.70 | 6.4 |
| J2 | 2000 | 1700 | 0.80 | 20 |
| J3 | 1900 | 1615 | 0.80 | 18.0952381 |
| J4 | 1700 | 1445 | 0.80 | 4 |
| J5 | 1700 | 1445 | 0.80 | 4 |
| J6 | 965 | about 820 | 0.88 | 10 |

The board-test firmware uses the higher un-reduced constants
`[2100,2100,2000,2000,2000,1000]`, but its diagnostic driver routine actually
requests only `260 * 0.85` mA. Do not copy test-firmware currents into the
production firmware.

### Joint configuration

| J | Standby steps | Homing offset | Allowed step endpoints | Limit input | Motor pins | Trigger | Reversed |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: |
| 1 | 10240 | 13500 | -14000 to 14000 | LIMIT6 | DIR1/PUL1/SELECT1 | 0 | 1 |
| 2 | -32000 | 19588 | -51587 to -1200 | LIMIT2 | DIR6/PUL6/SELECT6 | 1 | 0 |
| 3 | 57905 | 23020 | 34700 to 92605 | LIMIT3 | DIR5/PUL5/SELECT5 | 1 | 1 |
| 4 | 0 | -10200 | -7500 to 7500 | LIMIT4 | DIR4/PUL4/SELECT4 | 0 | 0 |
| 5 | 0 | 8900 | -6400 to 6400 | LIMIT5 | DIR2/PUL2/SELECT2 | 1 | 0 |
| 6 | 32000 | 15900 | 0 to 64000 | LIMIT1 | DIR3/PUL3/SELECT3 | 0 | 1 |

The unusual motor/limit permutation is intentional in the current source and
must be preserved unless the board wiring is deliberately changed.

### Board I/O pin map

| Function | Pins |
| --- | --- |
| Step | J1 PC6, J2 PA10, J3 PC0, J4 PC3, J5 PC9, J6 PC5 |
| Direction | J1 PB15, J2 PA1, J3 PC1, J4 PA0, J5 PA8, J6 PB1 |
| Limit | J1 PC12, J2 PB3, J3 PA15, J4 PD2, J5 PB4, J6 PC11 |
| Driver select | J1 PC7, J2 PA9, J3 PC15, J4 PC2, J5 PC8, J6 PC4 |
| Global driver enable | PA3 |
| SPI | MISO PA6, MOSI PA7, SCK PA5, flash select PA4 |
| LEDs | PB2, PB10 |
| Supply latch/button | PC10, PC14 |
| Inputs | PB6, PB5 |
| Outputs | PC13, PB7 |
| E-stop | PB14 |
| Bus-voltage ADC | PB0 / ADC1 channel 8 |
| USB | D+ PA12, D- PA11 |

`iodefs.h` defines `CAN1TX`/`CAN1RX` twice: first PB9/PB8, then PB13/PB12.
The second pair wins preprocessor redefinition, but the low-level CAN setup
explicitly uses remap 2 and configures CAN1 on PB8/PB9 and CAN2 on PB12/PB13.
Treat the duplicated macros as a source defect, not a reliable board map.

Bus voltage uses a 110 kohm / 16 kohm divider, 3.3 V reference, and 12-bit
4095-count conversion, returning millivolts.

### Motion commands

| Command | Firmware behavior |
| ---: | --- |
| 69 | built-in repeatability/demo movement |
| 100 | home all joints |
| 101 | enable and reset homing state |
| 102 | disable motion commands |
| 103 | clear/reset homing/error state |
| 123 | velocity jog using `runSpeed()` |
| 156 | go-to-position streaming mode |
| 255 | dummy/idle packet; also continues an active home sequence |

The home sequence first handles J1/J2/J3, then J4, then J6, then J5, and finally
assigns configured standby positions. J5 uses the global pneumatic-gripper
offset 8900; the code comment gives 8035 for the SSG48 gripper.

Observed source defects that must be verified before relying on homing:

- `joint123_stage2 == 0;` and `joint123_stage1 == 1;` are comparisons whose
  results are discarded, not assignments.
- Position-range fields are populated but the main motion branches do not
  visibly enforce them before stepping.
- CRC bytes are present in both directions but the current parser does not
  calculate or validate a CRC.
- Timeout fields exist but the current main loop does not visibly implement the
  documented timeout shutdown.
- The E-stop state is reported and the Leap bridge reacts to it, but production
  firmware motion gating is not visibly based directly on E-stop input.

These are audit observations, not permission to patch safety-critical firmware
without a separate verification task.

## USB serial packet protocol

Both directions begin `FF FF FF`, then one length byte, and end `01 02`.
Multi-byte signed numeric values use big-endian two's-complement packing.

### PC to robot: length 52

| Payload offsets | Content |
| --- | --- |
| 0-17 | six commanded positions, three bytes each |
| 18-35 | six commanded velocities, three bytes each |
| 36 | command |
| 37 | affected-joint byte/bitfield |
| 38 | I/O command bitfield |
| 39 | timeout setting |
| 40-41 | gripper position |
| 42-43 | gripper speed |
| 44-45 | gripper current |
| 46 | gripper command |
| 47 | gripper mode |
| 48 | gripper node ID |
| 49 | nominal CRC byte; Leap bridge sends 228 |
| 50-51 | end bytes 01 02 |

### Robot to PC: length 56

| Payload offsets | Content |
| --- | --- |
| 0-17 | six current positions, three bytes each |
| 18-35 | six current speeds, three bytes each |
| 36 | six homed flags plus two set bits |
| 37 | two inputs, two outputs, E-stop, plus three set bits |
| 38 | six temperature-error flags plus two set bits |
| 39 | six position-error flags plus two set bits |
| 40-41 | timer ticks between received commands |
| 42 | timeout error |
| 43 | echoed current command |
| 44 | gripper ID |
| 45-46 | gripper position |
| 47-48 | gripper speed |
| 49-50 | gripper current |
| 51 | gripper status byte |
| 52 | object-detection value |
| 53 | nominal CRC byte, currently 212 |
| 54-55 | end bytes 01 02 |

## CAN and gripper protocol

- CAN setup requests 1 Mbit/s and remap 2.
- The standard 11-bit ID layout is four node-ID bits, six command-ID bits, and
  one error bit: `(node & 0xF) << 7 | (command & 0x3F) << 1 | error`.
- Command 60: gripper-to-board four-byte status packet.
- Command 61: board-to-gripper position/speed/current/action packet.
- Command 62: calibrate gripper.
- Command 1: clear gripper error.
- Status packet: byte 0 position, bytes 1-2 signed current, byte 3 status bits.
- Command packet: byte 0 position, byte 1 speed, bytes 2-3 signed current,
  byte 4 command/status bits.

## URDF/ROS model

Source: `PAROL6_URDF/PAROL6/urdf/PAROL6.urdf`.

- Seven physical links: base_link plus L1-L6; world is fixed to base_link.
- URDF physical-link mass sum: 3.169729443953587 kg, not the complete 5.5 kg
  assembled robot specification.
- Each actuated transmission has mechanical reduction 1 and a position-joint
  interface.
- Gazebo self-collision is enabled for L1-L6.
- URDF effort limits are 300 and velocity limits are 3 for every joint.
- URDF limits: L1 -1.7 to 1.7 rad; L2 -0.98 to 1 rad; L3 -2 to 1.3 rad;
  L4 -2 to 2 rad; L5 -2.1 to 2.1 rad; L6 is continuous.

URDF mesh bounds are in metres:

| Mesh | Triangles | X x Y x Z bounds (m) |
| --- | ---: | --- |
| base_link.STL | 60436 | 0.2275 x 0.125 x 0.0705 |
| L1.STL | 52358 | 0.122227 x 0.23822 x 0.0863 |
| L2.STL | 32414 | 0.07715 x 0.239982 x 0.193 |
| L3.STL | 2858 | 0.102 x 0.1074 x 0.0645 |
| L4.STL | 7108 | 0.086418 x 0.0923 x 0.19415 |
| L5.STL | 23468 | 0.056856 x 0.0975 x 0.0541 |
| L6.STL | 5762 | 0.082294 x 0.0583 x 0.040074 |

ROS packaging inconsistencies:

- The package is ROS2/ament (`ament_cmake`, rviz2), but the launch files use
  ROS1 XML conventions and `gazebo_ros_control`.
- Launch files request lowercase `parol6.urdf`, while the repository file is
  uppercase `PAROL6.urdf`; this fails on case-sensitive filesystems.
- URDF mesh paths use lowercase package `parol6`, while the exported CSV uses
  uppercase `PAROL6`.
- URDF limits differ materially from current documentation/firmware limits.
  Do not use them as hardware safety limits without reconciliation.

## Leap Motion extras

- `PAROL6_LEAP_code.py` reads Leap frames and sends UDP to 127.0.0.1:5001.
- Hand position mapping is `x=-palm_z/2000`, `y=-palm_x/2000`,
  `z=palm_y/2000`, offset to initial robot position `[0.2,0,0.2]`.
- Virtual Cartesian walls are x 0.05-0.45 m, y -0.30 to 0.30 m, z 0-0.55 m.
- A grab strength above 0.8 is treated as closed hand; open/closed state is sent
  with the Cartesian command.
- `PAROL6_simulator_low_pass.py` visualizes UDP input, uses Levenberg-Marquardt
  IK and an exponential moving average with default alpha 0.8.
- `PAROL6_LEAP_comms_LEAP.py` binds UDP 127.0.0.1:5001, defaults to Windows
  COM58 at 3,000,000 baud, runs at a nominal 10 ms interval, and applies a
  five-sample Cartesian moving average.
- Keyboard controls: H home, J generate a trajectory to the starter position,
  E enable, T enable teleoperation. The setup note additionally says to release
  E-stop and press E after an E-stop.
- The bridge uses the same step conversions as firmware reductions:
  `[6.4, 20, 20*(38/42), 4, 4, 10]`.
- Its trajectory mode uses command 156; home command 100 is reset to 255 after
  sending; a reported E-stop drives command 102 and zeros commanded speeds.

## Board-test firmware

The board-test directory is a diagnostic image, not the production controller.
It adds a 64-byte `#command` serial parser and tests LEDs, I/O, limits, E-stop,
bus voltage, external flash, CAN, and individual step channels. Recognized
parser names include `start`, `STOP`, `CAN`, `IO`, `ONOFF`, `LED1TOGGLE`,
`LED2TOGGLE`, `FLASH`, `SUPPLYV`, `LIMIT`, `OUT1TOGGLE`, `OUT2TOGGLE`, `INPUT`,
`ESTOP`, `STATUS`, and `STEP1` through `STEP6`.

The test parser's handler methods mostly return true placeholders; actual test
actions are dispatched again in its `main.cpp`. Treat its current values and
behavior as factory diagnostics only.

## Known cross-source conflicts and traps

1. Current BOM versus legacy PDF: use `BOM.md`; the PDF is explicitly legacy.
2. Assembly manual date: version 1.2 rev1 from 2023-10-27 predates the 2026 BOM
   snapshot.
3. Manual page 4 says STEP/control-board designs are not open source even though
   the main project is GPLv3.
4. Current firmware currents are deliberately reduced relative to test code
   because enclosed motors can overheat PETG.
5. URDF mass and limits do not equal complete physical robot mass and firmware
   limits.
6. Print-table masses/times are incomplete; do not present their sums as total
   filament or total printing time.
7. Mechanical manual refers to some old part names while current STL names add
   `rework` or `blocker` suffixes.
8. Main-board pin header contains duplicate CAN macros; use low-level CAN remap
   behavior and schematic verification.
9. Current protocol contains nominal CRC and timeout fields without complete
   enforcement in the visible production main loop.
10. Firmware contains apparent homing-state comparison/assignment defects; do
    not assume homing is intrinsically safe because it compiles.

## Retrieval rule for future work

This reference intentionally records high-value specifics and conflicts. For an
exact purchase URL, screw location, page illustration, firmware statement, CAD
coordinate, or library implementation, read the corresponding checked-out file
at the pinned commit. State which source was used whenever two artifacts differ.

### Active Commander audit (2026-09-06)

See `SOFTWARE-FIRMWARE/docs/COMMANDER_AUDIT_2026-09-06.md` for control-path
corrections, deployment status and unresolved parity questions. The owner
confirmed that "elbow" means J4 and requested -90 degrees relative to its prior
display, affecting only the shared 3D/Cartesian mapping. J4's model offset is
now 53.4375 degrees (previously 143.4375). Physical homing, calibrated joint zero,
raw directions, limits, and profile JSON remain unchanged. This is an owner
model-alignment correction, not measured full-arm TCP validation.

### Active-at-rest J2/J3 protection (2026-09-06, RC8 not installed)

Owner explicitly requires HOME to release an already-pressed J2/J3 switch
before seeking, and no commanded movement toward a pressed switch. RC8 adds
level-and-direction checks before every firmware pulse service, using raw pin
assertion plus debounced release and checking residual velocity on reversals.
Raw home directions remain J2 negative, J3 positive; away is logical positive
for both. The host reads native active-low sensor bits (J2 bit 6, J3 bit 5),
not the legacy I/O/E-stop byte, and forces firmware HOME instead of the
already-homed standby shortcut when either is active or telemetry is stale.
The host now requires P6B1 capability bit 7. Matching RC8 firmware is packaged
under `SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc8/`; no SD write, live-service
restart or physical movement occurred during this change. Calibration JSON
hashes remain unchanged. See the audit document for tests and deployment limits.

RC8 SD preparation follow-up (2026-09-06): copied the packaged 61,596-byte
RC8 image to `D:\firmware.bin` on the removable FAT32 `FIRMWARE` card,
verified read-back SHA256
`fe681860b29ef7a2e1bbadabeb60719a8479fbae19e06e378e7ffc9a2cd00177`,
preserved `FIRMWARE.CUR`, and safely ejected (drive no longer mounted).
This verifies card preparation only, not installation on the Octopus. Live
software was not restarted and no robot motion was commanded.

### Gravity-hold incident and RC9 candidate (2026-09-06)

Owner reports J2/J3 went limp during gizmo jogging, then HOME drove toward
already-pressed switches after the arm was manually put at rest. Runtime log
at 16:16:13 contains P6B1 FAULT_LATCHED detail 32 (queue underrun), immediately
followed by auto-reconnect; correlation with the fall is likely, not confirmed.
The running controller/Commander processes predated the RC8 host and J4 changes.
Owner confirms J4 has always been assembled on the other side of the stop for
this build, including calibration. Await physical/model images before changing
J4 mapping again. No current, speed, direction, limit or model-offset change
was made in the RC9 incident repair.

RC9 introduces required P6B1 capability bit 8 and HOLD_STOP message 13. Stream,
watchdog and limit faults cancel step targets/queues and invalidate all home
references while preserving already-enabled drivers (not enabling others).
Native homing retains torque between phases and on completed axes; rehoming
an enabled TMC checks it without an EN-off reconfiguration. A failed driver
preflight may still disable that driver. Raw STOP message 7 still releases
drivers; the physical E-stop remains a separate main-power cut. Software Stop,
software protective Estop and automatic host DISABLE now use HOLD_STOP.

Reconnect performs HOLD_STOP, never auto-CLEAR; faults remain visible until
explicit Reset. Reset requires acknowledgement, preserves hold and leaves
position unreferenced. Physical HOME always runs the firmware reference
sequence, not a MoveJ to standby, and cancels queued Cartesian targets first.
Incoming pre-stop status cannot restore stale homed flags. Stream samples are
sent individually after the initial 120 ms priming buffer; the independent
250 ms watchdog and bounded underrun fault remain enforced.

RC9 binary is packaged under `SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc9/`.
Not flashed; live services not restarted. Software holding torque is not a
mechanical brake and cannot guarantee support during overload, driver faults,
MCU reset or power loss. Keep the arm supported until low-speed physical
acceptance and inspection after belt slipping; do not resume Cartesian/gizmo
testing until J4 alignment is verified from the forthcoming images.

RC9 SD preparation follow-up (2026-09-06): replaced the card's retained RC8
`D:\firmware.bin` with the 61,868-byte RC9 candidate, verified read-back SHA256
`93d13fc39de07ac4e826b18552129f8092a6971026ed249cdf9e72974d616165`,
preserved `FIRMWARE.CUR` unchanged, and safely ejected with unmount verified.
The overwritten RC8 image remains available in the local RC8 distribution.
This records card preparation, not MCU installation. No live-service restart
or motion command occurred; matching updated host services are still required.

### RC10 stop and ready behavior (2026-09-06, not deployed)

RC9 host services were restarted after the owner confirmed arm support and
motor power off; COM4 capability/profile handshake and HTTP 8080 were verified.
Subsequent owner testing reported unwanted repeated homing via Reset-to-Ready.
Owner was unsure whether software stop failed to halt or merely retained torque.
They explicitly requested stopping motion while moving and torque release when
stationary. The RC10 UI always sends an acknowledged protective stop first and
offers torque release with an explicit mechanically-supported-arm checkbox.
It never automatically releases J2/J3 just because reported speed becomes zero.

RC10 requires capability bit 9. HOLD_STOP/CLEAR payload byte 1 requests retaining
an already valid reference, only when firmware has no fault, no running/home
task, no queued/remaining steps, zero stepper speeds and J2/J3 enables asserted.
It preserves the existing homed/manual flags; it never invents a lost reference.
Empty HOLD_STOP on reconnect still invalidates. Moving stops, faults, raw STOP
torque release and reconnect still require Home. The owner must rehome after
any actual sag/manual displacement or power loss: open-loop commanded enable
state is not physical torque/position feedback, especially with USB power alive.

Ready now queries the post-Reset host reference rather than an old UI flag and
skips Home only when valid. A separate UDP stop endpoint avoids the normal
request lock; jog no longer discards pending datagrams; firmware stop ACK is
required before reporting success. Disabled controllers cannot execute queued
work, and cancelled planner command indices are ignored even after Reset.
The software-stop dialog's explicit release uses raw STOP and invalidates home.
No physical E-stop circuit, current, speed, calibration or J4 mapping changes.
RC10 image is 62,156 bytes; SHA256
`542e288ab64d7bb614a241d4eda5585cc8d531c52b54a77db47baf95dfc5a1d6`.
No SD write, service restart, motion or motor release was performed for RC10.
Verification: normal PlatformIO build and firmware/profile verifier passed;
132 offline host/UI-handler/protocol/native-firmware regression tests passed
in 36.54 seconds. Both calibration JSON hashes remain unchanged. These are
offline checks, not physical validation of stopping distance or holding torque.

RC10 SD preparation (2026-09-06): copied the 62,156-byte RC10 image to
`D:\firmware.bin` on the verified removable FAT32 FIRMWARE card (USB disk 2),
verified SHA256 `542e288ab64d7bb614a241d4eda5585cc8d531c52b54a77db47baf95dfc5a1d6`,
preserved existing 61,868-byte FIRMWARE.CUR unchanged, safely ejected and
verified unmount. MCU installation is not yet verified. No live-service restart,
robot motion or torque release occurred; matched host restart remains required.

RC10 startup follow-up (2026-09-06): after owner support/power-off confirmation,
matched services were restarted and COM4 RC10 capability/profile handshake was
verified; Commander was opened in Chrome. No UI motion command was sent by the
agent. Subsequent owner testing produced disabled-controller Home rejections
after queue-underrun fault 32; the UI previously logged these without a notice.

### RC11 Home and visual J4 update (2026-09-06, not deployed)

Owner explicitly changes J5 post-home standby from -130 to -50 degrees. Sensor
home remains zero, limits remain -254.25..0, and Cartesian Ready remains the
separate [0,30,30,20,-170,30] target. Both bundled/calibration JSON copies now
have SHA256 `578b63aaee7aee598fe4f2249485c7592c85cec250211eeddbf3abbe29249b91`;
matching firmware profile CRC32C is `2E781EAC`.

Home now explicitly requests acknowledged Reset followed by firmware reference,
even if already homed, and finishes at calibrated standby without MoveJ Ready.
Failures are visible. Home/Stop/Reset clear stale gizmo drag state; a Stop
generation check prevents Home continuation after a concurrent stop.

Fast seek ceiling increases to 270 degrees but is bounded per joint by its
calibrated span plus the existing 5-degree backoff allowance: J1 270, J2 124.536,
J3 95.329, J4 237.694, J5 259.25, J6 270 degrees. J1 remains manual by default
and J6 sensor homing remains disabled. Existing raw asserted-switch guards,
J2/J3 positive initial release, gentle homing speeds and hold preservation remain.
Host sequence timeout is 600 seconds; independent motion/watchdog bounds remain.

Owner requested an additional J4 180-degree rotation on the 3D model ONLY.
The scene L4 transform adds pi radians without changing physical calibration,
joint coordinates or FK/IK. The existing shared J4 model-zero offset remains
53.4375 degrees. This visual adjustment does not validate physical Cartesian
alignment; do not treat rendered TCP agreement or collision safety as proven.

RC11 image: 62,240 bytes, SHA256
`b5fca61153529b5b0f09bd1dc9d37df49572c7a47afc458362d7ab839a5d9b6a`.
Normal PlatformIO build and firmware verifier passed. No SD write, live-service
restart, robot motion or torque release occurred for RC11. Matched firmware and
host deployment is required because the J5 profile checksum changed.
Verification: 139 offline native-firmware, profile, protocol, motion and UI-handler
regression tests passed in 36.65 seconds. These do not establish physical homing
clearance, stopping distance or holding torque under load.

RC11 SD preparation (2026-09-06): copied the verified 62,240-byte RC11 image
to `D:\firmware.bin` on the removable FAT32 FIRMWARE card (USB disk 2).
Read-back SHA256 matched
`b5fca61153529b5b0f09bd1dc9d37df49572c7a47afc458362d7ab839a5d9b6a`;
existing 62,156-byte FIRMWARE.CUR was preserved unchanged. Requested safe
ejection via Windows Shell. No live-service restart or robot motion occurred.
This records card preparation, not MCU installation.

RC11 startup follow-up (2026-09-06): owner requested restart and confirmed arm
support and 24V off. Stopped the verified old controller/Commander processes and
launched matched host software normally. At 18:03:09 COM4 P6B1 handshake verified
profile `2e781eac`; Commander became ready at 18:03:12. The previous connection
failure was old host/profile mismatch, not a missing USB device. Startup issued
its existing Reset recovery; no Home, jog or other motion command was sent.

### J3 Cartesian boundary amendment (2026-09-06, host restart pending)

Owner requests a 90-degree positive J3 Cartesian jogging limit. Replaced the
legacy 0.8-radian upper IK margin (effective ceiling 44.4924 degrees) with a
margin derived from the calibrated upper limit to yield 90 degrees. The hard
limit remains 90.329 degrees; J3 lower margin remains 0.03 radians. Other joint
margins, calibration/profile CRC, physical directions and firmware are unchanged.
This shared IK bound applies to gizmo/Cartesian commands, not just the rendered
arrow. A smaller future hard limit is never expanded. Inward recovery remains
allowed. Thirty offline boundary/profile/motion-audit tests passed; no hardware
motion or service restart performed. No SD update required for this change.

Earlier live logs showed J3 IK boundary rejection followed by a firmware fault
and disabled controller at 18:10:10 and 18:12:03. Changing the bound alone does
not resolve the separate fault-on-unreachable-target behavior or establish safe
Cartesian alignment/clearance; those remain unvalidated.

J3 boundary deployment follow-up (2026-09-06): owner requested restart and
confirmed mechanical support and 24V off. Restarted the identified controller
and Commander processes with updated host code; COM4 profile `2e781eac`
verified at 18:20:22 and Commander ready at 18:20:25. Existing startup Reset
ran; no Home or motion command was sent by the agent. J3 Cartesian 90-degree
boundary is now deployed in host software; firmware and calibration unchanged.

### Recoverable gizmo reach rejection (2026-09-06, restart pending)

Owner requests that unreachable Cartesian targets stop motion but not prevent a
subsequent valid move. Latest incident at 18:23:15 showed J6 IK margin rejection
followed by firmware FAULT_LATCHED detail 32 (queue underrun), not another J3
calibration issue. Genuine stream/watchdog/limit faults must remain latched and
invalidate reference; do not auto-CLEAR or conceal them.

ServoL now uses a separate local IK solver (six iterations, zero random
restarts) to bound search work in the live loop. This is not a guaranteed
wall-clock deadline. On rejected IK, it sends no invalid point, resets its
Cartesian interpolator, and sets IDLE in the same tick. Existing P6B1 FINISH
drains already-validated buffered targets and retains hold/home at the last
valid endpoint. The rejected command fails visibly but leaves controller
enabled; a fresh valid target can run without Reset/Home. No firmware changes,
watchdog relaxation, current changes, joint-limit changes or fault bypasses.

UI now reports asynchronous controller errors, clears stale jog inputs, clears
the old target at drag start, serializes gizmo sends, and flushes the latest
short-drag sample on release. Scene release callbacks await that flush; drag
generation checks prevent a pending release/completion from replaying after
Stop/Home or a newer drag. An invalid drag is ended; start a new valid drag.

Verification: 156 offline regressions passed, then all 11 gizmo tests passed
including two additional tests for async scene release and single-flight sends
(158 distinct tests total). Native guard and fake-serial tests retain genuine
fault behavior; actual local IK tracks small valid targets and recovers after
an unreachable solve. No live restart or robot motion performed. Hardware
clearance, deceleration/holding behavior and Cartesian alignment remain subject
to physical acceptance. This is a host-only update; RC11 SD image is unchanged.

Gizmo recovery deployment (2026-09-06): owner requested restart and confirmed
robot ready/support with motor power off. Updated services restarted normally;
COM4 profile `2e781eac` verified at 18:36:01, Commander ready at 18:36:04 and
HTTP 8080 returned 200. Startup Reset ran; no Home/jog command sent by agent.
Owner asks not to repeat the support/power confirmation when they already say
the robot is ready for a software restart. Treat that explicit readiness as
confirmation for that restart, not blanket permission for motion or future
unannounced restarts.

### RC12 repeated-endpoint settling fix (2026-09-06, not deployed)

Owner reported joint jogging disabled after Ready. Logs twice showed a
trajectory endpoint timeout; read-only status was J2 29.971910, J5 -164.888889,
J6 29.988764 degrees versus Ready 30/-170/30. Remaining steps were J2 10,
J5 -184, J6 1. Offline transport reproduction showed repeated final targets
receive zero rate hints. Firmware unconditionally converted those to 1 pulse/s,
causing unfinished axes to creep until the unchanged five-second host timeout.

RC12 preserves the stepper's existing bounded max speed only when a zero-rate
sample repeats the SAME target and position has not yet arrived. Explicit
nonzero rate changes and new targets/reversals retain their prior behavior;
zero-displacement samples still cancel old targets without enabling axes.
Hard rate caps, acceleration, sensor guards, holding, watchdog, timeout and
all calibration/home settings remain unchanged. No timeout bypass or relaxed
position equality. Host timeout diagnostics now include target/feedback/delta
steps to make any remaining tracking failure identifiable.

Native tests compile the production p6_apply_setpoint function against test
doubles, reproducing the J5 lag and verifying all-six-axis rate retention,
explicit slower requests, reversals, hard caps, cancellation and guard faults.
79 focused native/host/motion/stop/gizmo regressions passed in 20.57 seconds;
normal firmware build and verifier passed. RC12 image is 62,272 bytes, SHA256
`21f5e8a5836234c98f26d34e6287a7cc0ec3396b82f809ac4b60cb65fd42b829`.
Profile SHA256/CRC remain unchanged (`2e781eac`). No SD write, restart or motion
performed. RC12 installation is required for the settling fix; a host restart
loads the additional timeout diagnostics. Physical endpoint acceptance pending.

RC12 card preparation: copied 62,272-byte RC12 to the verified removable FAT32
FIRMWARE card on D: (USB disk 2); read-back SHA256 matched
`21f5e8a5836234c98f26d34e6287a7cc0ec3396b82f809ac4b60cb65fd42b829`.
Preserved existing 62,240-byte FIRMWARE.CUR unchanged, safely ejected and
verified D: no longer accessible. No service restart or robot command sent.
Card preparation does not verify installation on the MCU.

RC12 host restart follow-up (2026-09-06): on owner's restart request, stopped
only the identified controller/Commander processes and launched normally.
COM4 capability/profile handshake (`2e781eac`) succeeded at 18:51:47 and
Commander ready at 18:51:50; HTTP 8080 returned 200. Startup Reset ran, no
Home/jog/motion command sent by agent. This handshake verifies compatibility,
not exact RC12 binary identity (RC11 shares the profile/capabilities).

### RC13 owner Ready-pose amendment (2026-09-06, not deployed)

Owner sets elbow J4 Cartesian Ready default to 53 degrees instead of 20.
New joint-space Ready pose is `[0,30,30,53,-170,30]`. Home/standby remains
`[0,0,0,0,-50,0]`; J4 model offset/render-only rotation, physical directions,
limits, speed/acceleration and all homing procedures are unchanged. RC12
same-target endpoint-settling fix is retained.

Both authoritative/bundled calibration JSONs now have SHA256
`658c529ae841dc76817b76bd308c84e7d9acb1ed7443cbcdcfd99dd11cf39a0e`.
Whole-profile handshake CRC changes to `4be75aa8`, so RC13 firmware is required
alongside restarted updated host services. No SD write, live-service restart
or robot motion performed during this amendment.
Verification: 50 offline host/profile/gizmo/Ready regressions and 8 native
firmware tests passed. Normal build/verifier passed; RC13 is 62,272 bytes,
SHA256 `3f74f659ffa8ebe84184817ab077fe2489d2bd887d3838909aa2f65928b0149a`.
Physical acceptance of the newly selected Ready pose remains pending.

### Shared J4 half-turn / TCP alignment repair (2026-09-06, restart pending)

Owner reports the TCP gizmo remains at the pre-half-turn tool position and
requests a fix. Moved the existing render-only L4 +pi rotation into the shared
mapped URDF. Because MODEL_SIGN[J4] is -1, the equivalent model offset is
53.4375 - 180 = -126.5625 degrees. Removed the Commander-specific render-only
offset to avoid applying the rotation twice. The corrected FK/tool frame and
IK now share the displayed assembly geometry for live/editing modes.

Physical sensor homing, joint zeros/raw signs, limits, J5 standby -50 and J4
Ready 53 are unchanged. Cartesian poses and inverse-motion calculations change
with this geometry; physical TCP alignment/clearance still needs validation.
No extra firmware change for this repair: pending RC13 is still needed for the
earlier Ready-profile checksum update. Both profile JSON hashes remain
`658c529ae841dc76817b76bd308c84e7d9acb1ed7443cbcdcfd99dd11cf39a0e`.

70 offline profile/FK/IK/streaming/pipeline regressions passed in 19.73 seconds.
Tests compare the corrected full TCP transform to the former rotated display
at zero, home standby, Ready and two other configurations; verify no second
render offset; retain physical J4 step conversion, limits and directions.
No restart, robot motion, SD write or GitHub update performed.

Owner's separate grouped-homing request (J1+J2, then J3, then J4+J5+J6) remains
unimplemented pending the outstanding J6 sensor-enabled/skip clarification.

### RC14 grouped homing / model appearance (2026-09-06, not deployed)

Owner now explicitly says to skip J6 homing and implement the grouped plan,
resolving the clarification above. Native Home stages are J1+J2, then J3,
then J4+J5+J6. J1 remains manual by default until repaired and explicitly
switched to Auto. J6 sensor seek remains disabled, using the existing marked
temporary zero reference. Thus today's moving groups are J2, J3, then J4+J5.

Each active member has an independent saved MotionTask and runs the existing
bounded seek/release/re-latch/final-clear or standby procedure each loop.
Entire groups preflight before scheduling pulses; all members must finish
before the next group starts. J5 must finish its -50-degree standby. Faults
and stops clear all saved tasks, cancel targets, invalidate references and
preserve already-enabled hold. Existing switch, watchdog, rate, acceleration,
travel, current and physical direction constraints remain. Enable settling
delay applies on a new enable edge, not each phase on an already enabled axis.

Profile motion metadata now records home_groups and its flattened home_order.
Both profile JSONs have SHA256
`4cef5b6b4c963d35f7ec64171260ab5ed0422ecef4164d2ea1612d5e66976797`;
firmware profile CRC is `b9db3558`. Ready stays [0,30,30,53,-170,30], and
the pending shared J4/TCP correction is retained. RC14 image is 62,888 bytes,
SHA256 `5ce8d535f1c05cc9155be81ff204ff836244834e9098dc468ce1bec0e08fd636`.

Model Appearance dropdown hover temporarily highlights only matching robot
components in cyan, with original materials restored when moving away or
closing the menu. Preview does not change saved appearance; collision red
retains priority. Color choices are Gray, Black and Yellow. Existing saved
colors remain until explicitly changed/reset.

Verification: 8 native firmware checks and 66 offline host/profile/stop/home/
gizmo regressions passed; normal build and verifier passed. Isolated NiceGUI
browser test used actual controls and scene material methods with dummy meshes
and no robot connection; verified individual hover, switching/restoration,
menu dismissal and the three-choice color application. These checks do not
validate physical simultaneous-homing clearance or holding under load.
No SD write, live-service restart or robot motion performed. Deploy matched
RC14 firmware and restart host services together before using these changes.

RC14 card preparation (2026-09-06): copied the 62,888-byte RC14 image to
D:\firmware.bin on the verified removable FAT32 FIRMWARE card (USB disk 2).
Read-back SHA256 matched
5ce8d535f1c05cc9155be81ff204ff836244834e9098dc468ce1bec0e08fd636.
Existing 62,272-byte FIRMWARE.CUR was preserved unchanged. Safely ejected
and verified D: is no longer mounted. No host restart or robot motion sent;
MCU installation remains unverified and matched host restart is required.

RC14 host restart (2026-09-06): on owner's restart request, stopped only the
identified controller/Commander processes and launched matched services normally.
COM4 P6B1 profile b9db3558 handshake verified at 19:37:00; controller ready
at 19:37:02, Commander ready at 19:37:03 and HTTP 8080 returned 200. Existing
startup Reset ran; no Home, jog or other motion command sent by agent.
Updated host appearance controls, grouped-homing profile and pending shared
J4/TCP geometry are now loaded. Handshake verifies profile/capability compatibility;
physical simultaneous-homing acceptance remains pending.

### Owner motion showcase program (2026-09-06)

Added `SOFTWARE-FIRMWARE/windows/waldo_commander/programs/mattj_motion_showcase.py`
and its companion usage Markdown. It captures the current TCP as its center,
requires existing home reference/stationary joints/empty queue, then makes one
30-move pass: 20 mm world-axis lines, an 8 mm XY circular orbit using four
MoveC arcs, a 16 mm vertical square, and fixed-XYZ roll/pitch/yaw sweeps of
plus/minus 5 degrees. Speed and acceleration fractions default to 0.10.
Each section returns to the captured pose. No automatic Home/Reset, gripper,
TCP-offset, release, firmware, profile or host-service changes.

Each live move explicitly checks acceptance and command completion; rejection,
timeout, exception or Ctrl+C requests priority protective Estop preserving
enabled hold, without automatic recovery. Commander preview uses its actual
offline client rather than requiring live status or command acknowledgements.
The `--check` mode never connects to the controller: 372 sampled poses passed
owner Ready FK/IK checks. Ten tests passed, including all 30 moves through
Commander's real offline trajectory-preview pipeline (97.24 seconds total).
No robot motion was executed. This establishes model/preview compatibility,
not physical clearance, TCP alignment or safety of an arbitrary starting pose.

Model gray amendment (2026-09-06, Commander restart pending): changed the Gray
palette choice from #808080 to light silver/steel #c0c7ce. Existing saved
#808080 component colors resolve to the new shade when the scene loads.
Black/yellow and other custom colors remain unchanged. Import and palette
checks passed; no live-service restart, firmware or motion changes performed.

Showcase pose-format fix (2026-09-06): aggregate status.pose is a flattened
16-value transform, not six Cartesian coordinates. Live demo now calls
client.pose() for mm/degree XYZ/RPY and rejects None/malformed/nonfinite poses
before motion. Updated named program and generated .runtime/untitled.py copy;
the editor's unsaved buffer must be replaced by reopening the named program.
Twelve focused regressions passed with a realistic 16-value status pose,
including rejection/timeout/interrupt behavior. Preview path is unchanged.
No robot motion or host restart performed; no restart needed for script fix.

Showcase standby / preflight repair (2026-09-06): reported XYZ
[-28.7269084975,72.6299428762,220.9339275088] exactly matches calibrated
Home standby [0,0,0,0,-50,0], not Ready. Read-only host status confirmed
standby, homed=true, tool NONE and zero TCP offset. Controller logged
IK partial-path failure (100/101) then the script's protective Estop.
The sync-client no-running-event-loop traceback context was not the fault.
Demo now rejects standby with a Press Ready message before any movement.
For other starts, it locally plans all complete trajectories with the real
DryRunRobotClient from actual joint angles and current TCP offset (NONE tool),
rejects errors/partial validity, and rechecks home/angles/speeds/queue/tool/offset
before the first command. Limits and firmware faults are not bypassed.
Seventeen offline tests passed in 106.72 seconds, including full 30-move
Ready preflight and refusal on standby/partial paths/stale state. No robot
motion or host restart performed. Reopen named mattj_motion_showcase.py to
replace stale Untitled editor content; script changes need no host restart.

Help and script-preview repair (2026-09-06): Help now uses a responsive
600x480 maximum frame with internal scrolling, a width-constrained tutorial
stepper and 180px videos. Verified the actual Help component in an isolated
browser server; Commander restart is pending for UI/source changes. Added
syntax validation before launching editor programs. Repaired duplicated
conditions/lines in saved and runtime untitled.py, retaining the original at
tmp/untitled-before-indent-repair.py. The showcase now exposes main() because
Commander previews run under __simulation__ and explicitly call main(); the
previous __main__-only entry point generated no preview segments. Real isolated
preview execution now produces all 30 segments from Ready. Seventeen focused
tests passed (110.21s), and all changed Python files compile. Opened corrected
mattj_motion_showcase.py as the active program in the user's Commander tab;
the older Untitled editor tab remains open. No live robot motion or live-service
restart performed; isolated Help test server stopped after verification.

Owner-requested host restart (2026-09-06 20:34 local): restarted identified
controller/Commander services in Hardware COM4 mode. Verified P6B1 profile
b9db3558 handshake, controller and Commander ready, HTTP 8080 status 200.
Compact Help, syntax validation and silver appearance source changes now loaded.
Normal startup Reset ran; no Home, Ready, jog or script motion sent by agent.

Repeated preview indentation repair (2026-09-06): stale Untitled had been
saved over repaired disk content, with duplicate conditions and duplicate live
entrypoint calls. Backed it up at tmp/untitled-before-second-repair.py, closed
the stale browser editor, restored Untitled and runtime copies from the tested
named showcase, and reopened corrected Untitled in the live editor. Removed
extra blank tab. Saved sources hash-identical and py_compile passed. No host
restart or robot motion performed.

Preview/Play responsiveness root-cause repair (2026-09-06 20:48 local):
Commander log showed eleven retries of unhomed/zero-segment preview in ~40s,
then sim12 starting after Home without completing. Launcher sets
WALDO_SKIP_PROCESS_POOL_WARMUP, which _is_test_environment treated as permission
to use in-process threads. Preview permanently replaced backend RobotClient
classes in that process; cancellation did not stop threads. MockTimeModule also
froze perf_counter/monotonic used by planner deadlines. Failed simulations did
not snapshot attempted position, causing repeated retries after failed Play.

Production preview now always uses disposable isolated_preview subprocesses,
with a 180s wall-clock limit and Windows taskkill /T cleanup on timeout/cancel
(to include venv launcher children). No thread fallback. Preview clocks stay
real; only sleep is mocked. Failed attempts record input joints and homed state;
a new home state or >0.5deg change triggers a retry, unchanged failure does not.
Play cancels pending preview. Deleted-page log writes are guarded and script
output prefers the rebound UI client. Live home/IK gates remain intact.

Validation: 19 focused regressions passed; real infinite-program timeout and
cancellation tests verified launcher and child process exit. Real subprocess
showcase at Ready generated all 30 segments with trajectory data; unhomed run
returned rejection and zero segments. Actual PathRenderer rendered the resulting
line/orbit/square in an isolated NiceGUI scene, visually verified. Updated durable
showcase integration regression to cross production subprocess boundary.
Commander-only service restarted, retaining controller process; HTTP 200 and
ready log verified. Normal Commander startup Reset ran; no Home/Ready/script
motion sent. Live browser had another active session, so verification did not
take it over. Archived previous error log at tmp/commander-before-preview-fix.log.
App preview still requires home reference and reachable start (demo: Ready).

Test.py indentation repair (2026-09-06): current log identified Saved Test.py
before the latest compile failure; repaired Untitled on disk was still correct.
Test.py contained old and replacement lines together (duplicate condition,
status.pose assignment, options and double live execution). No custom path or
parameter changes. Backed up to tmp/Test-before-repair.py, closed the Test.py
buffer, replaced its saved content with verified named showcase, and reopened
Test.py as selected live editor tab. All top-level saved .py programs compile;
Test.py byte-identical to verified showcase. No evidence established that the
app itself synthesized the duplicate lines. No service restart or motion sent.

Route visibility repair (2026-09-06): successful Test.py live run completed
21:00:30; full automatic preview completed 21:02:10 with 30 segments. Show
Route was already enabled. Isolated dynamic-render and full UrdfScene tests
confirmed paths were created; hiding robot meshes exposed the tiny flange-area
route. Added RoutePolyline JS component with depthTest/depthWrite disabled and
renderOrder=1000, preserving points, validity colors, dashed style and opacity.
Planned paths now overlay occluding STLs. Show Route description explains this.
Full-scene browser verification passed (30 slots/33 objects); model restored
solid after temporary diagnostic transparency. No motion commands sent.

Commander UI reattached 21:15:17 using new opt-in PAROL6_UI_ATTACH_ONLY=1 in
hardware mode: skips startup Reset and stored setting writes. Mock check proved
attach-only sends neither Reset nor simulator switch; ordinary hardware startup
still resets. Controller remained running. Separately COM4 disappeared then
reconnected 21:15:41; current preview rejects unhomed state, so Home/Ready is
required again before generating current paths. Reopened saved Test.py. Test
servers on 8097/8098 stopped, temporary browser tabs closed. UI reattach alone
does not restore controller home reference after a hardware reconnect.

Preview diagnostics and progress repair (2026-09-06 21:32 local): fixed
PathPreviewClient returning True for rejected empty-trajectory results; now
returns False and deduplicates identical per-line errors. Test.py's existing
False check stops at the first rejected move. Position-triggered simulations
wait for homed and stationary state, preventing retries during homing. Retain
the launching joint snapshot so motion during planning causes a later refresh.
Default-script skips also record their inputs. Progress now reports completed
move checks and elapsed seconds from the isolated worker, and loading cleanup
uses run ownership so an older cancelled preview cannot hide a newer one.

Profiling found real work, not a hung loop, in the portable kinematics solver
and TOPPRA Cartesian velocity checks. Numerical trajectory algorithms and live
motion gates were not changed. Full Test.py preview generated all 30 paths in
95.67s with progress updates; unhomed test produced zero paths and one home
diagnostic. 24 focused tests passed, plus real Windows timeout/cancel child
cleanup. Actual playback bar + SimulationEngine + PathVisualizer browser
harness completed two Cartesian segments, displayed the populated timeline,
and cleared its loading indicator. Success/failure/cancel/exception lifecycle
regressions passed. Temporary offline browser/server closed after verification.

Commander-only restart reused the existing controller and attach-only skipped
startup Reset. New launcher PID45944 recorded in session.json. Reopened saved
Test.py in live browser. COM4 disappeared 21:32:54-21:33:05 and reconnected
21:33:06, clearing home; this was logged by the retained controller. Live
preview then rejected once, cleared loading, and did not retry unchanged state.
No physical Home, Ready, Reset, jog, or program execution sent by agent.

Owner-requested standard demo appearance and large routine (2026-09-06):
inspected the README-linked demo_showcase.mp4 from Jepson2k/Waldo-Commander
(asset 61c5aec4-9611-4f61-b1b0-35f25931e11e), including its loading bar,
colored routes, direction arrows, circles, and base sweeps. Restored the
checked-in upstream playback.py and PathRenderer visual behavior: plain blue
indeterminate bar, no move-count/time label, normal depth-tested colored
polylines and arrows. Removed RoutePolyline overlay JS and worker progress IPC.
Kept subprocess isolation, cancellation cleanup, rejection handling, and
stationary/homed retry gates.

New standalone programs/mattj_dramatic_showcase.py: 35 moves, 160mm X/Z
sweeps, 120mm Y sweep, 100mm-diameter XY orbit, 100mm XZ square, 10-degree
fixed-point wrist pivots, and J1 sweeps through -75/-150/0 degrees. Drawing
center is 70mm forward of Ready. Full path extent ~226x403x160mm. Preview-only
client is positioned at Ready so drawing works without homing physical hardware;
live execution requires actual homed/stationary Ready, NONE tool, empty queue,
full trajectory preflight, and unchanged current state before issuing moves.
Existing small showcase/Test/Untitled files were not replaced.

Initial 160mm Y sweep had a partially unreachable tail despite coarse IK
sampling passing. Reduced Y to 120mm and full final 35-segment production
subprocess preview passed with every segment valid (122.08s). Fixed preview
wrapper reporting partial-trajectory errors as successful; it now preserves
invalid visualization while returning False/diagnostic to the script, so this
demo stops at a rejected segment. 29 focused regressions passed; final sampled
check passed 1839 poses/joint targets. Standard renderer browser check showed
35 segments/150 objects with enlarged routes outside the resting wrist.

UI reattached without Reset at 21:53:24, retained controller PID41548, new
Commander launcher PID17980. New dramatic program opened in live editor at
21:54:58. Plain blue loading bar visually verified. No physical motion sent.
Portable planner performance was not changed; full preview is still about two
minutes for this larger program, not the native backend's demo-video latency.
Live verification completed 21:57:09: automatic preview generated all 35
segments; screenshot confirmed standard green/purple/blue routes with arrows
and populated timeline, with the plain blue loading animation gone. No progress
text remained. Temporary verification server/browser closed. New program stays
selected in the user's Commander editor. Live preview took ~130s.

Owner-requested removal of duplicate script trajectory preflight (2026-09-06):
removed preflight_moves() and its automatic invocation from the active dramatic
showcase only. Retained quick Ready/home/stationary/tool/queue/current-state
checks, per-command controller planning, completion waits, and protective-stop
handling. The optional --check CLI and Commander's normal preview remain.
Preserved the owner's unsaved SPEED=0.25 and ACCEL=0.25 edits by saving the
buffer first, then applying only the preflight removal and closing/reopening
the saved program. Four focused tests passed, including executing all 35 mocked
commands with DryRunRobotClient construction forbidden. No physical motion or
host restart sent. Preview geometry unchanged.

Preview performance and 50% dramatic-program speed (2026-09-06):
Profile found repeated Python URDF forward-kinematics construction (including
SciPy Rotation creation for every joint) dominating portable planning. Added
services/preview_kinematics.py: Numba-compiles the same chain multiplication,
retaining the existing IK solver, numerical Jacobian, sampling, limits, and
per-command validation. Enabled only in isolated_preview's subprocess entry
point for PAROL6; importing it does not patch the controller/native backend.
Cached chain data invalidates on URDF reload; tool transform is read each call.

Full 35-move benchmark at SPEED=0.50, ACCEL=0.25: original 108.609 seconds,
accelerated isolated worker 44.015 seconds. All 35 segments valid, identical
sample counts and joint samples; maximum Cartesian point difference 1.67e-13
mm, maximum duration difference 1.52e-9 seconds. Seventeen focused tests passed
including mixed/fixed/prismatic/zero-axis URDF, changing tools, random owner
FK/Jacobians, preview lifecycle cancellation/timeout, and script motion kwargs.

Active mattj_dramatic_showcase.py now uses SPEED=0.50 and ACCEL=0.25; no duplicate
script preflight reintroduced. Closed/reopened clean editor tab to load changes.
Live UI preview started 22:21:21 and finished 22:22:05 (44 seconds), 35 segments.
Screenshot verified standard colored paths/arrows and completed timeline
3:55.4 (previous 7:32.1 at 25% speed), with plain blue loading animation retained
during generation. No robot commands or controller/UI restart issued by Codex.

### RC15 two-stage homing amendment (2026-09-06, built; not flashed)

Owner requested J3/J4/J5/J6 simultaneously, keeping J6 disabled. Native masks
are now {0x03,0x3C}: J1+J2, then J3+J4+J5+J6. J1 mode is unchanged; current
manual default means moving groups J2 then J3+J4+J5. J6 retains temporary zero
without sensor seeking. Existing stage preflight, independent MotionTask phases,
all-members completion, J5 -50-degree standby, fault/stop/hold behavior and all
motion constraints remain. Startup home_sequence diagnostic updated accordingly.

Both owner profile files have SHA256
9ab35616ad27f6752ac16c75a38a3591b5d70b7c8fc9781ec89b21eff60a97ff,
matching firmware CRC32C 37E52C4C. Host source hash validation, profile tests,
firmware version/build/verifier/packager all updated to RC15. Current running
host/controller were not restarted or sent motion. On-disk updated host profile
requires RC15 board firmware for the next connection; RC14 CRC is incompatible.

17 native production-function and owner-profile tests passed, including both
J1 modes, J3/J4/J5 simultaneous pulses, no J6 pulses, completion waiting and J3
failure stopping peers. Normal PlatformIO build and firmware verifier passed.
Release SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc15/firmware.bin is 62,888 bytes,
SHA256 a31e91341897157de577d1412d1c5b749f0e6642fa42adaea979e94cb96360b8.
D: removable SD reader reports zero capacity/no filesystem: no card available;
image has not been copied or flashed. Install RC15 before restarting host.

2026-09-07: Owner inserted SD and requested firmware transfer. Verified D: as
removable FAT32 FIRMWARE volume; copied RC15 to D:/firmware.bin. Read-back
SHA256 matches a31e91341897157de577d1412d1c5b749f0e6642fa42adaea979e94cb96360b8,
62,888 bytes. Existing FIRMWARE.CUR preserved. Board flashing not yet confirmed.

2026-09-07: Created programs/mattj_rcm_80mm.py using parol6-movement-programs.
SPEED=0.70, ACCEL=0.70. Requires owner Ready, NONE tool, zero starting TCP offset,
homed/stationary robot and empty queue. Temporarily sets virtual TCP [0,0,80] mm
in local +Z, then uses 10 Cartesian orientation moves at fixed virtual XYZ:
8-degree tilt cone with +/-10-degree roll, ending at the starting orientation.
Original offset restored on success. On failure protective stop is requested,
offset left as-is with explicit recovery message; no auto-return/reset/release.
No extra script preflight. Zero speed or acceleration sends no commands.

Full isolated offline preview: 10 valid segments in 22.20 seconds, duration
7.676 seconds. Quantized-model virtual XYZ spread <0.05 mm on each axis.
All six joints participate; ranges in degrees [6.114,3.699,3.919,19.722,15.778,
21.303]. Final sampled joints exactly equal initial Ready joints. 23 mocked
control/zero/invalid/start-state/failure/offset-restoration tests passed.
No physical execution or host restart performed. With virtual TCP at RCM, the
standard TCP path is concentrated at the pivot; joint playback shows arm motion.

2026-09-07 RCM offset-confirmation failure fixed: SET_TCP_OFFSET was still in
ack_policy.SYSTEM_CMD_TYPES although server executes it as a queued MotionCommand.
AsyncRobotClient._send discarded its real queued index and returned success=1;
RCM wait_command(1) completed on old history before the offset was applied.
Moved SET_TCP_OFFSET to QUEUED_CMD_TYPES and documented return/wait semantics.
32 focused API/offset/RCM tests passed, including wire ACK index 57 and timeout.
No geometry change or host restart needed: the next script subprocess imports
updated editable client code. Read-only live check found offset [0,0,80], homed.
After confirming stationary state and empty queue, restored [0,0,0] via actual
queued index 33, waited for completion and queried zero successfully. No physical
motion command, Reset, Home or routine execution sent during repair.

2026-09-07: Reworked RCM into new programs/mattj_rcm_80mm_smooth.py (old file
preserved). SPEED/ACCEL remain 0.70. Uses a single move_p command with 65
orientation waypoints, fixed virtual +Z80 mm TCP, two revolutions with a smooth
sin-squared tilt envelope, max tilt50deg and roll45deg. No separate move_l waits;
the planner parameterizes the complete process path once. Zero slope entry/exit,
returns to initial Ready and restores TCP offset on success. Same start/stop
checks and corrected queued TCP offset acknowledgement handling retained.

23 mock program regressions passed. Entire isolated preview passed as 1 valid
segment; 11.06sec calculation, 23.038sec duration. All joints participate with
ranges [14.228,14.357,19.062,101.5,70.806,136.135] degrees. Preview sample
zero-offset toolhead XYZ extent [57.262,75.710,62.877] mm; max virtual pivot
deviation0.291mm, no repeated interior joint samples and exact final Ready joints.
No physical robot motion or host restart issued. Standard path preview remains
concentrated at virtual pivot; playback shows actual broad arm motion.

2026-09-07 smooth RCM live failure: controller logged WinError10040; encoded
65-waypoint MoveP packet is 3603 bytes but UDPTransport allocated 1024-byte
receive buffer. Windows discarded packet before planning, causing acceptance
timeout. Changed default receive buffer to 65535; real localhost UDP round-trip
and decoded65-waypoint regression plus ACK and script guards:26 tests passed.
Movement-program skill now requires encoded payload/real transport validation
and retaining specific prevention/regression lessons after each program fix;
also recorded earlier queued TCP-offset ACK mismatch. Skill validator passed.

Confirmed old robot stationary, queueempty, offset80. Offset restoration attempt
was rejected because script protective stop had disabled controller; no Reset
or motion sent. Restarted only identified controller process tree (launcher7096)
with same hardware/COM4/profile/noautohome environment, preserving Commander UI.
New launcher2028, ready14:20:52; hardware handshake verified RC15 CRC37e52c4c.
New controller starts with zero TCP offset. No physical routine execution.

2026-09-07 connection recovery: COM4 briefly disappeared twice at14:22:22/32,
then firmware reconnected14:22:37. Direct API ping hardware_connected=True but
Commander indicator remained red even after browser reload. Restarted only UI
launcher3328 ->28248 at14:25:35 with PAROL6_UI_ATTACH_ONLY=1; retained controller
and sent no Reset/Home/motion. Verified green UI indicator and reopened saved
mattj_rcm_80mm_smooth.py. Underlying reason the old UI client stayed disconnected
is not proven; fresh UI client recovery is verified. Record USB dropouts separately
from stale UI connectivity; do not infer hardware disconnect from UI alone.

2026-09-07: Remade programs/demo_showcase.py for owner config, preserving its
original text at tmp/demo_showcase_original.py. Removed SSG-48/gripper/pencil
logic, upstream HOME_ANGLES, auto-home and TCP changes. SPEED/ACCEL=0.70 at top.
Requires homed stationary calibrated Ready, NONE and zero TCP offset. Contains
joint/Cartesian approaches, three XZ circles, three-cycle sine spline, one-process
six-row scan, fixed-TCP wrist rotations, and calibrated Ready return. Drawing
center70mm forward, radius25mm, circle centers spaced55mm. Two half arcs replace
unsupported start=end full-circle form; skill updated with this adaptation trap.

Full isolated preview26/26 valid in46.28sec; duration144.426sec, toolhead extent
80x70x160mm. Every sampled joint within configured limits: J1[-11.395,11.386],
J2[30,63.677],J3[30,75.627],J4[36.222,69.722],J5[-190.167,-137.917],
J6[8.371,52.371]deg; ends exactly at Ready.23 mocked guard/speed/zero/failure
checks and actual encoded-command UDP round trips passed. No physical execution.
# Showcase tool-selection and routine repair (2026-09-07)

The live host retained SSG-48 despite the owner's no-gripper build. The owner
`programs/demo_showcase.py` now selects NONE after stationary/homed/Ready and
empty-queue checks, waits for application, and confirms tool/zero TCP before
reading its start pose. Restored the upstream motion demonstrations omitted in
the first adaptation: blended scan, virtual +Z80 mm TCP straight lines and
TRF roll/pitch/yaw rotations. Pencil/gripper handling stays removed. Successful
completion restores zero TCP. Full owner-profile offline preview returned 31
valid segments; mock execution and localhost wire round-trip regressions cover
the program. This verification did not move physical hardware.

### Endpoint tracking rate repair (2026-09-07)

Owner demo failed with J2 remaining 136 pulses, other joints at endpoint.
RC15 preserves the final quantized rate for repeated endpoints, often 100/s;
that can leave tracking lag uncleared at the unchanged five-second deadline.
SegmentPlayer now supplies endpoint catch-up rates bounded by the current
trajectory sample envelope and 2 joint degrees/s, clearing the rates on the
next trajectory. Exact endpoint completion and stalled-feedback failure remain.
Regression tests exercise P6B1 encoding, lag convergence, stationary axes and
rate isolation. This is software verification, not proof of physical tracking.
Controller restart is required to load this change; not restarted in this turn.
Demo interruption now queries the actual TCP offset rather than always warning
about +Z80. Live read-only status confirmed zero offset and stationary joints.
`n2026-09-07 14:51 EDT: Owner requested host restart. Restarted controller and UI with PAROL6_UI_ATTACH_ONLY=1 (no startup Reset). New controller verified COM4/profile37e52c4c and became ready at14:51:30; endpoint tracking fix loaded from current source.

2026-09-07 movetest recording repair: original source backed up in
 tmp/movetest_original.py. Saved movetest.py and identical untitled.py contained
non-waiting home(), duplicate first pose and two move_l destinations. Replaced
startup with manual Home/Ready guards and context-managed client; retained both
distinct poses and .70/.40 controls. Even from a valid first-point joint approach,
the Cartesian connection to point two failed offline IK. Both destinations now
use move_j(pose=...), two valid full offline segments. This changes connecting
paths and does not fix the reported mechanical shoulder stall. No physical run.
PAROL6 blank-program template now guards Home/Ready, without auto-home. UI must
restart to load that template. Stepping bootstrap closes bare clients in finally;
explicit wrapper.close bypasses blend flushing to preserve failure semantics.
Skill records cause, path-change disclosure and cleanup regression requirements.

2026-09-07 camera workflow: added Joint move (default) / Straight line selector
beside camera. New camera action appends to EOF, preserves existing points,
and records actual joint angles for joint mode. Rejects unhomed/disconnected/
moving/incomplete joint status and concurrent recording/playback. Requires
teaching-style top-level rbt client; prompts New for structured custom scripts.
Old cursor re-teach service remains but normal camera no longer overwrites.
15 capture/startup regressions passed; complete new-template two-point offline
preview returned two valid segments. UI-only restart launcher10604 attach-only,
controller retained. Verified live selector/default template and unhomed capture
rejection. No physical motion issued. Movement-program skill updated.

2026-09-07 endpoint creep correction: owner confirmed quick slowdown followed
by a slow final few degrees. Removed the arbitrary 2 deg/s catch-up cap added
in the earlier endpoint timeout repair. Catch-up rates remain bounded by this
segment's sampled peak and COMMISSIONING_MAX_DEG_S, with exact endpoint checks,
firmware acceleration and five-second fault deadline retained. Regression checks
cover faster residual convergence in a rate model, slow moves, hardware caps,
stationary axes and stalled feedback. 38 distinct tests passed. This does not
establish physical settling time or repair shoulder torque. Skill updated.
Change is on disk; hardware host has not been restarted for this correction.
2026-09-07 15:50 EDT: Owner requested restart; restarted host/UI attach-only without startup Reset. Controller ready15:50:47 and COM4 firmware/profile handshake verified. Endpoint creep correction now loaded.

### RC16 endpoint jitter fix (2026-09-07)

Confirmed in an offline reproduction using pinned AccelStepper1.64: RC15 calls
run() toward each host 10ms trajectory point, causing a second stop profile and
lag. A six-axis smooth test ended 6/647/273/162/162/505 pulses short. The earlier
host peak-rate endpoint boost then created a second acceleration; the initial
2deg/s cap merely turned it into creep. Those host boosts have now been removed.

RC16 uses timing-derived runSpeedToPosition rates for native P6B1 playback only.
Legacy/manual homing/jog/coordinated services retain their acceleration control.
Enqueue validates sampled velocity and acceleration (one/two-step quantization
allowances), rejects period changes midstream, retains position/sensor limits,
watchdog, priority hold-stop and exact endpoint timeout. Native timing test with
the actual library reaches zero endpoint residual on all axes; native guard
checks and host tests:66 selected tests passed. One expanded native execution
was temporarily blocked by Windows Application Control; the exact binary later
ran without modifications/security changes and the suite passed on retry.

New TIMED_SAMPLE_PLAYBACK capability bit10 gates corrected host against RC15.
Build script and firmware/version verification updated to rc16. Artifact:
SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc16/firmware.bin,63656bytes,
SHA256 0bc5ce68321c50351d32bb5925a6a8c584e2eb6f0812c0a362da4e3e044f4413.
Firmware flash AND host restart required; neither performed in this turn.
No physical verification/motion. J2 mechanical stalling and J6 heating remain
separate unresolved hardware issues. Skill updated with the root cause.

2026-09-07 min/max joint jogging repair: Commander logs at16:49-16:51 show
MoveJ validation rejecting J5/J4 targets after reaching decimal joint limits.
Whole-step feedback and degree/radian roundoff can exceed the declared decimal
bound (e.g. J4 8377/36=232.694444 vs232.694). MoveJ now canonicalizes only
floating-point noise or the exact quantized boundary feedback to the configured
bound, without changing the resulting step target, caller's list, or limits.
An additional full step outside is still rejected. This permits holding a joint
at its limit while moving another. Limit-button error notifications now enter
the owning NiceGUI client context; previously notification itself raised an
empty-slot-stack exception. Limit/angle moves now honor the jog accel setting.
Separate earlier INVALID_PAYLOAD firmware faults are not diagnosed by this fix.
Changes require host/UI restart; no physical motion performed for testing.
2026-09-07 17:01 EDT: Restarted controller and Commander attach-only at owner request, loading min/max MoveJ round-trip and notification fixes. Host ready; COM4 unavailable at startup. No Reset/Home/motion issued.

2026-09-07 joint hold mode: added explicit Hold to jog (default) / Step toggle.
Hold sets streaming input immediately without delayed click-to-step fallback;
Step enqueues one increment only on actual pointer-up. Pointer leave/cancel,
button blur, window blur/hidden and mode changes clear input; cancellation never
queues a step. Pointer events support mouse/touch, touch-action none prevents
scroll gestures on jog buttons. Existing 100ms stream timeout/deceleration and
position/speed/accel guards retained. Four offline callback regressions passed;
no physical motion. UI restart required to load.
Owner clarified shoulder stalling seems better, J6 idle heating unresolved, and
requested whatever speed is acceptable for this hardware. No defensible higher
validated limit established; retained36deg/s96deg/s2. Existing selected Servo42C
CR_OPEN Ma values remain J1 1600mA/J2 1800mA; no current written/read back.
Stock saved API limits are much higher and use different drivetrain/hardware;
not substituted for the owner profile. Higher speed qualification deferred
until thermal and loaded shoulder behavior are resolved.
2026-09-07 17:25 EDT: Owner-requested host/UI restart completed attach-only, loading explicit Hold to jog / Step controls. Both services ready; COM4 unavailable. No startup Reset/Home/motion issued.
2026-09-07: Owner standing instruction: always restart host/UI when necessary to activate completed changes, without asking again. Use attach-only startup, no automatic Reset/Home/motion. Restart completed to load jog toolbox height increase from290px to360px (minimum320px).
2026-09-07: Replaced fixed jog toolbox height with content-driven auto height, retaining viewport maximum for small windows and explicit Settings scroll-area height. Host/UI restarted attach-only to apply; syntax check passed.
2026-09-07 model readability: extended reproducible pinned NiceGUI runtime patch with hemisphere fill (.48pi), warm directional key (.62pi), cool fill (.18pi), robot-only Phong shininess35/specular303030 and crease edges threshold40deg, opacity.16, depth-tested/no depth writes/non-pickable. Edges inherit component transforms and preserve subdued styling on material updates. Built once per component; path lines untouched. Applied patch, two existing transform regressions passed, restarted attach-only, inspected active Chrome screenshot with model rendered.
2026-09-07 component colors: replaced vertex-only splitting with clean surface-shell separation at vertex/non-manifold edge contacts. L2 oldpart1 splits1308/572 triangles, L4 oldpart1 splits1040/858, L5 oldpart3 splits564/380. Retain original IDs for largest children; append other shells and inherit prior saved color. Cache shells-v2 invalidates previous grouping. Complex groups producing slivers below2percent remain intact, so not a general CAD semantic decomposition. All geometry preserved; five tests passed, host/UI restarted attach-only. No motion/kinematic/collision changes.
2026-09-07 Forearm component06 color clipping: inspected L4 simplified cover vs housing.18/108 cover face centroids within0.01mm of body faces, many within1nm, confirming coplanar depth conflict. Added targeted polygonOffset(-1,-1) only to robot-component:part:L4:06 mesh materials through reproducible runtime patch; retains depth testing, geometry, position, and saved colors. Runtime patch applied/verified; restarted attach-only.
2026-09-07 default model framing: camera Z and target Z both lowered from0.22m to0.18m, panning model upward without changing view direction/distance. Shared default also applies to reset-view button. Host/UI restarted attach-only.
2026-09-07 program panel animation: top panels now use native140ms fade instead of slide-right, avoiding simultaneous custom keyframe and Quasar transform transitions during editor sizing. Python syntax passed; host/UI restarted attach-only.
2026-09-07 owner prefers smooth slide, not fade: program/top panels now use dedicated wc-panel Vue transition,260ms eased translate3d, entering/leaving left. Separate class avoids old competing slide keyframes. Reduced-motion respected. Syntax checks passed, host/UI restarted attach-only.
2026-09-07 corrected slide regression: custom wc-panel transition lacked built-in absolute leave positioning, stacking incoming I/O below outgoing Program. Quasar also passes null transition name when opening from closed, yielding Vue null-enter/leave classes. Added top-left absolute leave and matching null/v fallback slide phase styles. Restarted host/UI attach-only; live Chrome DOM checks during Program<->I/O show bothtop12px and incoming negativeX interpolation. Closed->Program verified null-enter-active transform negativeX with260ms transition; restored I/O tab.

2026-09-07 first Ready endpoint fault: controller logs show duplicate Reset/Home requests and duplicate Ready submissions at18:06:08, followed by firmware INVALID_PAYLOAD detail0 at18:06:22. Found reproducible planner race: player inactive while first command is still planning caused a second accepted command to overwrite predicted endpoint with old feedback, generating a discontinuous repeated home-to-Ready path. Added pending command tracking through output consumption (including blended indices), cleared on cancel/stop; feedback snapshot only when both player and planner idle. Ready callback now ignores reentrant requests until move_j(wait=True) completes and reports completion/failure accurately. Offline two-Ready planner regression confirms second starts at first endpoint; callback failure/duplicate regression passes, plus21 existing pipeline tests. Physical cause consistent with logs but no hardware move performed to validate. Firmware guards and homing requirements unchanged.

2026-09-11 jog position-unknown investigation: saved logs in tmp/controller-20260911-jog-fault.log and tmp/commander-20260911-jog-fault.log. HOME completes15:02:30, Ready completes15:02:44; firmware INVALID_PAYLOAD/detail0 at15:03:11 cancels JogJ. Owner reports fault upon pressing jog. New JogJ previously reused shared active Ruckig state left by cancelled jogs, so sync_position ignored current feedback after Home/Ready. Now new command resets generator once; same-command streaming setup refreshes retain initialization and continuity. Separately reproduced delayed-limit braking overshoot (J2 commanded42611 vs42555 max); bounded joint jog plans a zero-velocity endpoint at configured joint limit, with released axes in velocity-stop mode. Firmware/reference checks untouched. Offline tests cover stale start, refresh, all12 limits with12-tick delayed feedback, reversal/release, sampled speed/acceleration. Physical recurrence not tested automatically.
2026-09-14 owner update: J6 is fine now (owner-reported heating resolved). Owner attributes shoulder stalling to excessive move acceleration under high torque load; this is load-dependent and not a blanket higher-acceleration qualification. Requested current-versus-stock limits comparison; no limits changed.

2026-09-14 owner selected the last-discussed45deg/s120deg/s2 limits, implemented for all6 joints in host and RC17 firmware. Jog80percent speed ceiling remains~36deg/s. Corrected provenance:45/120 is a custom software reference, not manufacturer or physically validated maximum. Profile SHA6ad5b9741264758bfcf9ed849a8d12ab8f0461631a94343098c5138930df95c6 CRC9B106D49; both profile copies match. Position limits/homing/current unchanged. Requires RC17 flash; old firmware handshake must remain blocked.
2026-09-14 RC17 build/source/flash-boundary verification passed;44 offline profile/jog/pipeline tests passed. Packaged63656-byte image SHA4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8 copied to D:/firmware.bin and hash verified. Card preparation only; installation and physical motion remain unverified.
2026-09-14 first Home silently discarded: startup next_command_index=0 but SegmentPlayer cancelled-through marker initialized0, so first planner output index0 was dropped even without cancellation. First Reset15:58:20 had no homing initiation; second15:58:30 executed, both UI waiters completed15:58:46. Fixed marker initialization to-1; genuine cancellation still records next_command_index-1. Host-only change; RC17 unchanged. Regression tests cover startup Home0, Reset-before-Home0, and stale cancelled0 followed by valid1.
2026-09-14 owner requests project finalization beginning collision validation. Acceptance record SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md: collision NOT ACCEPTED. Normal launch disables checking; installed Pinokin CollisionChecker unsupported stub. Real integration suite with collision enabled/bypass unset/mock transport fails at import (tmp/collision-acceptance-20260914.txt).13 fake-checker decision-logic tests pass, not geometric validation. Model physical pose mapping and seven SRDF excluded pairs remain unvalidated. No hardware motion or launch configuration changed. First Home fix has log evidence of single start16:01:11/completion16:01:56.
2026-09-14 owner narrowed finalization scope: collision checking is intentionally out of scope; owner will hand-create and visually clear programs. Replaced the broad acceptance sequence with a four-part, roughly75-minute plan covering basic operation, programming workflow, essential recovery, and release freeze. Project completion must explicitly state collision checking remains unimplemented and is not certification. High-load shoulder moves retain lower per-move acceleration.
2026-09-14 acceptance session started. Commander/controller host processes running in hardware mode but Windows currently lists no COM devices; controller logs COM4 not found. Live hardware checks paused until controller reconnects. First Home/jog/pipeline offline regression set passed38 tests. See live-session status in SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md.

2026-09-14 live acceptance continuation: COM4 reappeared and the live handshake
verified RC17/P6B1 with profile CRC `9B106D49`. One Commander Home click
completed; one Reset-to-default click reached `[0, 30, 30, 53, -170, 30]`.
Short low-rate pulses verified both directions and clean stops on J1-J6. Step
mode moved J1 exactly 1 degree per press, and a brief Hold-to-jog release
remained stationary for 2 seconds. Final status was homed, at Ready, zero speed,
empty queue, no error. No limit sweep, program execution, E-stop, or USB loss
test was performed.

Acceptance review found three stale UI details: the Ready tooltip hard-coded J4
at 20 degrees, the hardware banner claimed special 80-percent J1/J2 protection,
and Home failures used an indefinite notification with no close control. Source
now formats the tooltip from `PROFILE.default_work_pose_deg`, describes the
owner profile and disabled collision check accurately, and uses a dismissible
10-second Home error notification. Python syntax and diff whitespace checks
passed. After the owner confirmed the arm was supported and motor power removed,
the Commander/controller services were restarted in Hardware mode on COM4 with
attach-only startup. The controller re-verified RC17/P6B1, queue 512, watchdog
250 ms, and profile CRC `9B106D49`; Commander logged that it attached without a
startup Reset. The updated owner-profile banner appeared in Chrome, and the
saved `.runtime/untitled.py` remained present. No Home or motion command was
issued during this restart. Focused Commander pytest fixtures still failed
before assertions because their simulator controller did not become ready; the
earlier 38 offline API regression tests passed. The owner subsequently reported
that all configured joint limits were tested and valid, the programming
workflow works perfectly, and all stop checks work. The acceptance tracker
records these as owner-confirmed. The owner has since confirmed USB loss makes
position unknown; reconnect and one-press Home recovery and release-package
checks remain in `SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md`.

2026-09-14 Commander UI lag and motion indicator: the controller publishes
status at 50 Hz while NiceGUI's scene rendered at 20 Hz, and the status loop
sent the six joint transforms on every tick, including unchanged stationary
poses. This could queue browser scene work faster than it rendered and compete
with jog interaction. Commander now coalesces scene updates at 25 Hz while
retaining 50 Hz status/control updates, renders at 30 FPS, batches joint/TCP/
tool/highlight transforms into one browser call per scene tick, and skips
unchanged joint transforms per scene instance. Added a readout badge for
Position Unknown, Homed, Ready at the configured stopped work pose, and
Executing program; stale/disconnected/unhomed status takes precedence. No
motion or firmware behavior changed. Python compilation and 17 isolated unit
checks passed. The normal pytest fixture still fails before assertions because
its simulator controller does not become ready. Changes need a safe
attach-only Commander restart before they can be observed in the UI; no
restart or motion command was issued during implementation.

2026-09-14 I/O panel sizing follow-up: the prior fixed 520×470 default and
420-pixel minimum height made the six-switch panel unnecessarily large. It now
opens at 380 pixels wide with a compact initial height, measures rendered
content width/height, ignores stale saved I/O dimensions, and clamps to the
available viewport while retaining manual resize handles. Python and JavaScript
syntax checks pass. The browser regression could not reach assertions because
the test simulator controller failed to become ready during fixture setup.

2026-09-14 COM4 follow-up: the earlier no-device result was caused by the
controller USB cable being unplugged. After the owner connected USB, Windows
enumerated COM4 (VID 0483, PID 5740). The existing controller process then
rejected the P6B1 HELLO with `CAPABILITY_MISMATCH (2048)`: firmware required
`home_failure_diagnostics` while the stale backend's capability request lacked
that bit. Restarted Commander and controller together with
`WALDO_EXCLUSIVE_START=1`, `PAROL6_NOAUTOHOME=1`, and
`PAROL6_UI_ATTACH_ONLY=1`; the current backend completed the firmware handshake
and verified queue 512, watchdog 250 ms, and owner-profile CRC `9b106d49`. The
controller reported position unknown; no Reset, Home, motion, or firmware flash
was issued. This verifies a matching P6B1 capability/profile contract but does
not identify the installed firmware binary. The UI returns HTTP 200 and serves
the content-fit panel code.

2026-09-18 J2 homing rollback: the owner confirmed the fault was a physical J2
switch issue and asked to restore the pre-RC18 homing behavior. The new RC19
candidate removes only RC18's J2-specific persisted direction/polarity preflight
and 350 pulse/s, 900 pulse/s² homing override. It restores use of the calibrated
home direction/input level and normal owner motion profile while retaining the
earlier active raw/debounced direction guard, bounded 270-degree seek, grouped
home stages, J6 sensor-home disable, J5 standby and P6B1 fault/sensor telemetry.
Host capability requirements and profile CRC `9B106D49` remain unchanged.
Python/static checks pass. PlatformIO compiled `main.cpp`, but the final
link/archive step was blocked by Windows Device Guard when it launched
`arm-none-eabi-gcc-ar.exe` (Error 4551), so no complete RC19 binary was
produced, copied to SD, flashed or physically validated. No Reset, Home or
motion was issued.

2026-09-18 RC17 rollback requested with the I/O panel retained: the host P6B1
required-capability mask no longer requires the RC18-only
`home_failure_diagnostics` bit, while the optional enum and read-only sensor
snapshot remain so the I/O panel works with both RC17 stable telemetry and
newer raw-telemetry firmware. Firmware source release metadata and the image
manifest are pinned to `1.0.0-commander-rc17`. The already verified 63,656-byte
RC17 artifact was copied to the mounted removable FIRMWARE volume as
`D:\firmware.bin`; read-back SHA256 is
`4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`. Existing
`D:\FIRMWARE.CUR` (64,268 bytes, SHA256
`3f51bb3e74f49753d0cfa37426ac9d694dde81fe9809d0f830ae9723ffef0547`) was
preserved. This is card staging only: no MCU flash, Reset, Home, or robot motion
was issued.

The host was restarted afterward in Hardware mode on COM4 with attach-only and
automatic homing disabled. Commander served HTTP 200 and did not issue a
startup Reset. Windows did not enumerate COM4 at that moment, so the
controller is retrying the serial connection; no live handshake, Home, Reset,
or motion was performed.

2026-09-20 homing-speed request: source now uses `kHomeSpeedScale = 1.20F`
for every homing phase, with phase acceleration explicitly held at 100%. This
changes homing approach speed only; normal moves, calibrated search bounds,
active direction guards, grouped stages and J6 sensor-home disable are
unchanged. The source is versioned RC20. PlatformIO and the ELF verifier passed;
the 64,140-byte image was copied to `D:\firmware.bin` and read back with SHA256
`0284414485ed923ad3bc7d5ffe4bf3e44a870371c6210aeb84868168cb84d801`. The
existing `D:\FIRMWARE.CUR` was preserved at 63,656 bytes with SHA256
`4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`. This is
card staging only; no MCU flash, Reset, Home, or robot motion was issued.

2026-09-20 showcase full-speed fault: `FAULT_LATCHED (detail=128)` on the
second recorded move was traced to a stale firmware J1/J2 Servo42C pulse ceiling
(36 deg/s) below the owner profile and host planner's selected 45 deg/s
envelope. The second move's offline trajectory peaked near 40.3 deg/s on J1,
so the old firmware rejected a valid-position sample as a limit fault. RC21
raises only the J1/J2 coordinated pulse ceilings to the matching 45 deg/s
values (5,130 and 16,020 pulses/s); position limits, sensor guards, current
settings and the 120 deg/s2 owner envelope remain unchanged. Build/ELF
verification passed, the full four-move showcase replay passed offline, and the
focused firmware tests passed 10 cases with one native-compiler skip. After the
card was inserted, RC21 was copied to `D:\firmware.bin` and read back with
SHA256 `8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f`.
The existing `FIRMWARE.CUR` (64,140 bytes, SHA256
`0284414485ed923ad3bc7d5ffe4bf3e44a870371c6210aeb84868168cb84d801`) was
preserved. No controller flash, Reset, Home or motion was issued.

2026-10-24 RC22 recoverable limit stops: expected switch contact near the
existing calibrated home boundary now stops pulses and discards buffered motion
while preserving counted positions, motor enables and home references. A
`boundary_stopped` state inhibits stale ENQUEUE/START/FINISH packets until the
host cancels planner/executor work and acknowledges with reference-retaining
HOLD_STOP. New retreat commands then use the same reference. Interrupted
programs receive MOTN_LIMIT_REACHED; jogs return to idle. Unexpected contact
outside the boundary window, malformed/out-of-range/rate-invalid samples,
watchdog, E-stop and disconnect keep their existing fault/recovery rules.
This does not provide encoder-based stall/slip detection.

Cartesian jogging now uses a joint position follower with bounded speed,
acceleration and zero-velocity targets; reachability failures decelerate the
joint follower without repeatedly resuming the same blocked jog. New jog
objects reset stale generators, while held-button refreshes retain state.
115 focused offline checks passed, including all-axis both-direction approaches
and retreats, delayed feedback, real IK jogs, packet suppression/acknowledgement,
and native production firmware/AccelStepper harnesses. The native homing harness
was brought up to date with RC20 speed parameters and RC19's saved-direction
rollback; no production homing behavior was altered for this fix.

RC22 requires matching BOUNDARY_STOP_RETENTION capability on host and firmware.
PlatformIO and ELF verification passed; image 64,460 bytes, SHA256
`ed3426854c45d4351ff95d4e8260bfbd99c648acea5f6270a70a290c30aa0fc0` at
SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc22/firmware.bin. SD staging and physical
verification remain pending because the removable card and COM4 are absent.
No controller flash, Reset, Home or robot motion was issued.
The host was restarted afterward with attach-only startup and automatic homing
disabled. Commander returned HTTP 200 and logged attachment without Reset;
COM4 remains absent. The movement-program skill records RC22 boundary-stop
semantics and the requirement to cancel an interrupted program before retreat.

2026-11-04 RC23 requested homing/Ready increase: homing travel commands 12 deg/s
instead of 7.2, using kHomeSpeedScale=2.0 against the gentle 6 deg/s profile.
A separate precision scale retains 3.6 deg/s margin motion and 2.52 deg/s slow
latch/J4 final clear. All phase accelerations remain unchanged. The Ready UI
speed cap increases from 0.25 to 0.50 (up to 22.5 deg/s); its acceleration cap
stays at 0.25 (30 deg/s2), and lower selected UI settings remain respected.
No existing recorded scripts were rewritten. RC22 boundary retention is included.

All 11 native firmware tests pass, including phase-speed/acceleration assertions
using constants extracted from production source. The Ready endpoint/reentry
regression confirms speed=0.5 and accel=0.25. PlatformIO/ELF verification,
Python syntax and targeted whitespace checks passed. RC23 is 64,460 bytes,
SHA256 `70070465764447ffdd93324d7bd4f0c0e6e460be10943ff684e2446cb9928252`.
Copied to the healthy removable FAT32 FIRMWARE card as D:/firmware.bin and
read-back hash verified. Existing FIRMWARE.CUR (64,140 bytes, SHA256
`8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f`) was
preserved. Commander/controller started in Hardware COM4 mode with attach-only
startup/no automatic Home; HTTP 200 and no startup Reset verified. COM4 remains
absent. This records SD staging and host startup, not a controller flash or
physical motion test; no Reset, Home or robot motion was issued.

2026-11-04 GitHub showcase/agent handoff refresh: root README now describes the
current Octopus/Commander work, upstream credit and RC23 evidence boundary.
docs/CURRENT_BUILD.md is the concise current specification and supersedes old
milestone settings; docs/AGENT_HANDOFF.md records continuation rules. Setup,
repository map, cleanup record, package snapshot, repository skill/template and
an unchanged copy of the saved Showcase Final program are included. Old plans
and status snapshots remain under SOFTWARE-FIRMWARE/docs/history. Current source
fixes/tests through RC23, previously uncommitted, are part of this publication.

Removed 7,457 generated/stale files, primarily duplicate generated Doxygen
output, unused installer/editor/build material, three orphaned demo tests and
the superseded endpoint harness. Old tracked distribution binaries were removed
from Git while local recovery copies, source, licenses, mechanics and active
runtime dependencies remain. A local unreviewed slicer project was preserved
outside publication. No history rewrite, runtime-program modification, controller
command or hardware motion was part of cleanup.

Calibration JSON raw bytes are pinned via .gitattributes: a Git-index export
exposed that newline normalization would otherwise invalidate the exact profile
hash/CRC. Both copies retain SHA256 6ad5b9741264758bfcf9ed849a8d12ab8f0461631a94343098c5138930df95c6.
Explicit-interpreter firmware build reproduced RC23 SHA256
70070465764447ffdd93324d7bd4f0c0e6e460be10943ff684e2446cb9928252.
148 focused checks plus Ready callback regression passed in both working and
exported source trees; all 83 legacy tests and wiring lint/build/render test
passed. Entry-document links, profile copies/hashes, version pins and tracked
artifact hygiene pass the repository consistency check. Credential-pattern scan
found no candidates. Clean-VM installation and physical RC23 acceptance remain
unqualified, as documented in the current build and setup guide.


## 2026-11-06 approved audit implementation (RC24)

Owner approved all 20 audit findings. Work is isolated on `codex/approved-audit-fixes`;
source baseline tag `pre-audit-20261106` and external recovery backup preserve
RC23, saved/runtime programs, settings and pre-existing mechanical edits. See
`docs/AUDIT_IMPLEMENTATION.md` (repository root) for details and rollback.
RC24 adds effective calibration identity 35C6EEA7 while retaining profile CRC
9B106D49, all selected hardware settings, limits, homing groups/rates and Ready caps.
The new host requires matching RC24 firmware. Image built/verified offline:
64,588 bytes, SHA256 9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023.
No new SD staging or physical installation is claimed. The existing hardware
host session was left running; only separate fake-controller/UI instances were
started for HTTP smoke checks. Deployment and physical acceptance remain pending.


2026-11-29: Started the current host in Hardware COM4 mode with attach-only/no automatic Home; HTTP 200 verified, COM4 absent. Staged RC24 to removable FAT32 FIRMWARE card D:/firmware.bin (64,588 bytes), flushed and verified SHA256 9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023. Existing FIRMWARE.CUR preserved on card and backed up to C:/Users/mattj/.cache/parol6-recovery/sd-before-rc24-20261129-195421. This is SD staging only; physical installation remains unverified. No Reset, Home or motion issued.


2026-11-29 RC25 upstream80: owner reports all previous tests verified and requested 80% upstream speed/acceleration. Implemented matching angular/pulse envelopes and Cartesian limits; see docs/SPEED_ENVELOPE_RC25.md (repository root). Profile CRC 715F0746, geometric calibration 35C6EEA7. Preserves current J6 freewheel and homing. Built offline, not flashed, no motion or host restart. New-envelope physical tests remain pending.


2026-11-29 RC25 SD staging: copied 64,620-byte firmware.bin to removable FAT32 FIRMWARE card D:/, flushed and read-back verified SHA256 d3ca2a234f2f9e9719c9f8a11f2c87d07ba16c4696f63a743a3013c602c0d36c. Prior card firmware backed up at C:/Users/mattj/.cache/parol6-recovery/sd-before-rc25-20261129-211300; FIRMWARE.CUR preserved. Physical installation remains unverified; no host restart or motion issued.


2026-11-29 RC25 connection recovery: old host processes started before the speed update sent no UPSTREAM_80_ENVELOPE capability; firmware rejected HELLO with CAPABILITY_MISMATCH (16384). Restarted the disconnected services with attach-only/no-auto-home. COM4 now passes the P6B1 capability/profile handshake (715F0746); UI HTTP 200. Controller reports a retained firmware fault/position unknown; no Reset, Home or motion was issued. This verifies protocol compatibility, not binary readback or new-envelope physical performance.


2026-11-29 interview.py INVALID_PAYLOAD reproduced offline at move 3: skipped final TOPPRA regular sample yielded J3 second difference 6 steps against limit 5.843663 steps. Replaced floor(duration/dt)+1 with ceil(duration/dt)+1, retaining every full tick before exact endpoint. Firmware limits and taught program unchanged. 215 offline regressions pass including all five moves at .5/.8/1 with production C++ stream validation. Portable and installed movement skills updated. Pre-restart read-only status twice showed homed, zero speeds, Ready angles and empty queue.


2026-11-29 Commander performance: shared accelerated portable FK/Jacobian and analytic IK residual derivative; warm Cartesian planner at startup; held-jog previews cancelled/suppressed; disabled envelope regeneration skipped. Warm Cartesian planning measured 3.434–4.054 s before versus 0.575–0.771 s after offline. 224 regressions passed. Jog deadman and motion limits unchanged; no firmware changes. Physical stutter retest pending. See docs/PERFORMANCE_FIX_20261129.md.


Host deployment: owner confirmed arm supported/motor power off. Read-only status showed zero speeds and empty queue. Restarted current controller and UI; HTTP 200. COM4 absent, so connection/physical retest pending. Initial UI startup attempted Reset (failed because COM4 absent); relaunched UI with the correct PAROL6_UI_ATTACH_ONLY=1. No Home or motion commands issued.


2026-11-29 UI device-discovery fix (owner approved): Settings previously probed ten camera slots synchronously every ten seconds, including while hidden. Isolated measurement on this PC: 1447–1626 ms UI heartbeat gaps; background scan 23–24 ms. Settings now scans in an asyncio worker only while selected, caches results for ten seconds, shares pending work, discards hidden/closed-panel results, preserves selected serial/custom camera values, and skips unchanged dropdown updates. Initial dropdown construction no longer probes devices. Six new regressions cover responsiveness, overlap, caching, selection, cancellation, hiding, cleanup and discovery failure; total 230 focused checks passed. No firmware or motion changes. Backup: C:/Users/mattj/.cache/parol6-recovery/before-ui-discovery-fix-20261129. Read-only status showed zero speeds and empty queue before restarting only the UI in attach-only mode; controller process untouched. Physical smoothness confirmation remains pending.


2026-11-29 publication handoff: RC25 protocol/profile handshake succeeded on COM4 at 22:40. Home failed at 22:41 on J6 preflight stage 2/2 twice; sensor homing remains disabled, driver checks remain required, detailed cause/motor power state unconfirmed. Recorded for laptop handoff; do not confuse this with a proven switch collision. No motion issued during publication.


2026-12-04: Owner reports the J6 issue was theirs and requested reverting RC26 diagnostics. RC25 source restored; J6 sensor homing remains disabled. RC26 was never installed or host-deployed. Diagnostic source/artifact archived outside the repository; no root-cause detail supplied by owner.


## 2026-12-09 owner acceptance and portfolio publication

Owner reports all tests of the latest software and firmware completely successful.
RC25 upstream80 remains the current source; RC26 diagnostics remain reverted.
This is owner acceptance, without a new per-test log or on-device binary readback.
The README now prioritizes the physical build, demo, engineering contributions
and measured results. Owner-supplied photos/video are in docs/media. Current build
and handoff replace stale RC23/RC24 deployment instructions with this baseline.
