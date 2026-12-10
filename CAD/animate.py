#!/usr/bin/env python3
"""NAFSAN ROBOTICS R1 (micro:bit edition) - 3D animation video.

Assembly fly-in, phone-app driving, the wall stop, auto obstacle avoid and line follow. The robot is driven
by a Python copy of the robot program (MakeCode/robot.ts: same drive mixes, same avoid steps, same
line-follow rules, 50 Hz control loop, sonar every 60 ms), so the video shows what the real robot does.

Run:  python animate.py              -> ../Images/robot1_animation.mp4 (+ a short GIF preview)
      python animate.py --test       -> a few still frames in ../Images/anim_test/
Needs manifold3d, numpy, pillow and ffmpeg on the PATH.
"""
import math
import multiprocessing as mp
import os
import random
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hardware_models as hm          # noqa: E402
import robot1_generator as g          # noqa: E402

FPS = 25
W, H = 1280, 720
SS = 2                                 # supersampling
OUT_MP4 = os.path.join(g.IMG_DIR, "robot1_animation.mp4")
OUT_GIF = os.path.join(g.IMG_DIR, "robot1_animation_preview.gif")
FRAMES = os.path.join(g.HERE, "_frames")
BG_TOP, BG_BOT = np.array([226, 233, 242.0]), np.array([246, 248, 251.0])
TILE = 100.0
TILE_A, TILE_B = (262, 268, 276), (288, 290, 294)
ACCENT = (230, 81, 0)
INK = (38, 50, 56)
FONT_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_R = r"C:\Windows\Fonts\segoeui.ttf"
WALL_C = (255, 183, 77)
LINE_C = (34, 36, 40)

# ============================================================================ firmware copy (robot.ts)
STOP_DISTANCE_CM, AVOID_DISTANCE_CM = 15, 25
TURN_SPEED_PCT, CURVE_INNER_PCT = 80, 35
TICK = 0.02                            # control loop, s
MM_PER_PWM = 1.25                      # film: wheel speed (mm/s) per PWM step (200 -> 250 mm/s)
SKID = 0.62                            # skid-steer: 4 fixed wheels turn slower than an ideal 2-wheel robot
TAU = 0.09                             # motor + gearbox spin-up, s
TRACK = 2 * (g.MOTOR_FACE_Y + g.WHEEL_GAP + g.RIM_W / 2)
GZ = -(g.SHAFT_Z - g.ROLL_R)           # plate underside above the floor
SONAR_X = g.SR04_PCB_FRONT + 10.0      # front of the HC-SR04 cans (body frame)
SENSORS = ((97.5, 15.0), (97.5, 0.0), (97.5, -15.0))     # TCRT5000 left / centre / right (P13 P14 P15)
SEED = 15
LINE_W = 19.0                          # electrical tape


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---- world -------------------------------------------------------------------------------------
ARENA = (0.0, 2600.0)                  # avoid scene: centre of a walled pen
TRACK_C = (2800.0, 0.0)                # line scene: centre of the oval


def arena_walls():
    cx, cy = ARENA
    a, t = 760.0, 24.0
    return [(cx - a, cx + a, cy + a - t, cy + a), (cx - a, cx + a, cy - a, cy - a + t),
            (cx - a, cx - a + t, cy - a, cy + a), (cx + a - t, cx + a, cy - a, cy + a),
            (cx + 140, cx + 300, cy - 120, cy + 60)]                      # a box in the middle


def line_points():
    """Closed oval of tape, 5 mm steps (counter-clockwise)."""
    cx, cy = TRACK_C
    R, L = 330.0, 420.0
    pts = []
    for k in range(int(L / 5)):
        pts.append((cx - L / 2 + k * 5, cy - R))
    for k in range(int(math.pi * R / 5)):
        a = -math.pi / 2 + k * 5 / R
        pts.append((cx + L / 2 + R * math.cos(a), cy + R * math.sin(a)))
    for k in range(int(L / 5)):
        pts.append((cx + L / 2 - k * 5, cy + R))
    for k in range(int(math.pi * R / 5)):
        a = math.pi / 2 + k * 5 / R
        pts.append((cx - L / 2 + R * math.cos(a), cy + R * math.sin(a)))
    return np.array(pts)


LINE = line_points()


def ray_box(ox, oy, dx, dy, b):
    x0, x1, y0, y1 = b
    tmin, tmax = 0.0, 1e9
    for o, d, lo, hi in ((ox, dx, x0, x1), (oy, dy, y0, y1)):
        if abs(d) < 1e-12:
            if o < lo or o > hi:
                return None
        else:
            t1, t2 = (lo - o) / d, (hi - o) / d
            tmin, tmax = max(tmin, min(t1, t2)), min(tmax, max(t1, t2))
    return tmin if tmin <= tmax else None


class Sim:
    """Robot state + a tick-by-tick copy of the firmware. Records one entry per video frame."""

    def __init__(self, walls):
        self.walls = walls
        self.x = self.y = self.yaw = 0.0
        self.vl = self.vr = 0.0                # actual side speeds, mm/s
        self.pl = self.pr = 0                  # PWM commands
        self.al = self.ar = 0.0                # wheel angles, rad
        self.mode, self.drive_cmd, self.speed = "MANUAL", "S", 202
        self.dist = 400
        self.beep_until = -1.0
        self.avoid_step, self.avoid_until, self.line_last = 0, 0.0, 0
        self.t = 0.0
        self.tick = 0
        self.rng = random.Random(SEED)
        self.frames = []

    # ---- motors / sensors
    def drive(self, l, r):
        self.pl, self.pr = clamp(l, -255, 255), clamp(r, -255, 255)

    def apply_drive(self, c):
        s = self.speed
        t = s * TURN_SPEED_PCT // 100
        i = s * CURVE_INNER_PCT // 100
        m = {"F": (s, s), "B": (-s, -s), "L": (-t, t), "R": (t, -t), "G": (i, s), "I": (s, i),
             "H": (-i, -s), "J": (-s, -i)}
        self.drive(*m.get(c, (0, 0)))

    def sonar(self):
        ox = self.x + SONAR_X * math.cos(self.yaw)
        oy = self.y + SONAR_X * math.sin(self.yaw)
        best = 1e9
        for da in (-9, -3, 3, 9):
            a = self.yaw + math.radians(da)
            for b in self.walls:
                d = ray_box(ox, oy, math.cos(a), math.sin(a), b)
                if d is not None:
                    best = min(best, d)
        return 400 if best > 4000 else int(best / 10)

    def on_black(self, sx, sy):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        px, py = self.x + sx * c - sy * s, self.y + sx * s + sy * c
        d = np.min((LINE[:, 0] - px) ** 2 + (LINE[:, 1] - py) ** 2)
        return d < (LINE_W / 2) ** 2

    def beep(self):
        self.beep_until = self.t + 0.35

    # ---- firmware
    def handle(self, c):
        if c in "FBLRSGIHJ":
            if self.mode != "MANUAL":
                self.set_mode("MANUAL")
            self.drive_cmd = c
            if c in "FGI" and self.dist < STOP_DISTANCE_CM:
                self.drive(0, 0)
                self.beep()
                return
            self.apply_drive(c)
        elif c == "A":
            self.set_mode("AVOID")
        elif c == "N":
            self.set_mode("LINE")
        elif c == "M":
            self.set_mode("MANUAL")

    def set_mode(self, m):
        self.mode, self.drive_cmd, self.avoid_step = m, "S", 0
        self.drive(0, 0)

    def obstacle_avoid(self):
        now, cruise = self.t, min(self.speed, 190)
        if self.avoid_step == 0:
            if self.dist < AVOID_DISTANCE_CM:
                self.beep()
                self.avoid_step, self.avoid_until = 1, now + 0.35
                self.drive(-cruise, -cruise)
            else:
                self.drive(cruise, cruise)
        elif self.avoid_step == 1:
            if now > self.avoid_until:
                self.avoid_step, self.avoid_until = 2, now + 0.3 + self.rng.randint(0, 400) / 1000
                if self.rng.random() < 0.5:
                    self.drive(-cruise, cruise)
                else:
                    self.drive(cruise, -cruise)
        elif now > self.avoid_until:
            self.avoid_step = 1 if self.dist < AVOID_DISTANCE_CM else 0
            if self.avoid_step == 1:
                self.avoid_until = now + 0.25
                self.drive(-cruise, -cruise)

    def line_follow(self):
        l, c, r = (self.on_black(*p) for p in SENSORS)
        s = min(self.speed, 170)
        if self.dist < STOP_DISTANCE_CM:
            self.drive(0, 0)
        elif c and not l and not r:
            self.drive(s, s)
            self.line_last = 0
        elif l and not r:
            self.drive(s // 4, s)
            self.line_last = -1
        elif r and not l:
            self.drive(s, s // 4)
            self.line_last = 1
        elif l and c and r:
            self.drive(s, s)
        elif self.line_last < 0:
            self.drive(-s // 2, s)
        elif self.line_last > 0:
            self.drive(s, -s // 2)
        else:
            self.drive(s // 2, s // 2)
        return l, c, r

    def step(self):
        if self.tick % 3 == 0:                                   # sonar task, every 60 ms
            self.dist = self.sonar()
            if self.mode == "MANUAL" and self.drive_cmd in "FGI" and self.dist < STOP_DISTANCE_CM:
                self.drive(0, 0)
                self.drive_cmd = "S"
                self.beep()
        sens = None
        if self.mode == "AVOID":
            self.obstacle_avoid()
        elif self.mode == "LINE":
            sens = self.line_follow()
        # ---- physics
        k = TICK / TAU
        self.vl += (self.pl * MM_PER_PWM - self.vl) * min(1.0, k)
        self.vr += (self.pr * MM_PER_PWM - self.vr) * min(1.0, k)
        v = (self.vl + self.vr) / 2
        w = (self.vr - self.vl) / TRACK * SKID
        self.yaw += w * TICK
        self.x += v * TICK * math.cos(self.yaw - w * TICK / 2)
        self.y += v * TICK * math.sin(self.yaw - w * TICK / 2)
        self.al += self.vl * TICK / g.ROLL_R
        self.ar += self.vr * TICK / g.ROLL_R
        self.t += TICK
        self.tick += 1
        return sens

    def run(self, secs, cap, cam, until=None, fly=False):
        n = int(round(secs / TICK))
        for i in range(n):
            sens = self.step()
            if i % 2 == 1:
                self.frames.append(dict(x=self.x, y=self.y, yaw=self.yaw, al=self.al, ar=self.ar, mode=self.mode,
                                        dist=self.dist, beep=self.t < self.beep_until, cap=cap, cam=cam, sens=sens,
                                        fly=fly))
            if until and until(self):
                return

    def place(self, x, y, yaw_deg):
        self.x, self.y, self.yaw = x, y, math.radians(yaw_deg)
        self.vl = self.vr = 0.0
        self.drive(0, 0)
        self.dist = self.sonar()
        self.beep_until = -1.0


def script(walls):
    s = Sim(walls)
    close = dict(az=-38, el=24, sc=2.5, lead=0.0, smooth=0.12)
    # ---- intro: assembly fly-in, title card
    s.run(5.2, None, dict(close, az=-40, sc=2.0, z=105.0), fly=True)
    # ---- manual driving
    chase = dict(az=-55, el=26, sc=1.75, lead=110.0, smooth=0.06, rel=True)
    s.handle("F")
    s.run(2.2, ("F", "Hold ▲ to drive", "Phone app over Bluetooth · release = stop"), chase)
    s.handle("G")
    s.run(2.2, ("G", "Curve left", "outer wheels full speed, inner wheels 35 %"), chase)
    s.handle("R")
    s.run(0.8, ("R", "Spin on the spot", "left wheels forward, right wheels back"), dict(chase, sc=2.0))
    s.handle("B")
    s.run(1.0, ("B", "Back", ""), chase)
    s.handle("S")
    s.run(0.7, ("■", "Stop", ""), chase)
    pose = (s.x, s.y, s.yaw)
    s.handle("F")
    s.run(4.5, ("F", "Wall ahead?", "the HC-SR04 eyes stop it 15 cm before the wall - even when you hold ▲"),
          dict(chase, az=-105, el=22, sc=1.5, lead=260.0), until=lambda q: q.drive_cmd == "S" and abs(q.vl) < 5)
    s.run(1.4, ("F", "Wall ahead?", "the HC-SR04 eyes stop it 15 cm before the wall - even when you hold ▲"),
          dict(chase, az=-105, el=22, sc=1.5, lead=260.0))
    # ---- auto obstacle avoid
    s.place(ARENA[0] - 420, ARENA[1] - 380, 35)
    s.handle("A")
    s.run(15.0, ("A", "Auto obstacle avoid", "cruise · closer than 25 cm: beep, reverse, turn a random way"),
          dict(az=-70, el=52, sc=0.78, lead=0.0, smooth=0.03, pull=(ARENA[0], ARENA[1], 0.6)))
    # ---- line follow
    s.place(TRACK_C[0] - 80, TRACK_C[1] - 330, 0)
    s.handle("N")
    s.run(13.0, ("N", "Line follow", "3 TCRT5000 sensors under the bumper read the black tape"),
          dict(az=-60, el=40, sc=1.25, lead=60.0, smooth=0.05, pull=(TRACK_C[0], TRACK_C[1], 0.35)))
    # ---- outro
    s.handle("M")
    s.run(4.2, "END", dict(az=-30, el=20, sc=2.0, lead=0.0, smooth=0.05, orbit=60, rel=True, z=105.0))
    return s


def simulate():
    first = script(arena_walls())
    # put a wall in front of where the robot will be when it drives at the wall, then simulate again
    k = next(i for i, f in enumerate(first.frames) if f["cap"] and f["cap"][1] == "Wall ahead?")
    f = first.frames[k]
    x, y = f["x"] + 760 * math.cos(f["yaw"]), f["y"] + 760 * math.sin(f["yaw"])
    wall_box = (x - 140, x + 140, y - 140, y + 140)          # a big box straight ahead
    walls = arena_walls() + [wall_box]
    return script(walls), walls


# ============================================================================ models
def tri(m):
    v, t = g.mesh_arrays(m)
    return v[t]


def merge(items):
    """[(Manifold, colour)] -> [(tris, colour)] with one entry per colour."""
    by = {}
    for m, c in items:
        by.setdefault(tuple(c), []).append(tri(m))
    return [(np.concatenate(v), c) for c, v in by.items()]


class Model:
    def __init__(self):
        plate, shell = g.chassis_plate(), g.body_shell()
        bumper, lsb = g.front_bumper(), g.line_sensor_bracket()
        wheel, tire = g.wheel_rim(), g.tyre()
        motors = []
        for sx in (1, -1):
            for sy in (1, -1):
                motors += hm.tt_motor(sx, sy) + hm.motor_screws(sx, sy)
        self.groups = {
            "plate": merge(hm.painted(plate, "plate", hm.PLATE_GREY) + hm.painted(bumper, "bumper", hm.PLATE_GREY)
                           + hm.painted(lsb, "lsb", hm.PLATE_GREY) + hm.line_sensors() + hm.front_screws()),
            "motors": merge(motors),
            "battery": merge(hm.battery_pack() + hm.straps()),
            "board": merge(hm.board_spacers() + hm.pillar_screws() + hm.buck()),
            "mb": merge(hm.microbit_board() + hm.board_screws() + hm.wires_up()),
            "shell": merge(hm.shell_items(shell)),
        }
        self.wheels = {}
        for sx in (1, -1):
            for sy in (1, -1):
                self.wheels[(sx, sy)] = merge(hm.wheel_items(wheel, tire, sx, sy))

    def robot(self, fr, fly_t=None):
        """World triangles of the whole robot for one frame."""
        c, s = math.cos(fr["yaw"]), math.sin(fr["yaw"])
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        t = np.array([fr["x"], fr["y"], GZ])
        out = []
        for name, items in self.groups.items():
            d = fly_offset(name, fly_t)
            out += [(tr + d, col) for tr, col in items]
        for (sx, sy), items in self.wheels.items():
            a = fr["al"] if sy > 0 else fr["ar"]
            ca, sa = math.cos(a), math.sin(a)
            Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
            ctr = np.array([sx * g.AXLE_X, 0.0, g.SHAFT_Z])
            d = fly_offset(f"wheel{sy}", fly_t)
            out += [((tr - ctr) @ Ry.T + ctr + d, col) for tr, col in items]
        return [(tr @ R.T + t, col) for tr, col in out]


FLY = {"plate": ((0, 0, 0), 0.0, 0.1), "motors": ((0, 0, -90), 0.3, 1.3), "battery": ((0, 0, -160), 0.8, 1.8),
       "board": ((0, 0, 160), 1.3, 2.3), "mb": ((0, 0, 240), 1.7, 2.7), "wheel1": ((0, 170, 0), 2.2, 3.1),
       "wheel-1": ((0, -170, 0), 2.2, 3.1), "shell": ((0, 0, 280), 2.8, 4.0)}


def fly_offset(name, t):
    if t is None:
        return np.zeros(3)
    d, t0, t1 = FLY[name]
    return np.array(d, float) * (1 - ease((t - t0) / (t1 - t0)))


def raster(items, az, el, scale, centre, Wp, Hp):
    tris = np.concatenate([t for t, _ in items])
    cols = np.concatenate([np.tile(np.array(c, float), (len(t), 1)) for t, c in items])
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    r = np.cross([0, 0, 1.0], d)
    r /= np.linalg.norm(r)
    u = np.cross(d, r)
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)
    nrm /= ln[:, None]
    keep = nrm @ d > 1e-6                       # back-face culling (closed meshes)
    tris, cols, nrm = tris[keep], cols[keep], nrm[keep]
    light = np.array([0.35, -0.45, 0.82]) + d * 0.6
    light /= np.linalg.norm(light)
    shade = 0.35 + 0.55 * np.abs(nrm @ light) + 0.10 * np.abs(nrm @ d)
    col = cols * shade[:, None]
    P = np.stack([tris @ r, tris @ u, tris @ d], axis=-1)
    off = np.array([Wp / 2 - float(centre @ r) * scale, Hp / 2 - float(centre @ u) * scale])
    S = np.empty_like(P)
    S[..., 0] = P[..., 0] * scale + off[0]
    S[..., 1] = Hp - (P[..., 1] * scale + off[1])
    S[..., 2] = P[..., 2]
    x0, y0 = np.floor(S[..., 0].min(1)), np.floor(S[..., 1].min(1))
    x1, y1 = np.ceil(S[..., 0].max(1)), np.ceil(S[..., 1].max(1))
    vis = (x1 >= 0) & (y1 >= 0) & (x0 < Wp) & (y0 < Hp)
    S, col, x0, y0, x1, y1 = S[vis], col[vis], x0[vis], y0[vis], x1[vis], y1[vis]
    zbuf = np.full(Hp * Wp, -1e9)
    img = np.zeros((Hp * Wp, 3))
    bw = np.maximum(x1 - x0, y1 - y0)
    for lo, hi in ((0, 4), (4, 8), (8, 16), (16, 32)):          # small triangles, all at once
        sel = np.nonzero((bw > lo) & (bw <= hi) | ((lo == 0) & (bw <= 0)))[0]
        for ch in np.array_split(sel, max(1, len(sel) * (hi + 1) ** 2 // 1_500_000 + 1)):
            if len(ch) == 0:
                continue
            gx, gy = np.meshgrid(np.arange(hi + 1), np.arange(hi + 1))
            px = x0[ch, None] + gx.ravel()[None] + 0.5
            py = y0[ch, None] + gy.ravel()[None] + 0.5
            Sx, Sy, Sz = S[ch, :, 0], S[ch, :, 1], S[ch, :, 2]
            den = (Sy[:, 1] - Sy[:, 2]) * (Sx[:, 0] - Sx[:, 2]) + (Sx[:, 2] - Sx[:, 1]) * (Sy[:, 0] - Sy[:, 2])
            ok = np.abs(den) > 1e-9
            den = np.where(ok, den, 1.0)[:, None]
            w0 = ((Sy[:, 1, None] - Sy[:, 2, None]) * (px - Sx[:, 2, None]) + (Sx[:, 2, None] - Sx[:, 1, None]) * (py - Sy[:, 2, None])) / den
            w1 = ((Sy[:, 2, None] - Sy[:, 0, None]) * (px - Sx[:, 2, None]) + (Sx[:, 0, None] - Sx[:, 2, None]) * (py - Sy[:, 2, None])) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & ok[:, None] & \
                     (px >= 0) & (px < Wp) & (py >= 0) & (py < Hp)
            z = w0 * Sz[:, 0, None] + w1 * Sz[:, 1, None] + w2 * Sz[:, 2, None]
            ti = np.broadcast_to(ch[:, None], px.shape)[inside]
            pix = (py[inside].astype(np.int64)) * Wp + px[inside].astype(np.int64)
            zz = z[inside]
            o = np.lexsort((zz, pix))                 # per pixel, nearest last
            pix, zz, ti = pix[o], zz[o], ti[o]
            last = np.ones(len(pix), bool)
            last[:-1] = pix[1:] != pix[:-1]
            pix, zz, ti = pix[last], zz[last], ti[last]
            upd = zz > zbuf[pix]
            zbuf[pix[upd]] = zz[upd]
            img[pix[upd]] = col[ti[upd]]
    zb2, im2 = zbuf.reshape(Hp, Wp), img.reshape(Hp, Wp, 3)
    for i in np.nonzero(bw > 32)[0]:                              # big triangles one by one
        (ax, ay, az_), (bx, by, bz), (cx, cy, cz) = S[i]
        xa, xb = int(max(0, x0[i])), int(min(Wp - 1, x1[i]))
        ya, yb = int(max(0, y0[i])), int(min(Hp - 1, y1[i]))
        if xb < xa or yb < ya:
            continue
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        z = w0 * az_ + w1 * bz + w2 * cz
        sub = zb2[ya:yb + 1, xa:xb + 1]
        upd = inside & (z > sub)
        sub[upd] = z[upd]
        im2[ya:yb + 1, xa:xb + 1][upd] = col[i]
    empty = zb2 < -1e8
    grad = (BG_TOP[None, :] + (BG_BOT - BG_TOP)[None, :] * np.linspace(0, 1, Hp)[:, None])
    im2[empty] = np.broadcast_to(grad[:, None, :], (Hp, Wp, 3))[empty]
    edge = np.zeros_like(empty)
    for dy, dx in ((0, 1), (1, 0)):
        edge |= np.abs(zb2 - np.roll(np.roll(zb2, dy, 0), dx, 1)) > 2.5
    im2[edge] *= 0.35
    return np.clip(im2, 0, 255).astype(np.uint8), (r, u, scale, off)


def floor_tris(centre, reach=900.0):
    out_a, out_b = [], []
    i0, i1 = int(math.floor((centre[0] - reach) / TILE)), int(math.ceil((centre[0] + reach) / TILE))
    j0, j1 = int(math.floor((centre[1] - reach) / TILE)), int(math.ceil((centre[1] + reach) / TILE))
    for i in range(i0, i1):
        for j in range(j0, j1):
            xa, xb, ya, yb = i * TILE, (i + 1) * TILE, j * TILE, (j + 1) * TILE
            q = np.array([[[xa, ya, 0], [xb, ya, 0], [xb, yb, 0]], [[xa, ya, 0], [xb, yb, 0], [xa, yb, 0]]], float)
            (out_a if (i + j) % 2 else out_b).append(q)
    return [(np.concatenate(out_a), TILE_A), (np.concatenate(out_b), TILE_B)]


def shadow_tris(fr):
    n = 28
    ang = np.linspace(0, 2 * math.pi, n + 1)
    ring = np.stack([112 * np.cos(ang), 82 * np.sin(ang)], 1)
    c, s = math.cos(fr["yaw"]), math.sin(fr["yaw"])
    ring = ring @ np.array([[c, s], [-s, c]]) + np.array([fr["x"], fr["y"]])
    return np.array([[[fr["x"], fr["y"], 0.4], [*ring[k], 0.4], [*ring[k + 1], 0.4]] for k in range(n)])


def line_tris():
    P = LINE
    Q = np.roll(P, -1, axis=0)
    d = Q - P
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None] * LINE_W / 2
    z = np.full((len(P), 1), 0.6)
    a, b = np.hstack([P - n, z]), np.hstack([Q - n, z])
    c, e = np.hstack([Q + n, z]), np.hstack([P + n, z])
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, e], 1)])


def wall_tris(walls):
    out = []
    for x0, x1, y0, y1 in walls:
        out.append(tri(g.box(x0, x1, y0, y1, 0.0, 110.0)))
    return np.concatenate(out)


# ============================================================================ camera
def cameras(frames):
    out, c, hs = [], None, None
    orbit0 = None
    for k, f in enumerate(frames):
        cam = f["cam"]
        z = cam.get("z", 60.0)
        tgt = np.array([f["x"] + cam["lead"] * math.cos(f["yaw"]), f["y"] + cam["lead"] * math.sin(f["yaw"]), z])
        if "pull" in cam:
            px, py, w = cam["pull"]
            tgt = tgt * (1 - w) + np.array([px, py, z]) * w
        jump = c is None or np.linalg.norm(tgt[:2] - c[:2]) > 900
        c = tgt if jump else c + (tgt - c) * cam["smooth"]
        hs = f["yaw"] if jump or hs is None else hs + (f["yaw"] - hs) * 0.04     # slow camera heading
        az = cam["az"] + (math.degrees(hs) if cam.get("rel") else 0.0)
        if "orbit" in cam:
            orbit0 = k if orbit0 is None else orbit0
            az += cam["orbit"] * ease((k - orbit0) / 100)
        out.append((az, cam["el"], cam["sc"], c.copy()))
    # soften the zoom / angle changes between scenes that do not cut
    sm = [out[0]]
    for k in range(1, len(out)):
        a0, e0, s0, _ = sm[-1]
        a1, e1, s1, c1 = out[k]
        cut = np.linalg.norm(out[k][3][:2] - out[k - 1][3][:2]) > 600
        if cut:
            sm.append(out[k])
        else:
            sm.append((a0 + (a1 - a0) * 0.06, e0 + (e1 - e0) * 0.06, s0 + (s1 - s0) * 0.06, c1))
    return sm


# ============================================================================ overlays
def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


F_BIG, F_MID, F_SUB, F_CHIP, F_SMALL = (font(FONT_B, 62), font(FONT_B, 34), font(FONT_R, 22), font(FONT_B, 26),
                                        font(FONT_R, 18))


def overlay(img, fr, t):
    im = img.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([0, 0, W, 6], fill=ACCENT + (255,))
    d.text((W - 24, H - 22), "NAFSAN ROBOTICS R1 · micro:bit", font=F_SMALL, fill=(84, 110, 122, 230), anchor="rs")
    cap = fr["cap"]
    if cap is None or cap == "END":
        if cap is None:
            a = int(255 * clamp(min((t - 0.4) / 0.6, (5.1 - t) / 0.4), 0, 1))
        else:
            a = int(255 * clamp((t - fr["t0"]) / 0.6, 0, 1))
        if a > 0:
            y0 = 36
            d.rounded_rectangle([40, y0, 760, y0 + 196], 16, fill=(255, 255, 255, int(a * 0.85)))
            d.text((70, y0 + 16), "NAFSAN ROBOTICS", font=F_SUB, fill=ACCENT + (a,))
            d.text((66, y0 + 38), "ROBOT R1", font=F_BIG, fill=INK + (a,))
            sub = ("3D-printed Bluetooth 4WD robot  ·  micro:bit edition" if cap is None else
                   "micro:bit V2 + micro:Driver  ·  4 × TT motor  ·  HC-SR04P  ·  phone app")
            d.text((70, y0 + 114), sub, font=F_SUB if cap is None else F_SMALL, fill=(84, 110, 122, a))
            d.text((70, y0 + 152), "2 print beds of 200 × 200 mm  ·  no supports  ·  no soldering on the board",
                   font=F_SMALL, fill=INK + (a,))
    else:
        chip, title, sub = cap
        a = int(255 * clamp((t - fr["t0"]) / 0.35, 0, 1))
        x = 40
        wid = d.textlength(chip, font=F_CHIP) + 46 + d.textlength(title, font=F_MID)
        if sub:
            wid = max(wid, d.textlength(sub, font=F_SUB))
        d.rounded_rectangle([26, 28, 54 + wid, 146 if sub else 104], 14, fill=(255, 255, 255, int(a * 0.82)))
        tw = d.textlength(chip, font=F_CHIP)
        d.rounded_rectangle([x, 40, x + tw + 30, 92], 10, fill=ACCENT + (a,))
        d.text((x + 15, 66), chip, font=F_CHIP, fill=(255, 255, 255, a), anchor="lm")
        x += tw + 46
        d.text((x, 66), title, font=F_MID, fill=INK + (a,), anchor="lm")
        if sub:
            d.text((40, 112), sub, font=F_SUB, fill=(84, 110, 122, a))
        dist = fr["dist"]
        txt = f"Eyes  {dist} cm" if dist < 400 else "Eyes  -- cm"
        d.rounded_rectangle([W - 250, 40, W - 40, 88], 10, fill=(38, 50, 56, 220))
        d.text((W - 145, 64), txt, font=F_CHIP, fill=(255, 255, 255, 255), anchor="mm")
        if fr["sens"] is not None:                       # line sensors: L C R lamps
            for i, (on, lab) in enumerate(zip(fr["sens"], "LCR")):
                cx = W - 205 + i * 60
                d.ellipse([cx - 16, 104, cx + 16, 136], fill=(255, 64, 32, 255) if on else (200, 205, 210, 230))
                d.text((cx, 120), lab, font=F_SMALL, fill=(255, 255, 255, 255), anchor="mm")
        if fr["beep"]:
            d.text((W - 145, 160 if fr["sens"] is not None else 112), "BEEP!", font=F_CHIP, fill=ACCENT + (255,),
                   anchor="mm")
    return Image.alpha_composite(im, lay).convert("RGB")


# ============================================================================ frames
_M = _FR = _CAMS = _WALLS = _LINE = None


def _init(frames, cams, walls):
    global _M, _FR, _CAMS, _WALLS, _LINE
    _M, _FR, _CAMS = Model(), frames, cams
    _WALLS, _LINE = wall_tris(walls), line_tris()


def render_frame(args):
    fi, path = args
    fr = _FR[fi]
    t = fi / FPS
    az, el, sc, centre = _CAMS[fi]
    items = _M.robot(fr, fly_t=t if fr["fly"] else None)
    items += floor_tris(centre, reach=1500.0)
    items.append((shadow_tris(fr), (238, 244, 254)))
    items.append((_WALLS, WALL_C))
    items.append((_LINE, LINE_C))
    img, _ = raster(items, az, el, sc * SS, centre, W * SS, H * SS)
    im = Image.fromarray(img).resize((W, H), Image.LANCZOS)
    overlay(im, fr, t).save(path)
    return fi


def main():
    test = "--test" in sys.argv
    print("Simulating the firmware ...")
    sim, walls = simulate()
    frames = sim.frames
    t0, last = 0.0, None
    for k, f in enumerate(frames):                       # caption start times (for fade-ins)
        key = f["cap"] if not isinstance(f["cap"], tuple) else f["cap"][1]
        if key != last:
            t0, last = k / FPS, key
        f["t0"] = t0
    stops = [k for k, f in enumerate(frames) if f["cap"] and f["cap"][1:2] == ("Wall ahead?",) and f["beep"]]
    if stops:
        print(f"  wall stop at {stops[0] / FPS:.1f} s, distance {frames[stops[0]]['dist']} cm")
    lf = [f for f in frames if f["sens"] is not None]
    print(f"  line follow: on the line {100 * sum(any(f['sens']) for f in lf) / max(1, len(lf)):.0f} % of the time")
    av = [f for f in frames if f["mode"] == "AVOID"]
    print(f"  auto avoid: {sum(1 for a, b in zip(av, av[1:]) if b['beep'] and not a['beep'])} avoid manoeuvres")
    cams = cameras(frames)
    nf = len(frames)
    print(f"  {nf} frames = {nf / FPS:.1f} s")
    if test:
        out = os.path.join(g.IMG_DIR, "anim_test")
        os.makedirs(out, exist_ok=True)
        sel = [int(s * FPS) for s in (0.8, 2.5, 4.4, 6.5, 9.0, 11.0, 15.0, 17.0, 22.0, 27.0, 33.0, 38.0, 44.0)]
        sel = [f for f in sel if f < nf] + [nf - 10]
        jobs = [(f, os.path.join(out, f"t_{f / FPS:05.1f}s.png")) for f in sel]
    else:
        shutil.rmtree(FRAMES, ignore_errors=True)
        os.makedirs(FRAMES)
        jobs = [(f, os.path.join(FRAMES, f"f_{f:05d}.png")) for f in range(nf)]
    print(f"Rendering {len(jobs)} frames ...")
    procs = int(os.environ.get("PROCS", max(1, (os.cpu_count() or 4) - 1)))
    with mp.Pool(procs, initializer=_init, initargs=(frames, cams, walls)) as pool:
        for n, _ in enumerate(pool.imap_unordered(render_frame, jobs, chunksize=4)):
            if n % 60 == 0:
                print(f"  {n}/{len(jobs)}", flush=True)
    if test:
        return
    print("Encoding ...")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    OUT_MP4], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "22", "-t", "5", "-i", OUT_MP4, "-vf",
                    "fps=12,scale=560:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse",
                    OUT_GIF], check=True)
    shutil.rmtree(FRAMES, ignore_errors=True)
    print("wrote", OUT_MP4, f"({os.path.getsize(OUT_MP4) / 1e6:.1f} MB)")
    print("wrote", OUT_GIF, f"({os.path.getsize(OUT_GIF) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
