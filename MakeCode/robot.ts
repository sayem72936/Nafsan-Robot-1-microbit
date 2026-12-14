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
