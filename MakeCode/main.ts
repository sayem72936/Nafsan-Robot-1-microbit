// ============================================================================
//  NAFSAN micro:bit robots - shared core (same in every robot)
//  * Generic PCA9685 16-channel servo board (the common blue "16-channel 12-bit PWM / servo
//    driver"), I2C address 0x40 (no address jumpers bridged), wired to the micro:bit's I2C:
//    SDA -> P20, SCL -> P19, VCC -> 3V3, GND -> G (all on the breakout's I2C header)
//      servo S1..S8  -> PCA9685 channel 0..7       (50 Hz, pulse in microseconds)
//      servo S9      -> channel 8                  (only the Dog uses it: neck)
//      motor M1..M4  -> channel pairs (14,15) (12,13) (10,11) (8,9) -> IN1 / IN2 of the
//                       DRV8833 motor-driver modules (2 motors per module)
//  * Bluetooth LE UART: the phone app sends text commands ending in a newline
//  * HC-SR04P ultrasonic sensor (3.3 V version) on P1 (TRIG) / P2 (ECHO)
//  No extensions needed except "bluetooth" (already in pxt.json).
// ============================================================================

namespace drv {
    const ADDR = 0x40
    // IN1 / IN2 channels of M1..M4
    const M_IN1 = [14, 12, 10, 8]
    const M_IN2 = [15, 13, 11, 9]
    // The DRV8833 gives the motors the full battery voltage (7.4 V); TT motors are 3-6 V motors,
    // so full speed (255) is limited to this share of the time.
    export let MOTOR_MAX_PCT = 75
    let ready = false

    function w8(reg: number, v: number) {
        const b = pins.createBuffer(2)
        b[0] = reg
        b[1] = v
        pins.i2cWriteBuffer(ADDR, b)
    }

    function r8(reg: number): number {
        pins.i2cWriteNumber(ADDR, reg, NumberFormat.UInt8BE, true)
        return pins.i2cReadNumber(ADDR, NumberFormat.UInt8BE)
    }

    /** Wake the PCA9685, 50 Hz, auto-increment on, every output off. */
    export function init() {
        w8(0x00, 0x00)
        const old = r8(0x00)
        w8(0x00, (old & 0x7F) | 0x10)          // sleep
        w8(0xFE, 121)                          // prescale: 25 MHz / 4096 / 50 Hz - 1
        w8(0x00, old)
        control.waitMicros(5000)
        w8(0x00, old | 0xA1)                   // restart + auto-increment + all-call
        w8(0x01, 0x04)                         // outputs push-pull (totem pole)
        ready = true
    }

    /** One PWM channel: on at 0, off at `off` (0..4095; 4095 = fully on). */
    export function pwm(ch: number, off: number) {
        if (!ready) init()
        off = Math.max(0, Math.min(4095, Math.round(off)))
        const b = pins.createBuffer(5)
        b[0] = 0x06 + 4 * ch
        if (off >= 4095) {                     // full on: bit 12 of ON_H
            b[1] = 0
            b[2] = 0x10
            b[3] = 0
            b[4] = 0
        } else {
            b[1] = 0
            b[2] = 0
            b[3] = off & 0xFF
            b[4] = (off >> 8) & 0x0F
        }
        pins.i2cWriteBuffer(ADDR, b)
    }

    /** Servo S1..S9, pulse in microseconds (0 = signal off, the servo goes limp). */
    export function servoUs(s: number, us: number) {
        pwm(s - 1, us <= 0 ? 0 : us * 4096 / 20000)
    }

    /** Servos S1..S8 in one I2C write. us[0] = S1 ... us[7] = S8 (shorter arrays: the rest off). */
    export function servosUs(us: number[]) {
        if (!ready) init()
        const b = pins.createBuffer(33)
        b[0] = 0x06                            // channel 0 = S1 first
        for (let ch = 0; ch < 8; ch++) {
            const v = ch < us.length && us[ch] > 0 ? Math.round(us[ch] * 4096 / 20000) : 0
            const i = 1 + 4 * ch
            b[i] = 0
            b[i + 1] = 0
            b[i + 2] = v & 0xFF
            b[i + 3] = (v >> 8) & 0x0F
        }
        pins.i2cWriteBuffer(ADDR, b)
    }

    /** Servo angle 0..180 deg -> pulse 544..2400 us (the same scale as the Arduino Servo library,
     *  so every angle tested in the CAD fit checks means the same thing here). */
    export function angleUs(deg: number): number {
        deg = Math.max(0, Math.min(180, deg))
        return 544 + deg * 1856 / 180
    }

    /** DC motor M1..M4, speed -255..255 (+ = "forward" as wired: motor red wire on OUT1 / OUT3). */
    export function motor(m: number, speed: number) {
        if (m < 1 || m > 4) return
        speed = Math.max(-255, Math.min(255, speed))
        const v = Math.abs(speed) * 4095 * MOTOR_MAX_PCT / (255 * 100)
        if (speed >= 0) {
            pwm(M_IN2[m - 1], 0)
            pwm(M_IN1[m - 1], v)
        } else {
            pwm(M_IN1[m - 1], 0)
            pwm(M_IN2[m - 1], v)
        }
    }

    export function motorsOff() {
        for (let m = 1; m <= 4; m++) motor(m, 0)
    }
}

namespace sonar {
    let trig = DigitalPin.P1
    let echo = DigitalPin.P2

    export function setPins(t: DigitalPin, e: DigitalPin) {
        trig = t
        echo = e
    }

    /** Distance in cm (400 = nothing in range). */
    export function cm(): number {
        pins.setPull(echo, PinPullMode.PullDown)
        pins.digitalWritePin(trig, 0)
        control.waitMicros(2)
        pins.digitalWritePin(trig, 1)
        control.waitMicros(10)
        pins.digitalWritePin(trig, 0)
        const us = pins.pulseIn(echo, PulseValue.High, 23000)
        if (us <= 0) return 400
        return Math.min(400, Math.idiv(us, 58))
    }
}

namespace link {
    export let connected = false
    export let lastCmd = 0
    let handler: (c: string) => void = null

    /** Start the Bluetooth UART; every character received is passed to `h`. */
    export function start(h: (c: string) => void) {
        handler = h
        bluetooth.startUartService()
        bluetooth.onBluetoothConnected(function () {
            connected = true
            lastCmd = control.millis()
        })
        bluetooth.onBluetoothDisconnected(function () {
            connected = false
            if (handler) handler("D")          // link lost: stop everything
        })
        bluetooth.onUartDataReceived(serial.delimiters(Delimiters.NewLine), function () {
            const s = bluetooth.uartReadUntil(serial.delimiters(Delimiters.NewLine))
            lastCmd = control.millis()
            for (let i = 0; i < s.length; i++) {
                const c = s.charAt(i)
                if (c != "\r" && c != " " && handler) handler(c)
            }
        })
    }

    export function send(s: string) {
        if (connected) bluetooth.uartWriteString(s + "\n")
    }
}

function clamp(v: number, lo: number, hi: number): number {
    return v < lo ? lo : (v > hi ? hi : v)
}

/** 0..1 eased (cosine) */
function smooth(s: number): number {
    return 0.5 - 0.5 * Math.cos(Math.PI * s)
}

/** Short tone on the micro:bit V2 speaker, without stopping the program. */
function beep(ms: number, hz: number) {
    control.inBackground(function () {
        music.playTone(hz, ms)
    })
}

// ============================================================================
//  NAFSAN ROBOTICS R1 - micro:bit edition: Bluetooth 4WD robot
// ============================================================================
//  Hardware : BBC micro:bit V2 on a micro:bit breakout board + a PCA9685 16-channel servo board
//             4 TT gear motors:  M1 left front   M2 right front   M3 left rear   M4 right rear
//             HC-SR04P "eyes" in the face: TRIG -> P1, ECHO -> P2 (3V / GND from the breakout)
//             optional: 3 TCRT5000 line sensors, OUT -> P13 (left) P14 (centre) P15 (right)
//             the micro:bit's own speaker = horn and beeps, its LED display (above the roof,
//             facing the rear) = face and tail lights
//             2 x 18650 -> switch -> breakout power (micro:bit) and DRV8833 VM (motors)
//  Phone app: PhoneApp/Robot1_Controller.html (Web Bluetooth), or any
//             Bluetooth UART app that sends the characters below + newline.
//
//  Commands:  F forward   B back   L spin left   R spin right   S stop
//             G fwd-left  I fwd-right  H back-left  J back-right
//             0..9 speed (slow..fast)   q fastest
//             U / u  tail lights (the whole LED display) on / off
//             V / v  horn on / off
//             M manual   A obstacle-avoid   N line-follow      (X / x = A / M)
//             D  stop everything (all modes off, lights off)
//             #  app hello: turns on the connection-lost failsafe and
//                the distance telemetry "Eyes <cm> cm"
//  micro:bit buttons:  A = avoid mode on / off   B = line-follow on / off   A+B = stop everything
// ============================================================================

// ---------------- settings ----------------
// If a side drives backwards when you send F, flip it here (no rewiring needed).
const INVERT_LEFT = false
const INVERT_RIGHT = false
const STOP_DISTANCE_CM = 15      // manual mode: refuses to drive into walls
const AVOID_DISTANCE_CM = 25     // auto mode: start avoiding below this
const TURN_SPEED_PCT = 80        // spin speed relative to drive speed
const CURVE_INNER_PCT = 35       // inner wheels in G / I / H / J curves
const LINE_ON_BLACK = 1          // most TCRT5000 modules output 1 (HIGH) on black
const FAILSAFE_MS = 700          // stop if the app goes silent

// ---------------- state ----------------
const MANUAL = 0, AVOID = 1, LINE = 2
let mode = MANUAL
let speedPwm = 200               // 0..255
let driveCmd = "S"
let hornOn = false
let smartApp = false
let lightsOn = false
let distanceCm = 400
let lastTelemetry = 0
let avoidStep = 0                // 0 cruise, 1 reverse, 2 turn
let avoidUntil = 0


// ---------------- motors ----------------
function drive(left: number, right: number) {
    if (INVERT_LEFT) left = -left
    if (INVERT_RIGHT) right = -right
    drv.motor(1, left)
    drv.motor(3, left)
    drv.motor(2, right)
    drv.motor(4, right)
}

function stopMotors() {
    drive(0, 0)
}

function applyDrive(c: string) {
    const s = speedPwm
    const t = Math.idiv(speedPwm * TURN_SPEED_PCT, 100)
    const inner = Math.idiv(speedPwm * CURVE_INNER_PCT, 100)
    if (c == "F") drive(s, s)
    else if (c == "B") drive(-s, -s)
    else if (c == "L") drive(-t, t)
    else if (c == "R") drive(t, -t)
    else if (c == "G") drive(inner, s)
    else if (c == "I") drive(s, inner)
    else if (c == "H") drive(-inner, -s)
    else if (c == "J") drive(-s, -inner)
    else stopMotors()
}

function goesForward(c: string): boolean {
    return c == "F" || c == "G" || c == "I"
}

// ---------------- display ----------------
function showFace() {
    if (lightsOn) {
        led.setBrightness(255)
        basic.showLeds(`
            # # # # #
            # # # # #
            # # # # #
            # # # # #
            # # # # #
            `)
        return
    }
    led.setBrightness(160)
    if (mode == AVOID) basic.showIcon(IconNames.Target)
    else if (mode == LINE) basic.showArrow(ArrowNames.North)
    else if (link.connected) basic.showIcon(IconNames.Happy)
    else basic.showIcon(IconNames.Asleep)
}

function hornOff() {
    hornOn = false
    music.stopAllSounds()
}

function setMode(m: number) {
    mode = m
    stopMotors()
    driveCmd = "S"
    avoidStep = 0
    beep(80, m == MANUAL ? 1500 : (m == AVOID ? 2000 : 2500))
    showFace()
}

// ---------------- commands ----------------
function handle(c: string) {
    const k = "0123456789".indexOf(c)
    if (k >= 0) {
        speedPwm = 90 + Math.idiv(k * 145, 9)
        if (mode == MANUAL) applyDrive(driveCmd)
        return
    }
    if (c == "q") {
        speedPwm = 255
        if (mode == MANUAL) applyDrive(driveCmd)
    } else if (c == "U" || c == "W") {
        lightsOn = true
        showFace()
    } else if (c == "u" || c == "w") {
        lightsOn = false
        showFace()
    } else if (c == "V") {
        if (!hornOn) music.ringTone(880)
        hornOn = true
    } else if (c == "v") hornOff()
    else if (c == "X" || c == "A") setMode(AVOID)
    else if (c == "N") setMode(LINE)
    else if (c == "x" || c == "M") setMode(MANUAL)
    else if (c == "D") {
        lightsOn = false
        hornOff()
        setMode(MANUAL)
    } else if (c == "#") {
        smartApp = true
        beep(60, 2600)
    } else if ("FBLRSGIHJ".indexOf(c) >= 0) {
        if (mode != MANUAL) setMode(MANUAL)          // touching the D-pad takes over
        driveCmd = c
        if (goesForward(c) && distanceCm < STOP_DISTANCE_CM) {
            stopMotors()
            beep(120, 400)
            return
        }
        applyDrive(c)
    }
}

// ---------------- auto modes ----------------
function obstacleAvoid(now: number) {
    const cruise = Math.min(speedPwm, 190)
    if (avoidStep == 0) {
        if (distanceCm < AVOID_DISTANCE_CM) {
            stopMotors()
            beep(60, 1000)
            avoidStep = 1
            avoidUntil = now + 350
            drive(-cruise, -cruise)
        } else drive(cruise, cruise)
    } else if (avoidStep == 1) {
        if (now > avoidUntil) {
            avoidStep = 2
            avoidUntil = now + 300 + randint(0, 400)
            if (Math.randomBoolean()) drive(-cruise, cruise)
            else drive(cruise, -cruise)
        }
    } else if (avoidStep == 2) {
        if (now > avoidUntil) {
            avoidStep = distanceCm < AVOID_DISTANCE_CM ? 1 : 0
            if (avoidStep == 1) {
                avoidUntil = now + 250
                drive(-cruise, -cruise)
            }
        }
    }
}

let lineLast = 0                 // -1 left, 0 centre, 1 right

function lineFollow() {
    const l = pins.digitalReadPin(DigitalPin.P13) == LINE_ON_BLACK
    const c = pins.digitalReadPin(DigitalPin.P14) == LINE_ON_BLACK
    const r = pins.digitalReadPin(DigitalPin.P15) == LINE_ON_BLACK
    const s = Math.min(speedPwm, 170)                // slower is more reliable
    if (distanceCm < STOP_DISTANCE_CM) {             // something on the track
        stopMotors()
        return
    }
    if (c && !l && !r) {
        drive(s, s)
        lineLast = 0
    } else if (l && !r) {
        drive(Math.idiv(s, 4), s)
        lineLast = -1
    } else if (r && !l) {
        drive(s, Math.idiv(s, 4))
        lineLast = 1
    } else if (l && c && r) drive(s, s)              // crossing / thick line
    else {                                           // line lost: search
        if (lineLast < 0) drive(-Math.idiv(s, 2), s)
        else if (lineLast > 0) drive(s, -Math.idiv(s, 2))
        else drive(Math.idiv(s, 2), Math.idiv(s, 2))
    }
}

input.onButtonPressed(Button.A, function () { handle(mode == AVOID ? "M" : "A") })
input.onButtonPressed(Button.B, function () { handle(mode == LINE ? "M" : "N") })
input.onButtonPressed(Button.AB, function () { handle("D") })

// ---------------- start ----------------
sonar.setPins(DigitalPin.P1, DigitalPin.P2)
pins.setPull(DigitalPin.P13, PinPullMode.PullNone)
pins.setPull(DigitalPin.P14, PinPullMode.PullNone)
pins.setPull(DigitalPin.P15, PinPullMode.PullNone)
drv.init()
stopMotors()
link.start(handle)
lightsOn = true
showFace()
beep(90, 1800)
basic.pause(120)
beep(90, 2400)
basic.pause(150)
lightsOn = false
showFace()

// sonar, wall stop, telemetry and the face, about 15 x per second
control.inBackground(function () {
    let wasConnected = false
    while (true) {
        distanceCm = sonar.cm()
        const now = control.millis()
        if (mode == MANUAL && goesForward(driveCmd) && distanceCm < STOP_DISTANCE_CM) {
            stopMotors()
            driveCmd = "S"
            beep(120, 400)
        }
        if (smartApp && now - lastTelemetry >= 400) {
            lastTelemetry = now
            link.send("Eyes " + (distanceCm >= 400 ? "--" : "" + distanceCm) + " cm")
        }
        if (link.connected != wasConnected) {
            wasConnected = link.connected
            if (!wasConnected) smartApp = false
            showFace()
        }
        basic.pause(60)
    }
})

// control loop, 50 x per second
basic.forever(function () {
    const now = control.millis()
    if (smartApp && mode == MANUAL && driveCmd != "S" && now - link.lastCmd > FAILSAFE_MS) {
        stopMotors()
        driveCmd = "S"
    }
    if (mode == AVOID) obstacleAvoid(now)
    else if (mode == LINE) lineFollow()
    basic.pause(20)
})
