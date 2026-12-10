#!/usr/bin/env python3
"""Draws Images/robot1_wiring_diagram.svg and .png - NAFSAN ROBOTICS R1, micro:bit edition.

Run:  python wiring_diagram.py      (the PNG needs Chrome or Edge, the SVG does not)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mb_wiring  # noqa: E402

ROOT = os.path.dirname(HERE)
CFG = {
    "title": "NAFSAN ROBOTICS R1",
    "motors": [("M1", ["LEFT FRONT"]), ("M2", ["RIGHT FRONT"]), ("M3", ["LEFT REAR"]), ("M4", ["RIGHT REAR"])],
    "sonar": "HC-SR04P (eyes, in the face)",
    "line": [("P13", "left"), ("P14", "centre"), ("P15", "right")],
    "buck_amps": "3 A",
    "map_title": "WHICH PART IS WHICH",
    "map_lines": ["Robot seen from above, eyes at the front:",
                  "  M1 = left front motor     M2 = right front motor",
                  "  M3 = left rear motor      M4 = right rear motor",
                  "  All red motor wires on +. A wheel turns backwards: swap its 2 wires.",
                  "HC-SR04P: VCC → 3V3, TRIG → P1, ECHO → P2, GND → G",
                  "Line sensors (optional): OUT → P13 / P14 / P15,",
                  "  VCC → 3V3, GND → G of the same row."],
}

if __name__ == "__main__":
    mb_wiring.draw(CFG, os.path.join(ROOT, "Images", "robot1_wiring_diagram.svg"),
                   os.path.join(ROOT, "Images", "robot1_wiring_diagram.png"))
