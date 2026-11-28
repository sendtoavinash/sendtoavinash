#!/usr/bin/env python3
"""Builds the two photo variants embedded in the SVGs from assets/ProfessionalPortrait.png.

- scripts/portrait-cutout.png : background removed (Apple Vision, see cutout.swift), 256-colour PNG
- scripts/avatar.jpg          : square head-and-shoulders crop for the ID badge

Requires macOS 14+ (for cutout.swift) and Pillow:  pip install pillow
Usage: python3 scripts/prepare_portrait.py
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "assets" / "ProfessionalPortrait.png"

with tempfile.TemporaryDirectory() as tmp:
    raw = Path(tmp) / "cutout.png"
    subprocess.run(["swift", str(HERE / "cutout.swift"), str(SRC), str(raw)], check=True)
    cut = Image.open(raw).convert("RGBA")
    cut = cut.crop(cut.getbbox())
    cut.thumbnail((520, 520), Image.LANCZOS)
    cut.quantize(colors=256, method=Image.FASTOCTREE, dither=Image.FLOYDSTEINBERG).save(
        HERE / "portrait-cutout.png", optimize=True)
    print("portrait-cutout.png", cut.size)

src = Image.open(SRC).convert("RGB")
w, h = src.size
side = int(w * 0.56)
cx, top = int(w * 0.50), int(h * 0.04)
crop = src.crop((cx - side // 2, top, cx + side // 2, top + side)).resize((240, 240), Image.LANCZOS)
crop.save(HERE / "avatar.jpg", quality=84, optimize=True)
print("avatar.jpg", crop.size)
