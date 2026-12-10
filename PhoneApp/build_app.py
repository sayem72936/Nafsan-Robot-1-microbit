#!/usr/bin/env python3
"""Builds Robot1_Controller.html - the phone app of NAFSAN ROBOTICS R1 (micro:bit edition).

Web Bluetooth app: open it in Chrome on Android (or Bluefy on iPhone), tap CONNECT, pick your
"BBC micro:bit". It sends the one-letter commands of MakeCode/robot.ts. Run:  python build_app.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "Common"))
import mb_app  # noqa: E402

H = lambda t, c, cls="": {"text": t, "hold": c, "cls": cls}          # drive while held  # noqa: E731
T = lambda t, c, cls="purple", st=None: {"text": t, "tap": c, "cls": cls, "status": st}  # noqa: E731

CFG = {
    "title": "NAFSAN R1", "sub": "Bluetooth 4WD robot · micro:bit edition", "accent": "#ff7814",
    "tele": "Eyes -- cm",
    "items": [
        ("row", [H("↖", "G", "big"), H("▲", "F", "big acc"), H("↗", "I", "big")]),
        ("row", [H("⟲", "L", "big acc"), T("■", "S", "big red"), H("⟳", "R", "big acc")]),
        ("row", [H("↙", "H", "big"), H("▼", "B", "big acc"), H("↘", "J", "big")]),
        ("slider", {"id": "spd", "label": "Speed", "min": 1, "max": 10, "value": 8, "cmd": "#", "digit": True,
                    "sendOnConnect": True}),
        ("sec", "Modes"),
        ("row", [T("MANUAL", "M", "grey", "Manual"), T("AUTO AVOID", "A", "grey", "Auto obstacle avoid"),
                 T("LINE FOLLOW", "N", "grey", "Line follow")]),
        ("sec", "Fun"),
        ("row", [{"text": "HORN", "hold": "V", "up": "v", "cls": "green"},
                 {"text": "LIGHTS: OFF", "toggle": ("U", "u", "LIGHTS: ON", "LIGHTS: OFF"), "cls": "green"},
                 T("STOP ALL", "D", "red", "Everything stopped")]),
    ],
    "note": "Held arrows drive, release = stop. Android: Chrome · iPhone: Bluefy browser.<br>"
            "micro:bit buttons: A = auto avoid · B = line follow · A+B = stop all",
}

if __name__ == "__main__":
    out = os.path.join(HERE, "Robot1_Controller.html")
    mb_app.build(CFG, out)
    mb_app.screenshot(out, os.path.join(HERE, "..", "Images", "phone_app.png"), 1300)
