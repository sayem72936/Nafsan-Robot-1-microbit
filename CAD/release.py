#!/usr/bin/env python3
"""NAFSAN ROBOTICS R1 - copy the FINAL print files into STL/ (the only STLs published on GitHub).

Run after the generators (robot1_generator.py, bed_layouts.py, shell_v2.py), which write their
working files to CAD/build/. STL/ then holds exactly:
  NAFSAN_R1_BED_1_plate_pillars_bracket.stl   chassis plate + 4 board pillars + line-sensor bracket
  NAFSAN_R1_BED_2_shell_v2_bumper.stl         honeycomb body shell (v2, roof-down) + front bumper
  3 preview pictures
"""
import os
import shutil

import robot1_generator as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "STL")
B = g.STL_DIR

FILES = [
    (os.path.join(B, "Combined_beds_200x200", "BED_1_chassis_pillars_linebracket.stl"),
     "NAFSAN_R1_BED_1_plate_pillars_bracket.stl"),
    (os.path.join(B, "v2", "BED_2_body_shell_v2_bumper.stl"), "NAFSAN_R1_BED_2_shell_v2_bumper.stl"),
    (os.path.join(B, "v2", "v2_front_view.png"), "preview_1_finished_robot.png"),
    (os.path.join(ROOT, "Images", "bed_1_layout.png"), "preview_2_BED_1_plate_pillars_bracket.png"),
    (os.path.join(B, "v2", "v2_bed_2_layout.png"), "preview_3_BED_2_shell_v2_bumper.png"),
    (os.path.join(ROOT, "..", "Common", "STL", "NAFSAN_electronics_carrier.stl"), "NAFSAN_electronics_carrier.stl"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    keep = {dst for _, dst in FILES}
    for f in os.listdir(OUT):                      # anything else in STL/ is an old file: remove it
        p = os.path.join(OUT, f)
        if f not in keep and os.path.isfile(p):
            os.remove(p)
            print(f"  removed old {f}")
    for src, dst in FILES:
        shutil.copy2(src, os.path.join(OUT, dst))
        print(f"  STL/{dst}")


if __name__ == "__main__":
    main()
