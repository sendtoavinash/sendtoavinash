#!/usr/bin/env python3
"""One-time prep: subset fonts to WOFF2, record glyph widths, export brand icons.

Only needed if you change fonts or icons. Requires: pip install fonttools brotli
Usage: python3 scripts/prepare_assets.py <dir-with-ttf-files> <simple-icons-icons-dir>

Fonts (SIL Open Font License 1.1): Playfair Display, Inter, JetBrains Mono (Google Fonts).
Icons (CC0): simple-icons.
"""
import json
import sys
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
FONT_OUT = HERE / "fonts"
CHARS = "".join(chr(c) for c in range(32, 127)) + "·—–−’‘“”…→↗©•"

FONTS = {  # key: (file glob, axis values)
    "serif600": ("PlayfairDisplay*", {"wght": 600}),
    "sans400": ("Inter*", {"wght": 400, "opsz": 14}),
    "sans600": ("Inter*", {"wght": 600, "opsz": 14}),
    "mono400": ("JetBrainsMono*", {"wght": 400}),
}

ICONS = ["openjdk", "python", "typescript", "javascript", "springboot", "spring", "springsecurity",
         "react", "nextdotjs", "tailwindcss", "html5", "css", "apachekafka", "apacheavro",
         "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "docker", "kubernetes",
         "jenkins", "prometheus", "grafana", "splunk", "claude", "cursor", "langchain",
         "opentelemetry", "github", "x", "gmail"]


def prep_fonts(src: Path):
    FONT_OUT.mkdir(exist_ok=True)
    metrics = {}
    for key, (pattern, axes) in FONTS.items():
        path = next(src.glob(pattern))
        font = TTFont(path)
        axes = {k: v for k, v in axes.items() if k in [a.axisTag for a in font["fvar"].axes]}
        font = instantiateVariableFont(font, axes)
        opts = Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "calt", "lnum", "pnum"]
        opts.name_IDs = ["*"]
        sub = Subsetter(opts)
        sub.populate(text=CHARS)
        sub.subset(font)
        font.flavor = "woff2"
        font.save(FONT_OUT / f"{key}.woff2")
        cmap, hmtx = font.getBestCmap(), font["hmtx"]
        upm = font["head"].unitsPerEm
        metrics[key] = {ch: round(hmtx[cmap[ord(ch)]][0] / upm, 4) for ch in CHARS if ord(ch) in cmap}
        print(key, (FONT_OUT / f"{key}.woff2").stat().st_size // 1024, "KB")
    (FONT_OUT / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False))


def prep_icons(src: Path):
    data_file = src.parent / "data" / "simple-icons.json"
    if not data_file.exists():
        data_file = src.parent / "_data" / "simple-icons.json"
    data = json.loads(data_file.read_text())
    data = data["icons"] if isinstance(data, dict) else data

    def slug(entry):
        if "slug" in entry:
            return entry["slug"]
        import re
        s = entry["title"].lower().replace("+", "plus").replace(".", "dot").replace("&", "and")
        return re.sub(r"[^a-z0-9]", "", s)

    hexes = {slug(e): e["hex"] for e in data}
    out = {}
    for name in ICONS:
        svg = (src / f"{name}.svg").read_text()
        d = svg.split(' d="', 1)[1].split('"', 1)[0]
        out[name] = {"hex": "#" + hexes.get(name, "D9A75A"), "d": d}
    (HERE / "icons.json").write_text(json.dumps(out, indent=0))
    print("icons:", len(out))


if __name__ == "__main__":
    prep_fonts(Path(sys.argv[1]))
    prep_icons(Path(sys.argv[2]))
