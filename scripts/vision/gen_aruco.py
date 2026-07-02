#!/usr/bin/env python3
"""
gen_aruco.py — generate printable ArUco markers for workspace calibration.

Prints 4 markers (DICT_4X4_50 ids 0-3) to place at known table corners, plus a combined sheet.
Place ids 0,1,2,3 at known world coordinates (see workspace.py WORLD_MARKERS) to define the
image->table-plane homography. Output PNGs -> datasets/aruco/.
"""
import cv2, numpy as np, os

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(BASE, "datasets", "aruco")
DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
PX = 600          # marker size in px (print ~ 40mm)
IDS = [0, 1, 2, 3]

def main():
    os.makedirs(OUT, exist_ok=True)
    tiles = []
    for i in IDS:
        img = cv2.aruco.generateImageMarker(DICT, i, PX)
        img = cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
        cv2.putText(img, f"id{i}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
        p = os.path.join(OUT, f"aruco_id{i}.png"); cv2.imwrite(p, img); tiles.append(img)
        print("wrote", p)
    top = np.hstack([tiles[0], tiles[1]]); bot = np.hstack([tiles[2], tiles[3]])
    sheet = np.vstack([top, bot])
    p = os.path.join(OUT, "aruco_sheet_0-3.png"); cv2.imwrite(p, sheet); print("wrote", p)

if __name__ == "__main__":
    main()
