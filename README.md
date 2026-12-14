# NAFSAN ROBOTICS R1 – 3D-printed Bluetooth 4WD robot (micro:bit edition)

![NAFSAN ROBOTICS R1](STL/preview_1_finished_robot.png)

A compact 4-wheel-drive robot with a friendly "face": the HC-SR04P ultrasonic sensor is its eyes and it has a grille mouth. It runs on a **BBC micro:bit V2** in a **micro:bit breakout board**; a **PCA9685** board and 2 small **DRV8833** motor drivers drive the 4 TT gear motors. You drive it from a **phone over Bluetooth**, which is built into the micro:bit, so there is no Bluetooth module to wire. The micro:bit stands up through a slot in the roof: its LED display (the face and the "tail lights"), its buttons A / B and its USB socket are all outside, so you can reprogram it without opening the robot. It has 3 modes: manual, auto obstacle avoid and line follow.

What changed from the Arduino version:

- The Uno, the L298N and the HC-05 (with its resistor divider) are replaced by **a micro:bit breakout board** (on a printed carrier on 4 pillars), a **PCA9685** board and **2 DRV8833** motor drivers. Everything plugs together with jumper wires.
- A **5 V buck converter** and an **AMS1117-3.3** feed the micro:bit from the 7.4 V battery. The DRV8833s run the motors straight from the battery.
- The head and tail LEDs, the buzzer and the IR remote are gone: the micro:bit's **LED display** is the face and tail light, its **speaker** is the horn, and its **buttons A / B** start the auto modes without a phone.
- The shell's rear USB notches became a **slot in the roof** for the micro:bit. The plate lost the HC-05 pocket.
- The phone app is a **web page** (Android and iPhone) instead of an App Inventor app.

![Robot 1 in auto-avoid mode (from the animation)](Images/robot1_animation_preview.gif)

**▶ Watch the 3D animation:** [Images/robot1_animation.mp4](Images/robot1_animation.mp4) (48 s). It shows the assembly, driving with the phone app, the wall stop, auto obstacle avoid in a pen and line follow on an oval of tape. The motion comes from a copy of the micro:bit program, so the real robot behaves the same way.

| Folder | What's inside |
|---|---|
| `STL/` | **The final print files: 2 print beds (200 × 200 mm)**, already laid out and in print orientation, plus 3 preview pictures. Load and slice. |
| `CAD/robot1_generator.py` | The parametric source. Edit numbers and run it (then `bed_layouts.py`, `shell_v2.py` and `release.py`) to rebuild the print files. Working files go to `CAD/build/`. `check_fit.py` tests that everything fits. |
| `MakeCode/` | The micro:bit program: **`NafsanRobot1_microbit.hex`** (ready to flash) and its source `robot.ts`. |
| `PhoneApp/Robot1_Controller.html` | The phone app: one web page that talks to the micro:bit over Web Bluetooth. `build_app.py` regenerates it. |
| `Images/` | Rendered previews, the assembly pictures (`guide/`), the 2D design sheet, the wiring diagram and the animation. |
| `Robot 1 (microbit) - Build Guide.pdf` | This guide as a printable PDF. |

**2D design sheet:** top, side, front and rear views drawn to scale with the main dimensions, plus an inside view (shell removed) and the underside. Every part is numbered and listed (`CAD/design_sheet.py` regenerates it).

![2D design sheet](Images/robot1_2D_design_sheet.png)

---

## 1. Parts list

| Qty | Part | Notes |
|---|---|---|
| 1 | BBC micro:bit **V2** | V2 has the speaker (horn and beeps) and Bluetooth with enough memory. V1 is not supported. |
| 1 | **PCA9685 16-channel servo board** (the common blue "16-channel 12-bit PWM / servo driver", I2C address 0x40) | Makes the servo pulses (and the motor PWM). Servo **S1 plugs onto channel 0**, S2 onto channel 1 and so on. 62.5 × 25.4 mm. Its two 6-pin end headers get **bent straight up with pliers** (no soldering). |
| 1 | **micro:bit breakout board with an upright edge socket** (search "micro:bit breakout board"; the micro:bit stands up in it and every pin comes out on a 2.54 mm header) | Brings P1, P2, P19 (SCL), P20 (SDA), 3V and GND out to header pins. The pin order differs between makers: follow the labels printed on yours. |
| 1 | **AMS1117-3.3** regulator module (3 pins: IN, GND, OUT) | Makes 3.3 V for the micro:bit and the PCA9685 chip from the buck's 5 V. |
| 2 | **DRV8833 dual motor driver module** (the small 2-motor board, about 18 × 16 mm) | Drives 2 TT motors each (M1 / M2 on #1, M3 / M4 on #2). Its 4 inputs take jumper wires from the PCA9685's PWM pins; its VCC comes from the switched 7.4 V battery. |
| 4 | TT gear motors (yellow, 3–6 V, double shaft) | |
| 4 | Wheels that came with the TT motors (65 mm, rubber tyres) | Nothing to print for the wheels |
| 1 | **HC-SR04P** ultrasonic sensor (the 3.3 V version, or RCWL-1601) | The eyes. The micro:bit pins are 3.3 V: the old 5 V-only HC-SR04 does not work reliably. |
| 1 | 2 × 18650 battery holder + 2 × 18650 cells | 7.4 V |
| 1 | **5 V buck converter, 3 A or more** (for example an LM2596 module, or a 5 V fixed "mini 360" 3 A) | Turns 7.4 V into 5 V for the AMS1117 (micro:bit). Set to 5.0 V before connecting. |
| 1 | Mini rocker switch KCD1 (cut-out 19 × 13 mm) | Fits in the roof |
| 3 | TCRT5000 IR line-sensor modules | Optional (line-follow mode) |
| 8 | M3 × 25 **pan-head** screws + M3 nuts | Motors: 2 per motor, nuts go in the bracket nut traps. Low heads so the wheels don't rub. |
| 8 | M3 × 10 screws | 4 for the shell (from under the plate into the shell posts), 4 for the pillars (from under the plate into each pillar) |
| 4 | M3 × 6 countersunk screws | Electronics carrier onto its 4 pillars |
| 2 + 3 | M3 × 10 + nuts, M3 × 12 + nuts | Bumper (2 × M3 × 10) and line-sensor bracket (3 × M3 × 12) |
| 2 | 16 mm velcro straps, about 20 cm each | Hold the battery holder under the plate |
| — | Double-sided foam tape | Holds the buck converter |
| — | Dupont jumper wires (F-F), 2-core wire for the motors and power | |

**No soldering on the boards:** everything plugs onto header pins with jumper wires (the PCA9685's end pins are only bent up with pliers). You only solder the wires onto the motors (if they don't have them) and the switch.

## 2. Printing

Print everything in **2 jobs**, plus the small electronics carrier. The files are in `STL/`, already laid out for a 200 × 200 mm bed, with every part in its print orientation:

| File | What's on the bed | Layout size | Settings | Supports |
|---|---|---|---|---|
| `NAFSAN_R1_BED_1_plate_pillars_bracket.stl` | Chassis plate + 4 board pillars + line-sensor bracket | 175 × 136 × 40 mm | PLA, 0.2 mm, 3 walls, 25 % infill | none |
| `NAFSAN_R1_BED_2_shell_v2_bumper.stl` | Honeycomb body shell (roof-down) + front bumper | 177 × 127 × 52 mm | PLA, 0.2 mm, 3 walls, 15 % infill | none (all overhangs ≤ 45°, every bridge under 5 mm) |
| `NAFSAN_electronics_carrier.stl` | Electronics carrier (flat side down) | 58 × 63 × 6 mm | PLA, 0.2 mm, 3 walls, 25 % infill | none |

| Finished robot | Bed 1 | Bed 2 |
|---|---|---|
| ![finished robot](STL/preview_1_finished_robot.png) | ![bed 1](STL/preview_2_BED_1_plate_pillars_bracket.png) | ![bed 2](STL/preview_3_BED_2_shell_v2_bumper.png) |

- **The electronics carrier** (`STL/NAFSAN_electronics_carrier.stl`, about 14 g) holds the micro:bit breakout and the AMS1117 (on this robot the PCA9685 and the 2 DRV8833s go on the chassis plate). Print it flat side down, rails and fence up. It is small, so it can go on the same bed as another job if there is room.
- Orange looks great for the shell, dark grey for the plate and bumper.
- Not using line-follow mode? In the slicer, split BED 1 into parts ("Split to objects" in Orca or Creality Print) and delete the bracket.
- The 4 pillars stand upright on the bed. They are 8 mm thick and 35.5 mm tall, which prints fine; 4 walls make them stronger.
- The robot uses the **wheels that came with your TT motors**, so there are no wheels to print.

### Studs that fit LEGO® bricks: 2 × 4 on top, 2 × 4 underneath

- **On top: 8 studs** (2 × 4), standard 4.8 mm studs on the standard 8 mm brick grid, in the roof, at the back. The body shell prints roof-down, so the studs stand in a pocket 1.8 mm deep with their tops level with the roof: the roof still prints flat, without supports. Push a 2 × 4 LEGO® brick or plate into the pocket, then build as big as you like on top of it.
- **Underneath: 8 sockets** (2 × 4), under the chassis plate, behind the battery (the NAFSAN ROBOTICS R1 badge is now in front of the battery). They take the studs of a 2 × 4 brick or plate from below. (Studs pointing down can't print, because the floor lies on the print bed.)
- Eight points hold far better than two, so the mount carries bigger builds: a rider, a sensor holder, a flag, a cargo box, a trailer hitch or your own add-on.
- Too tight or too loose with your bricks? Change `STUD_D` (studs) or `SOCKET_D` (sockets) in `CAD/lego.py` and re-run the generator; the notes at the top of that file say which way to go. `check_fit.py` checks that both spots are flat and solid and that a 2 × 4 brick on them stays clear of everything that moves.

### Branding

The printed parts carry engraved **NAFSAN ROBOTICS R1** lettering. Nothing extra to do, it's in the STLs:

| Part | Text | Depth |
|---|---|---|
| Body shell, roof | NAFSAN / ROBOTICS / — R1 — (reads from behind the robot) | 0.8 mm |
| Front bumper, curved face | NAFSAN ROBOTICS | 0.6 mm |
| Chassis plate, underside behind the battery | NAFSAN / ROBOTICS R1 | 0.6 mm |
| Line-sensor bracket, back face | NAFSAN R1 | 0.6 mm |
| Board pillars (all 4), around the side | NAFSAN | 0.4 mm |

- The shell prints roof-down, so the roof lettering is on the first layer. Level the bed well and don't over-squish the first layer, or the thin gaps close up.
- To make the letters stand out, rub white acrylic paint or a paint marker into them and wipe the surface clean straight away (the pictures show them painted).
- The text comes from `BRAND_TOP`, `BRAND_SUB` and `MODEL` at the top of `CAD/robot1_generator.py`.

## 3. Before printing: check your measurements

The design uses typical TT-motor dimensions, the common PCA9685 board size (62.5 × 25.4 mm) and DRV8833 module size (18.5 × 16 mm). Measure your parts with calipers and, if needed, change the numbers at the top of `CAD/robot1_generator.py` (or `CAD/mb_hw.py` for the electronics), then run it again.

| Parameter | Default | What it is |
|---|---|---|
| `MOTOR_THICK` | 18.8 | Motor body thickness, measured along the shaft |
| `MOTOR_HEIGHT` | 22.5 | Motor body height |
| `MOTOR_HOLE_DX` | 20.0 | Shaft centre to the two through-holes. The bracket slots allow ±3 mm. |
| `MOTOR_HOLE_DZ` | 8.75 | Half the spacing of the two holes (17.5 / 2) |
| `SHAFT_D`, `SHAFT_FLAT` | 5.45 / 3.75 | D-shaft fit in the wheel. Make them 0.1 smaller for a tighter press-fit. |
| `PILLAR_H` | 35.5 | Pillar height: puts the micro:bit display just above the roof |
| `EYE_DY` | 13.0 | Half the spacing of the HC-SR04P transducers |

To regenerate: `pip install manifold3d numpy` and then `python robot1_generator.py`. `python check_fit.py` then checks that every part fits: the screw holes line up, the HC-SR04P clicks in, the micro:bit passes through the roof slot when you lower the shell on, the display and buttons stand clear above the roof, and nothing collides.

## 4. Assembly

### The electronics carrier (build it first)

The micro:bit electronics are spread over a small printed plate, **`STL/NAFSAN_electronics_carrier.stl`**
(58 × 63 × 3 mm, prints flat with no supports in about 25 minutes, 4 countersunk corner holes), and the chassis plate.

1. Stick the **micro:bit breakout** on the carrier with foam tape, its edge against the low fence, the socket
   upright. Stick the **AMS1117-3.3** module in the corner at the end of the fence. (The 2 low rails stay empty
   on this robot.)
2. **Bend the PCA9685's two 6-pin end headers straight up** with flat-nose pliers (no soldering). The PCA9685
   lies flat on the plate between the pillars, on **2 layers of foam tape** (it sits over the battery strap).
3. Stick the 2 **DRV8833** modules on the plate with foam tape, one on each side of the PCA9685, outputs facing
   the motors.
4. Jumper wires (female-female): breakout **P19 → SCL**, **P20 → SDA**, **3V → VCC** and **GND → GND** of the
   PCA9685. AMS1117 **OUT → 3V** of the breakout, AMS1117 **GND → GND**. The 8 DRV8833 inputs as in section 5.
5. Push the micro:bit into the socket, display facing away from the board.

### Which part goes where

| Part | Where it goes | Fixed with |
|---|---|---|
| Chassis plate (printed) | The base. The 4 motor brackets hang underneath. | — |
| 4 × TT motor | Under the plate, one in each bracket. Shaft outward, gearbox end at the front or back, motor can towards the middle. | 2 × M3 × 25 pan-head + 2 nuts each |
| 2 × 18650 holder | Under the middle of the plate, between the motors, cells facing down | 2 velcro straps through the 4 slots |
| 4 pillars (printed) | On top of the plate, at the rear, under the carrier's 4 holes | 1 × M3 × 10 from under the plate into each |
| Electronics carrier + breakout + micro:bit | On the 4 pillars. The micro:bit sits at the **rear** edge, display facing **backwards**. | 4 × M3 × 6 countersunk from the top into the pillars |
| PCA9685 + 2 × DRV8833 | On the plate under the carrier, between the pillars | Foam tape (2 layers under the PCA9685) |
| 5 V buck converter | Top of the plate, at the front, long side across the robot | Foam tape |
| Front bumper (printed) | Under the front edge of the plate | 2 × M3 × 10 + nuts, outer front holes |
| Line-sensor bracket (printed, optional) | Under the front of the plate, behind the bumper | 3 × M3 × 12 + nuts, middle front holes |
| 3 × TCRT5000 (optional) | Face-down under the bracket's shelf | 1 small screw each in the slots |
| Body shell (printed) | Over everything, same outline as the plate. The micro:bit comes up through the roof slot. | 4 × M3 × 10 from under the plate into its 4 posts |
| HC-SR04P | Just behind the shell's front wall. The transducers are the eyes. | Pushed in from inside; 4 stop pads and 2 snap hooks hold it |
| Rocker switch | Roof hole, in front of the micro:bit | Snap-in |
| 4 × stock wheel | On the motor shafts | The small screw that came with each wheel |

**Tools:** small Phillips and Allen (2.5 mm) screwdrivers, pliers or a 5.5 mm nut driver, side cutters, a multimeter (to set the buck converter), a soldering iron only for the motor wires and the switch.

**Before you start:** solder 2 wires (red and black, about 15 cm) to each motor's terminals if they have none. Set the buck converter's output to **5.0 V** with the multimeter (turn its little screw) while powered from the battery. Check your measurements first (section 3).

![Which part goes where](Images/guide/guide_00_parts_map.png)

### Step 1: Motors

![Step 1: motors](Images/guide/guide_01_motors.png)

1. Turn the plate upside down, so the 4 brackets point up.
2. Push an M3 nut into each of the 8 hex nut traps, on the inside face of the brackets (the side facing the middle of the robot). A tight nut can be pressed in with the flat of a screwdriver.
3. Lay each motor between the plate and its bracket: the **shaft points outward**, the **gearbox end towards the front or back** of the robot, and the **motor can towards the middle**. The top face of the motor rests on the plate.
4. Push 2 × M3 × 25 pan-head screws from the outside through the motor's holes and the bracket slot into the nuts. The slots let you slide the motor 3 mm forward or back so all 4 wheels line up. Tighten until the motor can't move.
5. Push the motor wires up through the oval hole on that side.

### Step 2: Battery holder

![Step 2: battery](Images/guide/guide_02_battery.png)

1. With the plate still upside down, put the 2 × 18650 holder in the middle, between the motors, with the open side (cells) facing **down** so you can change the cells later.
2. Thread one velcro strap through each pair of slots (front pair and rear pair) and close it around the holder. Pull it tight.
3. Route the battery leads up through an oval hole too.

### Step 3: Pillars, buck converter and electronics

![Step 3: pillars, buck and electronics](Images/guide/guide_03_boards.png)

1. Turn the plate right way up.
2. Stand a printed pillar on each of the 4 holes at the rear of the plate and screw it down with an M3 × 10 **from under the plate**. The screw cuts its own thread in the pillar; stop when it's snug.
3. Stick the **buck converter** to the front of the plate with foam tape, long side across the robot.
4. Stick the **PCA9685** and the 2 **DRV8833** modules on the plate between the pillars (see "The electronics carrier" above) and plug in their jumper wires.
5. Put the carrier on the 4 pillars with the **micro:bit at the rear edge** and its display facing **backwards**, and screw it down with 4 × M3 × 6 countersunk screws from the top.

### Step 4: Motor wires and power

![Step 4: motor wires](Images/guide/guide_04_hc05_wires.png)

1. Connect the motor wires to the DRV8833 outputs: **M1 = left front** (#1 OUT1 / OUT2), **M2 = right front** (#1 OUT3 / OUT4), **M3 = left rear** (#2 OUT1 / OUT2), **M4 = right rear** (#2 OUT3 / OUT4), left and right as seen from behind the robot. Red wires on OUT1 / OUT3.
2. Connect the power as in the wiring diagram (section 5): battery + → roof switch → buck IN+, battery − → buck IN−, buck OUT+ / OUT− → the AMS1117 IN / GND (and the PCA9685's V+ terminal), switched battery + → both DRV8833 VCC. Use leads about 20 cm long to the switch, so the shell can sit beside the chassis while you work.
3. The roof switch turns the robot on and off. **Switch it OFF before you plug in the USB cable.**

### Step 5: Bumper and line sensors

![Step 5: bumper and line sensors](Images/guide/guide_05_bumper_line_sensors.png)

1. Turn the plate upside down again (rest it on its sides so the micro:bit doesn't take the weight).
2. **Bumper:** put it under the front edge, with its two tabs on the two **outer** front holes. Push 2 × M3 × 10 up through the tabs (the heads sit in the round recesses) and put a nut on each on top of the plate.
3. **Line-sensor bracket (optional):** put its top flange on the 3 **middle** front holes, with the shelf pointing forward. Fix it with 3 × M3 × 12 from below and nuts on top.
4. Screw the 3 TCRT5000 modules face-down under the shelf, one in each slot, with the sensor at the front end. Slide them so the sensors are about 3 mm above the floor. Their wires go up through the window in the bracket's wall to P13 (left), P14 (centre) and P15 (right).

### Step 6: Prepare the shell

![Step 6: shell](Images/guide/guide_06_shell_prep.png)

1. Turn the shell upside down.
2. Fit the HC-SR04P **from inside**, transducers facing the front and the pins at the bottom edge (towards the open bottom):
   - Lower it in behind the 2 short front screw posts, until its top edge is level with the roof.
   - Push it straight forward. The 2 transducers go through the eye holes, and the board's ends slide between the 2 hook fingers.
   - Press until it **clicks** behind both hooks. The board then rests on 4 small pads behind the front wall, with the eyes poking out of the holes.
   - **To take it out:** unplug its 4 wires, then press both eyes from the front of the shell with your thumbs. The board pops out backwards past the hooks.
3. Press the rocker switch into the roof hole from outside until it clicks, and connect its two wires.

### Step 7: Wiring, then fit the shell

![Step 7: fit the shell](Images/guide/guide_07_shell_fix.png)

1. Plug the HC-SR04P onto the breakout with 4 F-F jumper wires: **VCC → 3V**, **TRIG → P1**, **ECHO → P2**, **GND → GND** (see section 5).
2. Check that no wire is pinched, then lower the shell straight down onto the plate. The **micro:bit slides up through the slot at the back of the roof**; go slowly and keep the shell level. The shell has the same outline as the plate and sits flat on top.
3. Inside, the shell has **4 screw posts** (2.9 mm pilot holes). Line them up with the 4 matching holes in the plate.
4. From under the plate, screw an M3 × 10 into each post. The first time, the screws cut their own thread in the PLA. Stop as soon as it's snug. You can take the shell off and refit it many times.

### Step 8: Wheels

![Step 8: wheels](Images/guide/guide_08_wheels.png)

1. Push each stock wheel onto its motor shaft. The flats on the shaft line up with the hole.
2. Leave a 2–3 mm gap between the wheel and the motor, so the wheel doesn't rub the motor screw heads. Spin each wheel by hand to check.
3. Fix each wheel with the small screw that came with it.

![Finished robot](Images/guide/guide_09_finished.png)

## 5. Wiring

![Wiring diagram](Images/robot1_wiring_diagram.png)

For a sharp version that you can zoom or print, open `Images/robot1_wiring_diagram.svg` (it's regenerated by `CAD/wiring_diagram.py`).

```
 BATTERY + ──► roof SWITCH ──┬─► BUCK IN+      BUCK OUT+ (5.0 V) ──┬─► PCA9685 V+ screw terminal (servo power)
                             │                                     └─► AMS1117 IN ─► OUT (3.3 V) ─► breakout 3V (micro:bit)
                             └─► DRV8833 VCC (motor power, 7.4 V)
 BATTERY – ────────────────────► BUCK IN–      BUCK OUT– ──► every GND: PCA9685, breakout, AMS1117, DRV8833
                                               + 470–1000 µF capacitor across OUT+ / OUT–
 breakout 3V ─► PCA9685 VCC      breakout P19 ─► PCA9685 SCL      breakout P20 ─► PCA9685 SDA
```

| From | To | Note |
|---|---|---|
| Motors | DRV8833 outputs | see the motor-driver table below |
| HC-SR04P **VCC / GND** | **3V / GND** of the breakout | 3.3 V only |
| HC-SR04P **TRIG** | **P1** | |
| HC-SR04P **ECHO** | **P2** | |
| Line sensors **OUT** (left / centre / right) | **P13 / P14 / P15** | Optional. VCC to **3V**, GND to **GND** of the breakout. |

**Motor drivers (DRV8833).** Each motor is driven by 2 PCA9685 channels through a DRV8833 module. Use F-F jumpers
from the PCA9685's **PWM pins** (the signal row of the servo headers) to the DRV8833 inputs:

| Motor | PCA9685 channels | DRV8833 | Inputs | Motor wires on |
|---|---|---|---|---|
| **M1** left front | 14, 15 | #1 | IN1, IN2 | OUT1, OUT2 |
| **M2** right front | 12, 13 | #1 | IN3, IN4 | OUT3, OUT4 |
| **M3** left rear | 10, 11 | #2 | IN1, IN2 | OUT1, OUT2 |
| **M4** right rear | 8, 9 | #2 | IN3, IN4 | OUT3, OUT4 |

- DRV8833 **VCC** → switched battery + (7.4 V), **GND** → GND. The program limits the motors to 75 % so they see
  about 5.5 V.
- If your module has an **EEP**, **SLP** or **STBY** pin, wire it to **3V** (the driver sleeps when it is low).
- A motor turns the wrong way? Swap its 2 wires on the DRV8833 outputs.
- **Never connect the 7.4 V battery to the breakout, the AMS1117 or the PCA9685.** Only the DRV8833 VCC takes 7.4 V.
- A wheel turns the wrong way? Swap that motor's two wires, or set `INVERT_LEFT` / `INVERT_RIGHT` to `true` at the top of `MakeCode/robot.ts` if a whole side is backwards.

## 6. The micro:bit program (MakeCode)

**Flash the ready-made file (easiest):**

1. Plug the micro:bit into the computer with a micro-USB **data** cable. The socket is at the top of the micro:bit, above the roof, so the shell can stay on. A drive called **MICROBIT** appears.
2. Drag **`MakeCode/NafsanRobot1_microbit.hex`** onto it. The yellow LED flashes, and the program starts when it stops.

**Open it in the editor to change it:** go to **https://makecode.microbit.org**, choose **Import → Import File** and pick the `.hex`. The Bluetooth extension is included. Edit, then **Download** and drag the new `.hex` onto MICROBIT. The settings are at the top of `robot.ts`.

The project is set to **"No pairing required"**: any phone can connect without a PIN.

**Behaviour**

- **Manual:** hold a direction in the app. The robot drives while you hold and stops when you let go.
- **Wall stop:** in manual mode it refuses to drive forward into anything closer than 15 cm and beeps.
- **Auto Avoid:** it drives on its own. When something is closer than 25 cm it beeps, backs up, turns a random way and carries on.
- **Line Follow:** it follows a black line (15–25 mm wide electrical tape) using the 3 IR sensors, and stops if something is on the track.
- **Failsafe:** the app repeats the held button every 200 ms. If the phone goes silent for 0.7 s or disconnects, the robot stops.
- **Telemetry:** the robot sends the distance its eyes measure to the app, where it shows live.
- **Horn and beeps:** the micro:bit V2's own speaker.
- **micro:bit display** (above the roof, facing the rear): sleeping face = waiting, happy face = connected, target = auto avoid, arrow = line follow. **LIGHTS ON** in the app lights the whole display as a bright tail light.
- **micro:bit buttons:** **A** = auto avoid on / off, **B** = line follow on / off, **A+B** = stop everything. The robot works without a phone too.

**Commands** (text over the Bluetooth UART, ending with a newline). The letters are the same as the common "Bluetooth RC car" apps.

| Key | Action | Key | Action |
|---|---|---|---|
| F B L R S | forward, back, spin left, spin right, stop | G I H J | curves: fwd-left, fwd-right, back-left, back-right |
| 0 – 9, q | speed slow … fast, q = maximum | U / u | lights (the whole LED display) on / off |
| V / v | horn on / off | X / x | auto mode on / off |
| M, A, N | manual, avoid, line-follow mode | D | stop everything |
| # | app hello: turns on the failsafe and the telemetry | | |

## 7. Phone app

![Phone app](Images/phone_app.png)

The app is one web page, `PhoneApp/Robot1_Controller.html`, that talks to the micro:bit over Web Bluetooth.

1. Copy the file to the phone and open it in **Chrome** (Android), or put the `PhoneApp` folder on any https site (for example GitHub Pages). On an iPhone or iPad use the free **Bluefy** browser: Safari has no Web Bluetooth. Chrome or Edge on a laptop work too.
2. Switch the robot on, tap **CONNECT** and pick **"BBC micro:bit [xxxxx]"**. On Android, allow Bluetooth / "Nearby devices" when asked.
3. Chrome menu → **Add to Home screen** makes it open like an app.

The screen has:

- A big D-pad with 8 directions and a red STOP. Holding a button drives; releasing it stops.
- A speed slider (1–10).
- **MANUAL**, **AUTO AVOID** and **LINE FOLLOW** buttons.
- **HORN** (hold), **LIGHTS** toggle and **STOP ALL**.
- Live distance from the robot's ultrasonic eyes.

**Other apps:** any Bluetooth UART app for the micro:bit (for example "Serial Bluetooth Terminal" in BLE mode, or "Bluefruit Connect" → UART) works too: send the letters above, each followed by a newline. With those apps the 0.7 s failsafe stays off.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Nothing happens at power-on | Check the buck converter gives 5.0 V and is wired to the AMS1117 IN with + and − the right way, and that the AMS1117 OUT goes to the breakout's 3V. The micro:bit shows a sleeping face when it's ready. |
| The phone can't find the robot | Use Chrome on Android or Bluefy on iPhone (not Safari). The micro:bit must show the sleeping face (program running). Turn the robot off and on, and make sure no other phone or app is connected to it. |
| CONNECT works but the robot doesn't move | Check the DRV8833 jumper wires (channels 8–15) and that the DRV8833s get the 7.4 V. Raise the speed slider to 5 or more. Charge the 18650s. |
| The robot spins instead of going forward | One side is reversed. Swap that side's motor wires, or set `INVERT_LEFT` / `INVERT_RIGHT` in `robot.ts`. |
| The micro:bit resets when the motors start | The buck converter is too weak or set too low. Use a 3 A (or bigger) converter set to 5.0 V, and charge the cells. |
| The distance always shows "--" | Check TRIG → P1 and ECHO → P2 and VCC on 3V. Use the **HC-SR04P** (3.3 V) version. |
| The robot stops in front of nothing | The ultrasonic sensor is seeing the floor or a tilted wall. Make sure the sensor has clicked in behind both hooks, with both eyes fully in their holes. |
| Line follow drives off the line | Adjust the little screw on each TCRT5000 so its LED turns on over the black tape and off over the floor. Use a matt floor and 15–25 mm black tape. If your modules output 0 on black, set `LINE_ON_BLACK = 0` in `robot.ts`. |
| A wheel is loose on the shaft | Fit the small screw that came with the wheels through the hub into the shaft. |

![underside](Images/robot1_underside.png)

## Licence

© 2026 NAFSAN ROBOTICS.

- **3D designs, pictures and this guide** (`STL/`, `Images/`, the PDF, this README): [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Build it, change it and share it for non-commercial use, with credit to NAFSAN ROBOTICS R1. Selling printed parts or kits needs our permission.
- **Code** (`CAD/`, `MakeCode/`, `PhoneApp/`): MIT.

See [LICENSE](LICENSE) for the full text.

BBC micro:bit is a trademark of the Micro:bit Educational Foundation. NAFSAN ROBOTICS is not connected with or endorsed by the Foundation. LEGO® is a trademark of the LEGO Group, which does not sponsor or endorse this project.
