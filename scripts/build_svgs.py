#!/usr/bin/env python3
"""Generates the animated SVG cards used by README.md.

Palette: "midnight & gold" (deep navy, champagne gold, copper, ivory).
Edit the content below and re-run:  python3 scripts/build_svgs.py
After changing an SVG, bump ?v=N on its <img> in README.md (GitHub caches images hard).

Rules followed (they keep the cards working on GitHub):
- only CSS + SMIL animation, no JavaScript, nothing loaded from the network
- fonts and photos are embedded as base64 (photos come from scripts/prepare_portrait.py)
- entrance animations use fill-mode `both` and SMIL starts at 0s with keyTimes for delays,
  so a renderer that ignores animation still shows the finished card
"""
import base64
import json
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
OUT.mkdir(exist_ok=True)
METRICS = json.loads((HERE / "fonts" / "metrics.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())
AVATAR = base64.b64encode((HERE / "avatar.jpg").read_bytes()).decode()

# ---------------------------------------------------------------- palette
BG1, BG2, BG3 = "#0B1020", "#0E1526", "#090D18"
PANEL = "#0D1424"
CHAMPAGNE, GOLD, COPPER = "#F3DDB0", "#D9A75A", "#C27552"
IVORY, MUTED, DIM = "#EDE6D6", "#8E97AB", "#566079"
EMERALD = "#5FD3A8"

# ---------------------------------------------------------------- fonts
FACES = {  # css class -> (embedded family, woff2 file, fallback stack)
    "serif": ("AUSerif", "serif600", "Georgia,'Times New Roman',serif"),
    "sans": ("AUSans", "sans400", "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"),
    "sansb": ("AUSansB", "sans600", "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"),
    "mono": ("AUMono", "mono400", "ui-monospace,Menlo,Consolas,monospace"),
}


def font_css(body):
    css = ""
    used = {tok for cl in re.findall(r'class="([^"]+)"', body) for tok in cl.split()}
    for cls, (fam, file, fallback) in FACES.items():
        if cls not in used:
            continue
        b64 = base64.b64encode((HERE / "fonts" / f"{file}.woff2").read_bytes()).decode()
        css += f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
        css += f".{cls}{{font-family:'{fam}',{fallback};font-variant-numeric:lining-nums}}"
    return css


def tw(s, size, face="sans400", spacing=0.0):
    m = METRICS[face]
    return sum(m.get(c, 0.6) for c in s) * size + spacing * len(s)


ANIM_CSS = """
.f{animation:fu .9s cubic-bezier(.2,.7,.2,1) both}
@keyframes fu{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
.pulse{animation:pl 2.2s ease-in-out infinite}
@keyframes pl{0%,100%{opacity:1}50%{opacity:.35}}
.blink{animation:bl 1.1s steps(1) infinite}
@keyframes bl{50%{opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def t(s):
    return escape(s)


def defs(extra=""):
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{BG1}"/><stop offset=".55" stop-color="{BG2}"/><stop offset="1" stop-color="{BG3}"/>
</linearGradient>
<radialGradient id="glowA" cx=".12" cy=".05" r=".7">
  <stop offset="0" stop-color="{GOLD}" stop-opacity=".16"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="glowB" cx=".95" cy="1" r=".7">
  <stop offset="0" stop-color="{COPPER}" stop-opacity=".14"/><stop offset="1" stop-color="{COPPER}" stop-opacity="0"/>
</radialGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{CHAMPAGNE}" stop-opacity=".55"/>
  <stop offset=".5" stop-color="{GOLD}" stop-opacity=".12"/>
  <stop offset="1" stop-color="{COPPER}" stop-opacity=".5"/>
</linearGradient>
<linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="520" y2="0" spreadMethod="reflect">
  <stop offset="0" stop-color="{CHAMPAGNE}"/><stop offset=".45" stop-color="{GOLD}"/>
  <stop offset=".8" stop-color="{COPPER}"/><stop offset="1" stop-color="{CHAMPAGNE}"/>
  <animateTransform attributeName="gradientTransform" type="translate" values="0 0;520 0;0 0" dur="12s" repeatCount="indefinite"/>
</linearGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
  <circle cx="1" cy="1" r="1" fill="#ffffff" opacity=".045"/>
</pattern>
{extra}
</defs>"""


def frame(w, h, rx=22):
    r = f'x="1" y="1" width="{w-2}" height="{h-2}" rx="{rx}"'
    return (f'<rect {r} fill="url(#bg)"/><rect {r} fill="url(#dots)"/><rect {r} fill="url(#glowA)"/>'
            f'<rect {r} fill="url(#glowB)"/><rect {r} fill="none" stroke="url(#edge)" stroke-width="1.2"/>')


def svg(name, w, h, title, body, extra_defs="", css=""):
    doc = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{t(title)}">
<title>{t(title)}</title>
<style>{font_css(body)}{ANIM_CSS}{css}</style>
{defs(extra_defs)}
{frame(w, h, min(22, h // 2))}
{body}
</svg>
"""
    (OUT / name).write_text(doc, encoding="utf-8")
    print(f"wrote assets/{name} ({len(doc)//1024} KB)")


def collab_pill(x, y, d=0.0, anchor_center=False):
    label = "open to collabs"
    w = 34 + tw(label, 12, "mono400")
    if anchor_center:
        x = x - w / 2
    return (f'<g class="f" {delay(d)}>'
            f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="28" rx="14" fill="{EMERALD}" fill-opacity=".07" stroke="{EMERALD}" stroke-opacity=".4"/>'
            f'<circle cx="{x+17:.0f}" cy="{y+14}" r="3.5" fill="{EMERALD}" class="pulse"/>'
            f'<text x="{x+28:.0f}" y="{y+18.5}" class="mono" font-size="12" fill="{EMERALD}">{label}</text></g>')


def delay(d):
    return f'style="animation-delay:{d:.2f}s"'


def section_label(x, y, text, d=0.0):
    return f'<text x="{x}" y="{y}" class="mono f" {delay(d)} font-size="13" fill="{GOLD}">// {t(text)}</text>'


def icon(slug, x, y, size, color=None):
    """Simple Icons path (24x24 grid) placed with top-left at x,y."""
    ic = ICONS[slug]
    c = color or readable(ic["hex"])
    return f'<path transform="translate({x},{y}) scale({size/24:.4f})" d="{ic["d"]}" fill="{c}"/>'


def readable(hex_):
    r, g, b = (int(hex_[i:i+2], 16) for i in (1, 3, 5))
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    return IVORY if lum < 0.28 else hex_


def smil_delay(attr, frm, to, begin, dur, extra=""):
    """SMIL animation that starts at 0s and uses keyTimes for the delay."""
    total = begin + dur
    k = begin / total
    return (f'<animate attributeName="{attr}" values="{frm};{frm};{to}" keyTimes="0;{k:.3f};1" '
            f'dur="{total:.2f}s" begin="0s" fill="freeze" {extra}/>')


PORTRAIT = base64.b64encode((HERE / "portrait-cutout.png").read_bytes()).decode()
PORTRAIT_W, PORTRAIT_H = 492, 520          # size of portrait-cutout.png
FACE_X, FACE_Y = 0.54, 0.335               # face centre as a fraction of the cutout
JAVA_ORANGE = "#E76F00"
TAU = 6.283185307179586


def portrait(x, y, h, mask_id, cls=""):
    """Background-free portrait, bottom edge faded out by a mask."""
    w = h * PORTRAIT_W / PORTRAIT_H
    href = f"data:image/png;base64,{PORTRAIT}"
    return (f'<mask id="{mask_id}" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w:.0f}" height="{h}">'
            f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" fill="url(#{mask_id}g)"/></mask>'
            f'<linearGradient id="{mask_id}g" x1="0" y1="0" x2="0" y2="1"><stop offset=".72" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<g mask="url(#{mask_id})"><image class="{cls}" x="{x}" y="{y}" width="{w:.0f}" height="{h}" '
            f'href="{href}" xlink:href="{href}"/></g>'), w


# ================================================================ HERO
def hero():
    W, H = 1000, 460
    greet = "Hi there, I'm"
    gw = tw(greet, 16, "mono400")
    n = len(greet)
    start, step = 0.3, 0.08
    total = start + n * step + 0.01
    vals = ["0"] + [f"{tw(greet[:i], 16, 'mono400') + 2:.1f}" for i in range(n + 1)]
    keys = ["0"] + [f"{(start + i*step)/total:.3f}" for i in range(n + 1)]
    typed = (f'<clipPath id="typed"><rect x="78" y="100" height="44" width="{gw+4:.0f}">'
             f'<animate attributeName="width" values="{";".join(vals)}" keyTimes="{";".join(keys)}" '
             f'dur="{total:.2f}s" begin="0s" fill="freeze" calcMode="discrete"/></rect></clipPath>')
    cursor_x = 80 + gw + 4

    roles = ["Java · Spring Boot · Kafka", "PostgreSQL · Redis · AWS", "GenAI · LLM integration"]
    role_svg = "".join(
        f'<text x="82" y="318" class="mono role{" r0" if i == 0 else ""}" style="animation-delay:{1.2 + i*3}s" '
        f'font-size="17" fill="{CHAMPAGNE}">{t(r)}</text>' for i, r in enumerate(roles))
    reveal = (f'<clipPath id="rise"><rect x="60" y="140" width="520" height="150">'
              + smil_delay("y", 290, 140, 0.5, 0.9, 'calcMode="spline" keySplines="0 0 1 1;.2 .7 .2 1"')
              + '</rect></clipPath>')

    pin = f'<path d="M0,-6 a5,5 0 0 1 5,5 c0,4 -5,9 -5,9 s-5,-5 -5,-9 a5,5 0 0 1 5,-5z" fill="none" stroke="{GOLD}" stroke-width="1.3"/><circle cx="0" cy="-1" r="1.6" fill="{GOLD}"/>'
    bldg = f'<rect x="-5" y="-7" width="10" height="14" rx="1" fill="none" stroke="{GOLD}" stroke-width="1.3"/><path d="M-2,-4h1M1,-4h1M-2,-1h1M1,-1h1M-2,2h1M1,2h1" stroke="{GOLD}" stroke-width="1.3"/>'
    clock = f'<circle r="6" fill="none" stroke="{GOLD}" stroke-width="1.3"/><path d="M0,-3.5V0l2.5,1.8" fill="none" stroke="{GOLD}" stroke-width="1.3" stroke-linecap="round"/>'

    # ---- tabbed code editor cycling through the stack (x 560..960)
    ex, ey, ew, eh = 560, 40, 400, 380
    A, K, T_, S, P_, C_ = GOLD, COPPER, CHAMPAGNE, EMERALD, IVORY, DIM
    files = [
        ("Listener.java", JAVA_ORANGE, "consumer running", [
            [("@KafkaListener", A), ("(topics = ", P_), ('"orders.v1"', S), (")", P_)],
            [("@CircuitBreaker", A), ("(name = ", P_), ('"billing"', S), (")", P_)],
            [("@Retry", A), ("(name = ", P_), ('"billing"', S), (")", P_)],
            [("public void ", K), ("on", T_), ("(", P_), ("OrderEvent", T_), (" e) {", P_)],
            [("  cache.", P_), ("evict", T_), ("(e.orderId());", P_)],
            [("  billing.", P_), ("sync", T_), ("(e);", P_)],
            [("}", P_)],
        ]),
        ("Orders.java", JAVA_ORANGE, "reactive · non-blocking", [
            [("@RestController", A)],
            [("@RequestMapping", A), ("(", P_), ('"/orders"', S), (")", P_)],
            [("class ", K), ("OrderApi", T_), (" {", P_)],
            [("  @GetMapping", A), ("(", P_), ('"/{id}"', S), (")", P_)],
            [("  Mono", T_), ("<", P_), ("Order", T_), ("> get(", P_), ("@PathVariable", A), (" String id) {", P_)],
            [("    return ", K), ("cache.", P_), ("get", T_), ("(id)", P_)],
            [("        .", P_), ("switchIfEmpty", T_), ("(repo.", P_), ("findById", T_), ("(id))", P_)],
            [("        .", P_), ("timeout", T_), ("(Duration.", P_), ("ofMillis", T_), ("(", P_), ("300", A), ("));", P_)],
            [("  }", P_)],
            [("}", P_)],
        ]),
        ("Summarizer.java", JAVA_ORANGE, "schema validated", [
            [("record ", K), ("Summary", T_), ("(String gist, ", P_), ("Priority", T_), (" p) {}", P_)],
            [],
            [("@Retry", A), ("(name = ", P_), ('"llm"', S), (")", P_)],
            [("Summary ", T_), ("summarize", T_), ("(String doc) {", P_)],
            [("  var ", K), ("raw = llm.", P_), ("chat", T_), ("(PROMPT, doc);", P_)],
            [("  return ", K), ("json.", P_), ("parse", T_), ("(raw, ", P_), ("Summary", T_), (".class);", P_)],
            [("}", P_)],
        ]),
        ("k8s.yaml", "#5A8DF0", "3/3 pods healthy", [
            [("kind: ", T_), ("Deployment", P_)],
            [("metadata:", T_)],
            [("  name: ", T_), ("orders-svc", S)],
            [("spec:", T_)],
            [("  replicas: ", T_), ("3", A)],
            [("  template:", T_)],
            [("    spec:", T_)],
            [("      containers:", T_)],
            [("        - image: ", T_), ("ecr/orders-svc:1.4", S)],
        ]),
    ]
    slot = 4.0
    T_cycle = slot * len(files)
    fs, lh = 12, 23
    title_h, tab_h = 32, 32
    tab_y = ey + title_h
    code_top = tab_y + tab_h + 28
    cx0 = ex + 46
    status_y = ey + eh - 30

    # tabs sized to their labels
    tab_w = [16 + tw(n, 10.5, "mono400") for n, *_ in files]
    gap = (ew - 24 - sum(tab_w)) / (len(files) - 1)
    assert gap >= 0, "tabs too wide"
    tabs, slides, clips = "", "", ""
    tx = ex + 12
    for i, ((name, col, status, code), w) in enumerate(zip(files, tab_w)):
        tabs += (f'<text x="{tx + w/2:.0f}" y="{tab_y + 20}" text-anchor="middle" class="mono" font-size="10.5" fill="{MUTED}">{t(name)}</text>'
                 f'<g class="hs{" h0" if i == 0 else ""}" style="animation-delay:{i*slot}s">'
                 f'<rect x="{tx:.0f}" y="{tab_y + 4}" width="{w:.0f}" height="{tab_h - 4}" rx="6" fill="{GOLD}" fill-opacity=".08"/>'
                 f'<text x="{tx + w/2:.0f}" y="{tab_y + 20}" text-anchor="middle" class="mono" font-size="10.5" fill="{CHAMPAGNE}">{t(name)}</text>'
                 f'<rect x="{tx + 6:.0f}" y="{tab_y + tab_h - 2}" width="{w - 12:.0f}" height="2" rx="1" fill="{col}"/></g>')
        tx += w + gap
        body_ = ""
        for k, parts in enumerate(code):
            y = code_top + k * lh
            body_ += f'<text x="{ex+24}" y="{y}" text-anchor="end" class="mono" font-size="10.5" fill="{C_}">{k+1}</text>'.replace(f'x="{ex+24}"', f'x="{ex+30}"')
            if not parts:
                continue
            width = sum(tw(x_, fs, "mono400") for x_, _ in parts) + 4
            assert cx0 + width < ex + ew - 12, f"{name} line {k+1} too wide"
            s0 = i * slot + .35 + k * .17
            e0 = s0 + .2
            hold = (i + 1) * slot - .1
            kt = [0, s0 / T_cycle, e0 / T_cycle, hold / T_cycle, (hold + .05) / T_cycle, 1]
            clips += (f'<clipPath id="c{i}_{k}"><rect x="{cx0-2}" y="{y-15}" height="21" width="{width:.0f}">'
                      f'<animate attributeName="width" values="0;0;{width:.0f};{width:.0f};0;0" '
                      f'keyTimes="{";".join(f"{v:.4f}" for v in kt)}" dur="{T_cycle}s" begin="0s" repeatCount="indefinite"/></rect></clipPath>')
            x = cx0
            body_ += f'<g clip-path="url(#c{i}_{k})">'
            for txt, c in parts:
                body_ += f'<text x="{x:.1f}" y="{y}" class="mono" font-size="{fs}" fill="{c}" xml:space="preserve">{t(txt)}</text>'
                x += tw(txt, fs, "mono400")
            body_ += '</g>'
        body_ += (f'<text x="{ex+34}" y="{status_y+16}" class="mono" font-size="10.5" fill="{EMERALD}">{t(status)}</text>')
        slides += f'<g class="hs{" h0" if i == 0 else ""}" style="animation-delay:{i*slot}s">{body_}</g>'

    stack_line = "main · UTF-8 · LF"
    editor = f"""
{clips}
<g class="f" {delay(.4)}>
<rect x="{ex}" y="{ey}" width="{ew}" height="{eh}" rx="16" fill="{PANEL}" fill-opacity=".9" stroke="{GOLD}" stroke-opacity=".22"/>
<circle cx="{ex+22}" cy="{ey+17}" r="4.5" fill="{COPPER}" opacity=".8"/><circle cx="{ex+38}" cy="{ey+17}" r="4.5" fill="{GOLD}" opacity=".7"/><circle cx="{ex+54}" cy="{ey+17}" r="4.5" fill="{CHAMPAGNE}" opacity=".5"/>
<text x="{ex + ew/2:.0f}" y="{ey+21}" text-anchor="middle" class="mono" font-size="10.5" fill="{DIM}">~/order-platform</text>
<line x1="{ex}" y1="{tab_y}" x2="{ex+ew}" y2="{tab_y}" stroke="{GOLD}" stroke-opacity=".12"/>
{tabs}
<line x1="{ex}" y1="{tab_y + tab_h}" x2="{ex+ew}" y2="{tab_y + tab_h}" stroke="{GOLD}" stroke-opacity=".12"/>
<line x1="{ex+38}" y1="{tab_y + tab_h}" x2="{ex+38}" y2="{status_y-6}" stroke="{IVORY}" stroke-opacity=".06"/>
<line x1="{ex}" y1="{status_y-6}" x2="{ex+ew}" y2="{status_y-6}" stroke="{GOLD}" stroke-opacity=".15"/>
<circle cx="{ex+24}" cy="{status_y+12}" r="3.5" fill="{EMERALD}" class="pulse"/>
<text x="{ex+ew-18}" y="{status_y+16}" text-anchor="end" class="mono" font-size="10.5" fill="{DIM}">{t(stack_line)}</text>
{slides}
</g>"""
    editor_css = f"""
.hs{{opacity:0;animation:hs {T_cycle}s infinite both}}
.h0{{opacity:1}}
@keyframes hs{{0%{{opacity:0}}1.5%{{opacity:1}}24%{{opacity:1}}25%,100%{{opacity:0}}}}
"""

    body = f"""
{collab_pill(80, 50, .05)}
{typed}
<text x="80" y="132" class="mono" font-size="16" fill="{MUTED}" clip-path="url(#typed)">{t(greet)}</text>
<rect x="{cursor_x:.0f}" y="117" width="2" height="19" fill="{GOLD}" class="blink"/>
{reveal}
<g clip-path="url(#rise)">
  <text x="76" y="205" class="serif" font-size="66" fill="url(#gold)">Avinash</text>
  <text x="76" y="275" class="serif" font-size="66" fill="url(#gold)">Upadhyay</text>
</g>
<text x="64" y="318" class="mono" font-size="17" fill="{GOLD}">&gt;</text>
{role_svg}
<g class="f" {delay(.9)}>
  <text x="80" y="356" class="sans" font-size="15" fill="{IVORY}" fill-opacity=".88">Senior Full Stack Engineer · 7+ years building distributed systems.</text>
  <g transform="translate(88,393)">{pin}</g><text x="102" y="397" class="mono" font-size="12" fill="{MUTED}">New Delhi, India</text>
  <g transform="translate(246,393)">{bldg}</g><text x="260" y="397" class="mono" font-size="12" fill="{MUTED}">TELUS Digital</text>
  <g transform="translate(380,393)">{clock}</g><text x="394" y="397" class="mono" font-size="12" fill="{MUTED}">SDE3 · 7+ yrs</text>
  <text x="80" y="430" class="mono" font-size="11" fill="{DIM}">github.com/sendtoavinash</text>
</g>
{editor}
"""
    css = f"""
.role{{opacity:0;animation:rc 9s infinite both}}
.r0{{opacity:1}}
@keyframes rc{{0%{{opacity:0;transform:translateY(6px)}}4%{{opacity:1;transform:translateY(0)}}30%{{opacity:1;transform:translateY(0)}}34%{{opacity:0;transform:translateY(-6px)}}100%{{opacity:0}}}}
"""
    css += editor_css
    extra = ""
    svg("hero.svg", W, H, "Avinash Upadhyay: Senior Full Stack Engineer. Java, Spring Boot, Kafka, React, Next.js, AWS, GenAI. Open to collabs.",
        body, extra, css)


# ================================================================ PIPELINE
def pipeline():
    W, H = 1000, 460
    sources = [("rest-api", 140), ("salesforce", 205), ("mulesoft", 270)]
    sinks = [("orders-svc", 140), ("billing-svc", 205), ("notify-svc", 270)]
    lanes = [155, 205, 255]
    nodes = ""
    for (name, y), x in [(s, 580) for s in sources] + [(s, 844) for s in sinks]:
        nodes += (f'<rect x="{x}" y="{y-16}" width="96" height="32" rx="8" fill="{BG1}" stroke="{GOLD}" stroke-opacity=".35"/>'
                  f'<text x="{x+48}" y="{y+4}" text-anchor="middle" class="mono" font-size="11" fill="{IVORY}">{name}</text>')
    kafka = (f'<rect x="704" y="112" width="112" height="186" rx="10" fill="{GOLD}" fill-opacity=".06" stroke="{GOLD}" stroke-opacity=".55"/>'
             + icon("apachekafka", 712, 92, 12, GOLD) +
             f'<text x="728" y="102" class="mono" font-size="11" fill="{GOLD}">events.v1</text>')
    paths, packets = "", ""
    for i, ((_, sy), ly, (_, ty)) in enumerate(zip(sources, lanes, sinks)):
        d = f"M676,{sy} C692,{sy} 690,{ly} 704,{ly} L816,{ly} C830,{ly} 828,{ty} 844,{ty}"
        paths += f'<path id="p{i}" d="{d}" fill="none" stroke="{MUTED}" stroke-opacity=".35" stroke-width="1.2"/>'
        for k in range(6):
            paths += f'<rect x="{716 + k*15}" y="{ly-6}" width="11" height="12" rx="2" fill="{GOLD}" fill-opacity="{.10 + k*.06:.2f}"/>'
        paths += f'<text x="712" y="{ly-10}" class="mono" font-size="8" fill="{DIM}">p{i}</text>'
        for j in range(2):
            b = f"{i*0.7 + j*1.6:.1f}s"
            packets += (f'<circle r="3.4" fill="{CHAMPAGNE}" filter="url(#soft)" opacity="0">'
                        f'<animateMotion dur="3.2s" begin="{b}" repeatCount="indefinite"><mpath xlink:href="#p{i}" href="#p{i}"/></animateMotion>'
                        f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.9;1" dur="3.2s" begin="{b}" repeatCount="indefinite"/></circle>')
    stats = ""
    for i, (val, lab) in enumerate([("1M+", "tx / day"), ("~500K", "events / day"), ("−30%", "p95 latency")]):
        cx = 627 + i * 133
        stats += (f'<text x="{cx}" y="374" text-anchor="middle" class="serif" font-size="24" fill="url(#gold)">{val}</text>'
                  f'<text x="{cx}" y="396" text-anchor="middle" class="mono" font-size="10" fill="{MUTED}">{lab}</text>')
    panel = f"""
<g class="f" {delay(.4)}>
<rect x="560" y="40" width="400" height="380" rx="16" fill="{PANEL}" fill-opacity=".85" stroke="{GOLD}" stroke-opacity=".22"/>
<line x1="560" y1="76" x2="960" y2="76" stroke="{GOLD}" stroke-opacity=".15"/>
<circle cx="582" cy="58" r="4.5" fill="{COPPER}" opacity=".8"/><circle cx="598" cy="58" r="4.5" fill="{GOLD}" opacity=".7"/><circle cx="614" cy="58" r="4.5" fill="{CHAMPAGNE}" opacity=".5"/>
<text x="760" y="62" text-anchor="middle" class="mono" font-size="11" fill="{MUTED}">event-pipeline.yaml</text>
<circle cx="902" cy="58" r="3.5" fill="{EMERALD}" class="pulse"/>
<text x="912" y="62" class="mono" font-size="10" fill="{EMERALD}">LIVE</text>
{kafka}{paths}{nodes}{packets}
<line x1="580" y1="332" x2="940" y2="332" stroke="{GOLD}" stroke-opacity=".15"/>
{stats}
</g>"""
    para = ["Salesforce, Mulesoft and REST traffic lands on Kafka,",
            "keyed for strict ordering, then fans out to Spring Boot",
            "consumers backed by PostgreSQL and Redis."]
    bullets = ["Avro + Schema Registry for safe schema evolution",
               "Resilience4j circuit breakers, retries and time limiters",
               "Micrometer, Prometheus and Zipkin for tracing"]
    left = section_label(48, 64, "how my systems move")
    left += (f'<g class="f" {delay(.15)}><text x="48" y="122" class="serif" font-size="36" fill="url(#gold)">Events in,</text>'
             f'<text x="48" y="166" class="serif" font-size="36" fill="url(#gold)">decisions out.</text></g>')
    left += f'<g class="f" {delay(.3)}>'
    for k, ln in enumerate(para):
        assert tw(ln, 14.5) < 500, ln
        left += f'<text x="48" y="{212 + k*22}" class="sans" font-size="14.5" fill="{MUTED}">{t(ln)}</text>'
    left += '</g>'
    for k, b in enumerate(bullets):
        y = 310 + k * 34
        left += (f'<g class="f" {delay(.45 + k*.12)}><path d="M52,{y-5} l5,-5 l5,5 l-5,5z" fill="{GOLD}"/>'
                 f'<text x="72" y="{y}" class="sans" font-size="14" fill="{IVORY}" fill-opacity=".9">{t(b)}</text></g>')
    soft = '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    svg("pipeline.svg", W, H, "How my systems move: Salesforce, Mulesoft and REST traffic flows through Kafka to Spring Boot consumers. 1M+ tx/day, ~500K events/day, 30% lower p95 latency.",
        left + panel, soft)


# ================================================================ ABOUT + BEYOND THE SPRINT
def about():
    W, H = 1000, 560
    items = [
        ("Distributed backends", ["Java & Spring Boot microservices for telecom,", "gov-tech and enterprise clients."], "M-7,-5h14v4h-14zM-7,1h14v4h-14z"),
        ("Event-driven systems", ["Kafka pipelines with Avro & Schema Registry,", "strict ordering and safe schema evolution."], "M-7,0h4l2,-5l3,10l2,-5h3"),
        ("Full stack & GenAI", ["React / Next.js dashboards and LLM services", "with schema-validated outputs."], "M-6,-4l-3,4l3,4M6,-4l3,4l-3,4M2,-6l-4,12"),
    ]
    left = section_label(48, 60, "what i do")
    for i, (title, lines, ic) in enumerate(items):
        y = 108 + i * 80
        left += f'<g class="f" {delay(.2 + i*.15)}>'
        left += f'<circle cx="70" cy="{y}" r="20" fill="{GOLD}" fill-opacity=".08" stroke="{GOLD}" stroke-opacity=".45"/>'
        left += f'<g transform="translate(70,{y})"><path d="{ic}" fill="none" stroke="{CHAMPAGNE}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></g>'
        left += f'<text x="106" y="{y-6}" class="serif" font-size="19" fill="{IVORY}">{t(title)}</text>'
        for k, ln in enumerate(lines):
            left += f'<text x="106" y="{y+16+k*19}" class="sans" font-size="13.5" fill="{MUTED}">{t(ln)}</text>'
        left += '</g>'
    metrics = [("1M+", "daily transactions"), ("~500K", "Kafka events / day"),
               ("−30%", "p95 API latency"), ("−30%", "DB & API load")]
    left += section_label(48, 350, "impact in production", .5)
    for i, (num, lab) in enumerate(metrics):
        cx, cy = 48 + (i % 2) * 214, 368 + (i // 2) * 92
        d = .6 + i * .12
        pts = [6, 10, 8, 16, 14, 22, 20, 28, 26, 34]
        spark = " ".join(f"{cx+120+k*7.5:.0f},{cy+44-p*.6:.0f}" for k, p in enumerate(pts))
        left += f"""<g class="f" {delay(d)}>
<rect x="{cx}" y="{cy}" width="200" height="80" rx="12" fill="{PANEL}" fill-opacity=".7" stroke="{GOLD}" stroke-opacity=".2"/>
<text x="{cx+16}" y="{cy+38}" class="serif" font-size="27" fill="url(#gold)">{num}</text>
<text x="{cx+16}" y="{cy+62}" class="sans" font-size="12" fill="{MUTED}">{t(lab)}</text>
<polyline points="{spark}" fill="none" stroke="{GOLD}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="120">
  {smil_delay("stroke-dashoffset", 120, 0, d + .4, 1.4)}</polyline></g>"""

    # ---- beyond the sprint carousel (x 530..952)
    wx, wy, ww, wh = 530, 96, 422, 236
    cyc = 12
    right = section_label(530, 60, "beyond the sprint", .2)
    seg_w = (ww - 16) / 3
    for i in range(3):
        sx = wx + i * (seg_w + 8)
        right += (f'<rect x="{sx:.0f}" y="76" width="{seg_w:.0f}" height="3" rx="1.5" fill="{IVORY}" fill-opacity=".12"/>'
                  f'<rect x="{sx:.0f}" y="76" width="{seg_w:.0f}" height="3" rx="1.5" fill="{GOLD}" class="seg" '
                  f'style="transform-origin:{sx:.0f}px 77px;animation-delay:{i*4}s"/>')
    right += f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="14" fill="{BG3}" fill-opacity=".9" stroke="{GOLD}" stroke-opacity=".2"/>'

    def mono(x, y, s, c=IVORY, size=12):
        return f'<text x="{x}" y="{y}" class="mono" font-size="{size}" fill="{c}" xml:space="preserve">{t(s)}</text>'

    # slide 1: GenAI
    check = lambda x, y: f'<path d="M{x},{y} l4,4 l8,-9" fill="none" stroke="{EMERALD}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    s1 = (f'<rect x="{wx+20}" y="{wy+22}" width="176" height="34" rx="17" fill="{PANEL}" stroke="{GOLD}" stroke-opacity=".3"/>'
          + mono(wx+36, wy+43, "summarize(ticket)", CHAMPAGNE, 11.5)
          + f'<path d="M{wx+200},{wy+39} h14 m-5,-4 l5,4 l-5,4" fill="none" stroke="{MUTED}" stroke-width="1.3"/>'
          + f'<rect x="{wx+220}" y="{wy+22}" width="74" height="34" rx="10" fill="{GOLD}" fill-opacity=".1" stroke="{GOLD}" stroke-opacity=".6"/>'
          + icon("langchain", wx+230, wy+30, 18, GOLD) + mono(wx+254, wy+43, "LLM", GOLD, 11.5)
          + f'<path d="M{wx+298},{wy+39} h14 m-5,-4 l5,4 l-5,4" fill="none" stroke="{MUTED}" stroke-width="1.3"/>'
          + f'<rect x="{wx+318}" y="{wy+22}" width="84" height="34" rx="10" fill="{EMERALD}" fill-opacity=".08" stroke="{EMERALD}" stroke-opacity=".5"/>'
          + check(wx+330, wy+39) + mono(wx+350, wy+43, "schema", EMERALD, 11.5)
          + f'<rect x="{wx+20}" y="{wy+74}" width="{ww-40}" height="140" rx="10" fill="{PANEL}" stroke="{IVORY}" stroke-opacity=".06"/>')
    json_lines = [[("{", MUTED)],
                  [("  \"summary\": ", CHAMPAGNE), ("\"Billing sync failed after retry\",", EMERALD)],
                  [("  \"priority\": ", CHAMPAGNE), ("\"P2\",", EMERALD)],
                  [("  \"owner\": ", CHAMPAGNE), ("\"billing-svc\"", EMERALD)],
                  [("}", MUTED)]]
    for k, parts in enumerate(json_lines):
        x = wx + 36
        for txt, c in parts:
            s1 += mono(x, wy + 100 + k * 22, txt, c, 12)
            x += tw(txt, 12, "mono400")
    s1 += f'<rect x="{wx+50}" y="{wy+90+4*22}" width="7" height="14" fill="{GOLD}" class="blink"/>'

    # slide 2: system design
    def box(x, y, label, hi=False):
        return (f'<rect x="{x}" y="{y}" width="84" height="32" rx="8" fill="{GOLD if hi else PANEL}" fill-opacity="{.12 if hi else 1}" stroke="{GOLD}" stroke-opacity="{.7 if hi else .3}"/>'
                + f'<text x="{x+42}" y="{y+20}" text-anchor="middle" class="mono" font-size="10.5" fill="{GOLD if hi else IVORY}">{label}</text>')
    cols = [wx + 22, wx + 120, wx + 218, wx + 316]
    r1, r2 = wy + 46, wy + 136
    s2 = ""
    for a, b in zip(cols, cols[1:]):
        s2 += f'<path d="M{a+84},{r1+16} H{b}" stroke="{GOLD}" stroke-opacity=".6" stroke-dasharray="4 4" class="flow"/>'
    for c in cols[1:]:
        s2 += f'<path d="M{c+42},{r1+32} V{r2}" stroke="{GOLD}" stroke-opacity=".6" stroke-dasharray="4 4" class="flow"/>'
    for c, lab in zip(cols, ["client", "gateway", "kafka", "orders-svc"]):
        s2 += box(c, r1, lab, lab == "kafka")
    for c, lab in zip(cols[1:], ["redis", "dlq", "postgres"]):
        s2 += box(c, r2, lab)
    s2 += mono(wx + 22, wy + 212, "docs/telus-kafka-hld.md", DIM, 10.5)

    # slide 3: Spring Boot basics
    s3 = (f'<circle cx="{wx+22}" cy="{wy+20}" r="4" fill="{COPPER}" opacity=".8"/><circle cx="{wx+36}" cy="{wy+20}" r="4" fill="{GOLD}" opacity=".7"/>'
          f'<circle cx="{wx+50}" cy="{wy+20}" r="4" fill="{CHAMPAGNE}" opacity=".5"/>'
          + mono(wx + ww/2 - 52, wy + 24, "Application.java", MUTED, 10.5)
          + f'<line x1="{wx}" y1="{wy+38}" x2="{wx+ww}" y2="{wy+38}" stroke="{GOLD}" stroke-opacity=".12"/>')
    code = [[("@SpringBootApplication", GOLD)],
            [("public class ", COPPER), ("Application {", IVORY)],
            [("  public static void ", COPPER), ("main(String[] args) {", IVORY)],
            [("    SpringApplication.", IVORY), ("run", CHAMPAGNE), ("(Application.class, args);", IVORY)],
            [("  }", IVORY)], [("}", IVORY)]]
    for k, parts in enumerate(code):
        x = wx + 46
        s3 += mono(wx + 18, wy + 66 + k * 24, str(k + 1), DIM, 11)
        for txt, c in parts:
            s3 += mono(x, wy + 66 + k * 24, txt, c, 11.5)
            x += tw(txt, 11.5, "mono400")
        assert x < wx + ww - 10, f"code line too wide: {x}"

    slides = [(s1, "GenAI experiments", "ai-agent-template · llm-summarizer"),
              (s2, "System design writing", "HLD / LLD notes in system-design-archive"),
              (s3, "Spring Boot for beginners", "spring-boot-demo · designPatterns")]
    for i, (content, title, sub) in enumerate(slides):
        right += (f'<g class="slide{" s0" if i == 0 else ""}" style="animation-delay:{i*4}s">{content}'
                  f'<text x="{wx}" y="{wy+wh+32}" class="serif" font-size="19" fill="{IVORY}">{t(title)}</text>'
                  f'<text x="{wx}" y="{wy+wh+54}" class="mono" font-size="11" fill="{MUTED}">{t(sub)}</text></g>')

    rings = [("build", "M-5,-4l-3,4l3,4M5,-4l3,4l-3,4", .72), ("learn", "M-7,-5h5a2,2 0 0 1 2,2v9a2,2 0 0 0 -2,-2h-5zM7,-5h-5a2,2 0 0 0 -2,2v9a2,2 0 0 1 2,-2h5z", .55),
             ("share", "M-6,4a8,8 0 0 1 0,-8M6,4a8,8 0 0 0 0,-8M-2,1a3,3 0 0 1 0,-2M2,1a3,3 0 0 0 0,-2", .85)]
    circ = TAU * 26
    for i, (lab, ic, frac) in enumerate(rings):
        cx, cy = 600 + i * 141, 448
        right += f"""<g class="f" {delay(.8 + i*.12)}>
<circle cx="{cx}" cy="{cy}" r="26" fill="none" stroke="{IVORY}" stroke-opacity=".08" stroke-width="5"/>
<circle cx="{cx}" cy="{cy}" r="26" fill="none" stroke="{[GOLD, CHAMPAGNE, COPPER][i]}" stroke-width="5" stroke-linecap="round"
  stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ*(1-frac):.1f}" transform="rotate(-90 {cx} {cy})" class="ring{i}"/>
<g transform="translate({cx},{cy})"><path d="{ic}" fill="none" stroke="{IVORY}" stroke-opacity=".85" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></g>
<text x="{cx}" y="{cy+48}" text-anchor="middle" class="mono" font-size="11" fill="{MUTED}">{lab}</text></g>"""
    right += f'<text x="530" y="536" class="mono" font-size="10" fill="{DIM}">daily rings</text>'

    ring_css = "".join(
        f".ring{i}{{animation:rg{i} 6s ease-in-out infinite both}}"
        f"@keyframes rg{i}{{0%{{stroke-dashoffset:{circ:.1f}}}55%,100%{{stroke-dashoffset:{circ*(1-f):.1f}}}}}"
        for i, (_, _, f) in enumerate(rings))
    css = f"""
.slide{{opacity:0;animation:sl {cyc}s infinite both}}
.s0{{opacity:1}}
@keyframes sl{{0%{{opacity:0;transform:translateX(14px)}}3%{{opacity:1;transform:translateX(0)}}31%{{opacity:1;transform:translateX(0)}}34%{{opacity:0;transform:translateX(-14px)}}100%{{opacity:0}}}}
.seg{{transform:scaleX(1);animation:sg {cyc}s linear infinite both}}
@keyframes sg{{0%{{transform:scaleX(0)}}33.3%{{transform:scaleX(1)}}34%,100%{{transform:scaleX(0)}}}}
.flow{{animation:fl 1.2s linear infinite}}
@keyframes fl{{to{{stroke-dashoffset:-16}}}}
{ring_css}
"""
    body = f'<line x1="500" y1="40" x2="500" y2="520" stroke="{GOLD}" stroke-opacity=".14"/>' + left + right
    svg("about.svg", W, H, "What I do: distributed backends, event-driven systems, full stack and GenAI. Impact: 1M+ daily transactions, ~500K events/day, 30% lower p95 latency and DB load. Beyond the sprint: GenAI experiments, system design writing, Spring Boot for beginners.",
        body, css=css)


# ================================================================ STACK (orbit + grouped chips)
ORBITS = [  # rx, ry, tilt (deg), period (s), tile radius, icons
    (150, 58, -10, 16, 19, ["openjdk", "springboot", "apachekafka"]),
    (275, 96, 7, 26, 17, ["react", "postgresql", "redis", "docker", "typescript"]),
    (405, 134, -4, 38, 16, ["kubernetes", "python", "nextdotjs", "grafana", "prometheus", "mongodb", "claude", "langchain"]),
]
ICON_COLOR = {"openjdk": JAVA_ORANGE, "postgresql": "#6B8CEB", "kubernetes": "#5A8DF0"}


def orbit_points(cx, cy, rx, ry, tilt, phi0, n=48):
    import math
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    pts = []
    for k in range(n + 1):
        phi = phi0 + TAU * k / n
        x, y = rx * math.cos(phi), ry * math.sin(phi)
        pts.append((cx + x * ct - y * st, cy + x * st + y * ct, math.sin(phi)))
    return pts


def stack():
    import math
    W, OH = 1000, 470
    cx, cy = 500, 272
    body = section_label(48, 60, "tech stack")
    body += f'<text x="48" y="96" class="serif f" {delay(.1)} font-size="26" fill="{IVORY}">Tools I reach for</text>'
    body += f'<text x="952" y="60" text-anchor="end" class="mono" font-size="11" fill="{DIM}">java-first · cloud-native · event-driven</text>'
    # orbit rings
    for rx, ry, tilt, *_ in ORBITS:
        pts = orbit_points(cx, cy, rx, ry, tilt, 0, 96)
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts) + "Z"
        body += f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-opacity=".2" stroke-dasharray="2 6"/>'
    # core
    body += f"""
<circle cx="{cx}" cy="{cy}" r="78" fill="url(#coreglow)"/>
<circle cx="{cx}" cy="{cy}" r="58" fill="none" stroke="{GOLD}" stroke-opacity=".35" class="halo"/>
<circle cx="{cx}" cy="{cy}" r="44" fill="url(#core)"/>
<circle cx="{cx}" cy="{cy}" r="44" fill="none" stroke="{CHAMPAGNE}" stroke-opacity=".8"/>
<text x="{cx}" y="{cy+10}" text-anchor="middle" class="serif" font-size="30" fill="{BG1}">AU</text>"""
    # icons riding the orbits, scaled and dimmed when on the far side
    n_samples = 48
    for rx, ry, tilt, period, r, slugs in ORBITS:
        for j, slug in enumerate(slugs):
            phi0 = math.pi * 0.9 + TAU * j / len(slugs)
            pts = orbit_points(cx, cy, rx, ry, tilt, phi0, n_samples)
            x0, y0, _ = pts[0]
            d = "M" + " L".join(f"{x - x0:.1f},{y - y0:.1f}" for x, y, _ in pts)
            seg = [math.dist(pts[k][:2], pts[k + 1][:2]) for k in range(n_samples)]
            total = sum(seg)
            acc, kp = 0.0, ["0"]
            for s_ in seg:
                acc += s_
                kp.append(f"{min(acc / total, 1):.4f}")
            kt = ";".join(f"{k / n_samples:.4f}" for k in range(n_samples + 1))
            scale = ";".join(f"{0.8 + 0.22 * z:.3f}" for _, _, z in pts)
            opac = ";".join(f"{0.5 + 0.5 * (z + 1) / 2:.3f}" for _, _, z in pts)
            s0 = 0.8 + 0.22 * pts[0][2]
            body += f"""<g transform="translate({x0:.1f},{y0:.1f})">
<animateMotion dur="{period}s" repeatCount="indefinite" path="{d}" keyPoints="{";".join(kp)}" keyTimes="{kt}" calcMode="linear"/>
<g transform="scale({s0:.3f})">
<animateTransform attributeName="transform" type="scale" values="{scale}" keyTimes="{kt}" dur="{period}s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="{opac}" keyTimes="{kt}" dur="{period}s" repeatCount="indefinite"/>
<circle r="{r}" fill="{PANEL}" stroke="{GOLD}" stroke-opacity=".45"/>
{icon(slug, -9, -9, 18, ICON_COLOR.get(slug))}
</g></g>"""
    extra = f"""
<radialGradient id="core" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="{CHAMPAGNE}"/><stop offset=".6" stop-color="{GOLD}"/><stop offset="1" stop-color="{COPPER}"/></radialGradient>
<radialGradient id="coreglow"><stop offset="0" stop-color="{GOLD}" stop-opacity=".35"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>"""
    grid, gh = chip_grid(OH)
    css = f"""
.halo{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:hl 3.2s ease-out infinite}}
@keyframes hl{{0%{{transform:scale(.8);opacity:.9}}100%{{transform:scale(1.45);opacity:0}}}}
.gl{{stroke-opacity:.28;animation:gl 8s ease-in-out infinite both}}
@keyframes gl{{0%,100%{{stroke-opacity:.28}}4%{{stroke-opacity:.95}}12%{{stroke-opacity:.28}}}}
"""
    divider = f'<line x1="48" y1="{OH}" x2="952" y2="{OH}" stroke="{GOLD}" stroke-opacity=".14"/>'
    svg("stack.svg", W, OH + gh, "Tech stack orbiting an AU core: Java, Spring Boot, Kafka, React, PostgreSQL, Redis, Docker, TypeScript, Kubernetes, Python, Next.js, Grafana, Prometheus, MongoDB, Claude, LangChain; plus grouped skills.",
        body + divider + grid, extra, css)


def chip_grid(top_y):
    rows = [  # (label, [(name, icon slug or None, colour override)])
        ("languages", [("Java", "openjdk", JAVA_ORANGE), ("Python", "python", None), ("TypeScript", "typescript", None), ("JavaScript", "javascript", None)]),
        ("backend", [("Spring Boot 3", "springboot", None), ("Spring WebFlux", "spring", None), ("Spring Security", "springsecurity", None), ("Microservices", None, GOLD), ("Flowable BPMN", None, "#1E88E5")]),
        ("frontend", [("React", "react", None), ("Next.js", "nextdotjs", None), ("Tailwind CSS", "tailwindcss", None), ("HTML5", "html5", None), ("CSS3", "css", "#8E6CD8")]),
        ("streaming", [("Apache Kafka", "apachekafka", None), ("Avro", "apacheavro", "#4A90C8"), ("Schema Registry", None, GOLD), ("Resilience4j", None, "#4CAF50")]),
        ("data", [("PostgreSQL", "postgresql", "#6B8CEB"), ("MySQL", "mysql", "#5B93C8"), ("MongoDB", "mongodb", None), ("Redis", "redis", None), ("Elasticsearch", "elasticsearch", "#FEC514")]),
        ("cloud & devops", [("AWS · EKS · EC2 · S3 · RDS", None, "#FF9900"), ("Docker", "docker", None), ("Kubernetes", "kubernetes", "#5A8DF0"), ("Jenkins", "jenkins", None)]),
        ("observability", [("Prometheus", "prometheus", None), ("Grafana", "grafana", None), ("Splunk", "splunk", None), ("OpenTelemetry", "opentelemetry", None), ("Zipkin", None, "#FE7139")]),
        ("ai & tooling", [("LangChain4j", "langchain", None), ("LLM integration", None, EMERALD), ("Claude", "claude", None), ("Cursor", "cursor", None), ("Amazon Kiro", None, "#9B6BFF")]),
    ]
    row_h, top = 48, top_y + 76
    body = section_label(48, top_y + 44, "grouped skills", .2)
    n, total_chips = 0, sum(len(c) for _, c in rows)
    for r, (label, chips) in enumerate(rows):
        y = top + r * row_h
        body += f'<g class="f" {delay(.3 + r*.08)}>'
        body += f'<text x="48" y="{y+18}" class="mono" font-size="12" fill="{MUTED}">{t(label)}</text>'
        if r < len(rows) - 1:
            body += f'<line x1="48" y1="{y+38}" x2="952" y2="{y+38}" stroke="{GOLD}" stroke-opacity=".07"/>'
        x = 210
        for name, slug, color in chips:
            w = 46 + tw(name, 13)
            glow_delay = 1.5 + n * (8 / total_chips)
            body += (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="28" rx="14" fill="{PANEL}"/>'
                     f'<rect x="{x}" y="{y}" width="{w:.0f}" height="28" rx="14" fill="none" stroke="{GOLD}" class="gl" style="animation-delay:{glow_delay:.2f}s"/>')
            body += icon(slug, x + 11, y + 7, 14, color) if slug else f'<circle cx="{x+18}" cy="{y+14}" r="4" fill="{color}"/>'
            body += f'<text x="{x+32}" y="{y+18.5}" class="sans" font-size="13" fill="{IVORY}">{t(name)}</text>'
            x += w + 10
            n += 1
        assert x < 962, f"row {label} too wide: {x}"
        body += '</g>'
    return body, 76 + len(rows) * row_h + 20


# ================================================================ ID BADGE + DASHBOARD
CAREER = [  # company, years, label  (update the TELUS figure as time passes)
    ("TELUS Digital", 2.2, "2.2 yrs · now"),
    ("Ernst & Young", 2.0, "2.0 yrs"),
    ("Velocis Systems", 1.4, "1.4 yrs"),
    ("Optus Infotech", 1.6, "1.6 yrs"),
]


def id_dashboard():
    W, H = 1000, 560
    px, dy = 200, 70
    rnd = random.Random(7)
    bars, bx = "", 0
    while bx < 150:
        bw = rnd.choice([1, 1, 2, 3])
        bars += f'<rect x="{px-75+bx}" y="{372+dy}" width="{bw}" height="22" fill="{IVORY}" opacity=".75"/>'
        bx += bw + rnd.choice([1, 2, 2, 3])
    strap_text = " · ".join(["SENDTOAVINASH"] * 4)
    href = f"data:image/jpeg;base64,{AVATAR}"
    Y = lambda v: v + dy
    badge = f"""
<g class="drop"><g class="swing">
  <path d="M{px-14},-10 L{px-14},{Y(96)} L{px+14},{Y(96)} L{px+14},-10z" fill="url(#strap)"/>
  <text transform="translate({px+4},2) rotate(90)" class="mono" font-size="8" fill="{BG1}" letter-spacing="1.5">{strap_text}</text>
  <rect x="{px-12}" y="{Y(92)}" width="24" height="16" rx="3" fill="url(#metal)"/>
  <rect x="{px-5}" y="{Y(104)}" width="10" height="16" rx="2" fill="none" stroke="url(#metal)" stroke-width="2.5"/>
  <rect x="{px-110}" y="{Y(116)}" width="220" height="296" rx="16" fill="{PANEL}" stroke="url(#edge)" stroke-width="1.4"/>
  <rect x="{px-110}" y="{Y(116)}" width="220" height="296" rx="16" fill="url(#dots)"/>
  <rect x="{px-22}" y="{Y(128)}" width="44" height="7" rx="3.5" fill="{BG3}" stroke="{GOLD}" stroke-opacity=".3"/>
  <text x="{px-90}" y="{Y(160)}" class="mono" font-size="9" fill="{GOLD}" letter-spacing="1.2">ENGINEER ID</text>
  <text x="{px+90}" y="{Y(160)}" text-anchor="end" class="mono" font-size="9" fill="{DIM}">SINCE 2019</text>
  <clipPath id="ph"><circle cx="{px}" cy="{Y(222)}" r="46"/></clipPath>
  <image x="{px-46}" y="{Y(176)}" width="92" height="92" clip-path="url(#ph)" href="{href}" xlink:href="{href}" preserveAspectRatio="xMidYMid slice"/>
  <circle cx="{px}" cy="{Y(222)}" r="51" fill="none" stroke="{GOLD}" stroke-opacity=".3" stroke-width="1.5"/>
  <circle cx="{px}" cy="{Y(222)}" r="51" fill="none" stroke="{CHAMPAGNE}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="40 281">
    <animateTransform attributeName="transform" type="rotate" values="0 {px} {Y(222)};360 {px} {Y(222)}" dur="4s" repeatCount="indefinite"/></circle>
  <text x="{px}" y="{Y(300)}" text-anchor="middle" class="serif" font-size="21" fill="{IVORY}">Avinash Upadhyay</text>
  <text x="{px}" y="{Y(320)}" text-anchor="middle" class="mono" font-size="9.5" fill="{GOLD}" letter-spacing="1">SENIOR FULL STACK ENGINEER</text>
  <text x="{px}" y="{Y(338)}" text-anchor="middle" class="mono" font-size="10" fill="{MUTED}">@sendtoavinash</text>
  <rect x="{px+46}" y="{Y(368)}" width="30" height="24" rx="4" fill="url(#chip)"/>
  <path d="M{px+46},{Y(376)}h30M{px+46},{Y(384)}h30M{px+56},{Y(368)}v24M{px+66},{Y(368)}v24" stroke="{BG1}" stroke-opacity=".35" stroke-width=".8"/>
  {bars}
  <clipPath id="cardclip"><rect x="{px-110}" y="{Y(116)}" width="220" height="296" rx="16"/></clipPath>
  <g clip-path="url(#cardclip)"><rect x="{px-260}" y="{Y(100)}" width="90" height="330" fill="url(#foil)" transform="skewX(-18)">
    <animate attributeName="x" values="{px-260};{px-260};{px+300}" keyTimes="0;.6;1" dur="5s" begin="0s" repeatCount="indefinite"/></rect></g>
</g></g>"""

    kpis = [(7, "+", "years building"), (4, "", "companies"), (6, "", "featured repos"), (2, "", "national platforms")]
    dash = section_label(400, 60, "dashboard", .3)
    for i, (num, suf, lab) in enumerate(kpis):
        x = 400 + i * 139
        d = .5 + i * .12
        lh = 40
        digits = "".join(f'<text x="{x+18}" y="{120 + k*lh}" class="serif" font-size="34" fill="url(#gold)">{k}{suf}</text>' for k in range(num + 1))
        dash += f"""<g class="f" {delay(d)}>
<rect x="{x}" y="80" width="131" height="104" rx="14" fill="{PANEL}" fill-opacity=".75" stroke="{GOLD}" stroke-opacity=".2"/>
<clipPath id="od{i}"><rect x="{x}" y="88" width="128" height="42"/></clipPath>
<g clip-path="url(#od{i})"><g transform="translate(0,{-num*lh})">
  <animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 {-num*lh}" keyTimes="0;{(d+.2)/(d+1.6):.3f};1" dur="{d+1.6:.2f}s" begin="0s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1"/>
  {digits}</g></g>
<text x="{x+18}" y="160" class="sans" font-size="12.5" fill="{MUTED}">{t(lab)}</text>
</g>"""

    # years at each company
    bx0, bx1 = 420, 620
    mx = max(y for _, y, _ in CAREER)
    dash += f"""<g class="f" {delay(.9)}>
<rect x="400" y="204" width="300" height="320" rx="14" fill="{PANEL}" fill-opacity=".75" stroke="{GOLD}" stroke-opacity=".2"/>
<text x="420" y="238" class="sansb" font-size="14" fill="{IVORY}">Years at each company</text>
<text x="420" y="256" class="mono" font-size="10" fill="{DIM}">career timeline · 2019 → now</text>"""
    for i, (comp, yrs, lab) in enumerate(CAREER):
        y = 296 + i * 56
        w = (bx1 - bx0) * yrs / mx
        d = 1.2 + i * .15
        dash += (f'<text x="{bx0}" y="{y}" class="mono" font-size="11.5" fill="{IVORY}">{t(comp)}</text>'
                 f'<text x="680" y="{y}" text-anchor="end" class="mono" font-size="11" fill="{CHAMPAGNE if i == 0 else MUTED}">{lab}</text>'
                 f'<rect x="{bx0}" y="{y+10}" width="{bx1-bx0+60}" height="8" rx="4" fill="{IVORY}" fill-opacity=".07"/>'
                 f'<rect x="{bx0}" y="{y+10}" width="{w:.0f}" height="8" rx="4" fill="url(#bar)">'
                 + smil_delay("width", 0, f"{w:.0f}", d, 1.1, 'calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1"') + '</rect>')
    dash += "</g>"

    # now panel
    now = [("building", ["Kafka + Spring Boot", "integrations at TELUS"], "M-5,-4l-3,4l3,4M5,-4l3,4l-3,4"),
           ("exploring", ["AI agents with", "LangChain4j"], "M0,-7l2,5l5,2l-5,2l-2,5l-2,-5l-5,-2l5,-2z"),
           ("writing", ["HLD / LLD docs in", "system-design-archive"], "M-6,6l2,-6l8,-8l4,4l-8,8zM-4,0l4,4")]
    dash += f"""<g class="f" {delay(1.1)}>
<rect x="716" y="204" width="232" height="320" rx="14" fill="{PANEL}" fill-opacity=".75" stroke="{GOLD}" stroke-opacity=".2"/>
<circle cx="740" cy="234" r="3.5" fill="{EMERALD}" class="pulse"/>
<text x="752" y="238" class="mono" font-size="12" fill="{IVORY}">now</text>"""
    for i, (k, lines, ic) in enumerate(now):
        y = 276 + i * 82
        dash += (f'<rect x="732" y="{y}" width="34" height="34" rx="9" fill="{GOLD}" fill-opacity=".08" stroke="{GOLD}" stroke-opacity=".35"/>'
                 f'<g transform="translate(749,{y+17})"><path d="{ic}" fill="none" stroke="{CHAMPAGNE}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></g>'
                 f'<text x="778" y="{y+10}" class="mono" font-size="10.5" fill="{GOLD}">{k}</text>')
        for j, ln in enumerate(lines):
            assert tw(ln, 13) < 160, ln
            dash += f'<text x="778" y="{y+28+j*17}" class="sans" font-size="13" fill="{IVORY}" fill-opacity=".88">{t(ln)}</text>'
    dash += "</g>"

    extra = f"""
<linearGradient id="strap" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{COPPER}"/><stop offset=".5" stop-color="{GOLD}"/><stop offset="1" stop-color="{COPPER}"/></linearGradient>
<linearGradient id="metal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F1EA"/><stop offset=".5" stop-color="#9AA0AC"/><stop offset="1" stop-color="#D8DCE3"/></linearGradient>
<linearGradient id="chip" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CHAMPAGNE}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>
<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{COPPER}"/><stop offset="1" stop-color="{CHAMPAGNE}"/></linearGradient>
<linearGradient id="foil" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset=".35" stop-color="{CHAMPAGNE}" stop-opacity=".10"/>
  <stop offset=".5" stop-color="#A7F3D0" stop-opacity=".16"/><stop offset=".65" stop-color="#C4B5FD" stop-opacity=".10"/>
  <stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>"""
    css = f"""
.drop{{transform-box:view-box;animation:dr 1s cubic-bezier(.3,1.4,.5,1) both}}
@keyframes dr{{from{{transform:translateY(-560px)}}to{{transform:translateY(0)}}}}
.swing{{transform-box:view-box;transform-origin:{px}px 0px;animation:sw 3.2s ease-out .9s both,sy 6s ease-in-out 4.1s infinite}}
@keyframes sw{{0%{{transform:rotate(9deg)}}20%{{transform:rotate(-6deg)}}40%{{transform:rotate(3.5deg)}}60%{{transform:rotate(-2deg)}}80%{{transform:rotate(1deg)}}100%{{transform:rotate(0deg)}}}}
@keyframes sy{{0%,100%{{transform:rotate(0deg)}}25%{{transform:rotate(1.2deg)}}75%{{transform:rotate(-1.2deg)}}}}
"""
    svg("id-dashboard.svg", W, H, "Engineer ID badge for Avinash Upadhyay with a dashboard: 7+ years, 4 companies, 6 featured repos, 2 national platforms; years at each company; now building Kafka + Spring Boot integrations at TELUS Digital.",
        f'<line x1="372" y1="40" x2="372" y2="520" stroke="{GOLD}" stroke-opacity=".12"/>' + badge + dash, extra, css)


# ================================================================ CONNECT
def connect():
    W, H = 1000, 400
    img, pw = portrait(46, 62, 338, "cm")
    sparkle = lambda x, y, s, d: (f'<path d="M{x},{y-s} Q{x},{y} {x+s},{y} Q{x},{y} {x},{y+s} Q{x},{y} {x-s},{y} Q{x},{y} {x},{y-s}z" '
                                  f'fill="{CHAMPAGNE}" class="tw" style="animation-delay:{d}s;transform-origin:{x}px {y}px"/>')
    left = f"""
<ellipse cx="{46 + pw/2:.0f}" cy="250" rx="190" ry="170" fill="url(#halo)"/>
<g class="f">{img}</g>
<g class="bob"><rect x="300" y="70" width="86" height="32" rx="16" fill="{GOLD}" fill-opacity=".14" stroke="{GOLD}" stroke-opacity=".6"/>
<path d="M314,101 l-8,12 l18,-11z" fill="{GOLD}" fill-opacity=".14" stroke="{GOLD}" stroke-opacity=".6" stroke-linejoin="round"/>
<text x="343" y="91" text-anchor="middle" class="mono" font-size="12.5" fill="{CHAMPAGNE}">say hi!</text></g>
{sparkle(70, 90, 7, 0)}{sparkle(392, 160, 5, .8)}{sparkle(40, 250, 4, 1.6)}{sparkle(410, 300, 6, 2.2)}"""
    right = section_label(450, 104, "let's connect", .2)
    right += (f'<g class="f" {delay(.35)}><text x="450" y="162" class="serif" font-size="40" fill="{IVORY}">Let’s build something</text>'
              f'<text x="450" y="212" class="serif" font-size="40" fill="url(#gold)">reliable.</text></g>')
    right += (f'<g class="f" {delay(.5)}><text x="450" y="254" class="sans" font-size="15" fill="{MUTED}">Happy to talk distributed systems, Kafka, Spring Boot and GenAI.</text>'
              + icon("gmail", 450, 274, 15, GOLD)
              + f'<text x="474" y="286" class="mono" font-size="13" fill="{CHAMPAGNE}">sendtoavinash@outlook.com</text></g>')
    right += collab_pill(450, 312, .7)
    right += f'<text x="{450 + 34 + tw("open to collabs", 12, "mono400") + 16:.0f}" y="330" class="mono f" {delay(.8)} font-size="11" fill="{DIM}">based in New Delhi, India</text>'
    css = """
.bob{animation:bb 3s ease-in-out infinite}
@keyframes bb{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
.tw{transform-box:view-box;animation:tw 2.8s ease-in-out infinite both}
@keyframes tw{0%,100%{opacity:.2;transform:scale(.6)}50%{opacity:1;transform:scale(1)}}
"""
    extra = f'<radialGradient id="halo"><stop offset="0" stop-color="{GOLD}" stop-opacity=".2"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
    svg("connect.svg", W, H, "Let's build something reliable. Email sendtoavinash@outlook.com. Open to collabs. Based in New Delhi, India.",
        left + right, extra, css)


ICON_IN = (f'<rect x="-11" y="-11" width="22" height="22" rx="4" fill="none" stroke="{GOLD}" stroke-width="1.7"/>'
           f'<path d="M-5.5,-1v7M-5.5,-5v.1M-1,6v-7M-1,2c0,-3.5 6.5,-4 6.5,0v4" fill="none" stroke="{GOLD}" stroke-width="1.9" stroke-linecap="round"/>')


def link_card(name, label, handle, slug=None, custom=None):
    W, H = 490, 96
    ic = icon(slug, 38, 36, 24, GOLD) if slug else f'<g transform="translate(50,48)">{custom}</g>'
    body = (f'<rect x="24" y="22" width="52" height="52" rx="14" fill="{GOLD}" fill-opacity=".08" stroke="{GOLD}" stroke-opacity=".35"/>'
            + ic + f'<text x="96" y="44" class="sansb" font-size="16" fill="{IVORY}">{t(label)}</text>'
            f'<text x="96" y="66" class="mono" font-size="12" fill="{MUTED}">{t(handle)}</text>'
            f'<path d="M444,48 h16 m-6,-6 l6,6 l-6,6" fill="none" stroke="{GOLD}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="nudge"/>')
    css = ".nudge{animation:ng 2.4s ease-in-out infinite}@keyframes ng{0%,100%{transform:translateX(0)}50%{transform:translateX(4px)}}"
    svg(f"link-{name}.svg", W, H, f"{label}: {handle}", body, css=css)


# ================================================================ EXPERIENCE
def experience():
    jobs = [
        ("SEP 2024 — PRESENT", "Senior Software Engineer · SDE3", "TELUS Digital · Noida",
         ["Spring Boot microservices integrating Salesforce, Mulesoft", "and OIS at 1M+ tx/day; Kafka + Avro at ~500K events/day."], True),
        ("SEP 2022 — AUG 2024", "Software Engineer · SDE2", "Ernst & Young LLP · Gurugram",
         ["PARIVESH 2.0 national clearance platform: Flowable BPMN", "workflows, 500+ proposals/day, ~20% faster approvals."], False),
        ("APR 2021 — AUG 2022", "Software Engineer · SDE2", "Velocis Systems · New Delhi",
         ["VAHAN 4.0 legacy-to-microservices migration using the", "Strangler Fig pattern, zero downtime, 10K+ daily users."], False),
        ("SEP 2019 — MAR 2021", "Software Engineer", "Optus Infotech · Hyderabad",
         ["Production REST APIs on Spring Boot and PostgreSQL,", "React features end to end, JUnit / Mockito test suites."], False),
    ]
    W, gap, top = 1000, 96, 118
    H = top + gap * (len(jobs) - 1) + 70
    y_end = top + gap * (len(jobs) - 1) + 8
    body = section_label(48, 60, "experience")
    body += f'<text x="952" y="60" text-anchor="end" class="mono" font-size="11" fill="{DIM}">7+ years · 4 companies</text>'
    line_len = y_end - (top - 8)
    body += (f'<line x1="72" y1="{top-8}" x2="72" y2="{y_end}" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1.5" stroke-dasharray="{line_len}">'
             + smil_delay("stroke-dashoffset", line_len, 0, .1, 1.4) + '</line>')
    for i, (date, role, comp, hl, current) in enumerate(jobs):
        y = top + i * gap
        node = (f'<circle cx="72" cy="{y}" r="11" fill="none" stroke="{EMERALD}" stroke-opacity=".5" class="pulse"/>'
                f'<circle cx="72" cy="{y}" r="5" fill="{EMERALD}"/>') if current else \
               f'<circle cx="72" cy="{y}" r="5" fill="{BG1}" stroke="{GOLD}" stroke-width="1.5"/>'
        body += f"""<g class="f" {delay(.15 + i*.15)}>{node}
<text x="104" y="{y-14}" class="mono" font-size="11" fill="{GOLD}" letter-spacing=".6">{t(date)}</text>
<text x="104" y="{y+10}" class="serif" font-size="20" fill="{IVORY}">{t(role)}</text>
<text x="104" y="{y+32}" class="sans" font-size="13.5" fill="{CHAMPAGNE}" fill-opacity=".8">{t(comp)}</text>
<text x="548" y="{y+2}" class="sans" font-size="13.5" fill="{MUTED}">{t(hl[0])}</text>
<text x="548" y="{y+22}" class="sans" font-size="13.5" fill="{MUTED}">{t(hl[1])}</text>
</g>"""
    svg("experience.svg", W, H, "Experience: TELUS Digital (2024–present), Ernst & Young (2022–2024), Velocis Systems (2021–2022), Optus Infotech (2019–2021).", body)


# ================================================================ SECTION TITLES
def title(name, label, sub):
    W, H = 1000, 84
    body = (f'<text x="48" y="38" class="mono f" font-size="13" fill="{GOLD}">// {t(label)}</text>'
            f'<text x="48" y="62" class="sans f" {delay(.15)} font-size="14" fill="{MUTED}">{t(sub)}</text>')
    svg(name, W, H, f"{label}: {sub}", body)


# ================================================================ PROJECT CARDS
def project(slug, lines, tags, lang, lang_color):
    W, H = 490, 200
    body = f"""<g class="f">
<path d="M40,46 l8,-8 l8,8 l-8,8z" fill="none" stroke="{GOLD}" stroke-width="1.5"/>
<text x="66" y="51" class="mono" font-size="15.5" fill="{IVORY}">{t(slug)}</text>
<path d="M446,40 l8,-8 M447,32 h7 v7" fill="none" stroke="{MUTED}" stroke-width="1.4" stroke-linecap="round"/>
</g><g class="f" {delay(.15)}>"""
    for k, ln in enumerate(lines):
        assert tw(ln, 14) < W - 70, f"{slug}: line too long: {ln}"
        body += f'<text x="40" y="{86 + k*21}" class="sans" font-size="14" fill="{MUTED}">{t(ln)}</text>'
    body += f'</g><g class="f" {delay(.3)}>'
    x = 40
    for tag in tags:
        w = 22 + tw(tag, 11.5, "mono400")
        body += (f'<rect x="{x}" y="144" width="{w:.0f}" height="24" rx="12" fill="{GOLD}" fill-opacity=".08" stroke="{GOLD}" stroke-opacity=".3"/>'
                 f'<text x="{x + w/2:.0f}" y="160" text-anchor="middle" class="mono" font-size="11.5" fill="{CHAMPAGNE}">{t(tag)}</text>')
        x += w + 8
    body += (f'<circle cx="{W-100}" cy="156" r="5" fill="{lang_color}"/>'
             f'<text x="{W-88}" y="160" class="mono" font-size="12" fill="{MUTED}">{t(lang)}</text></g>')
    svg(f"project-{slug}.svg", W, H, f"{slug}: {' '.join(lines)}", body)


PROJECTS = [
    ("llm-summarizer", ["Spring Boot service integrating LLMs for summarization,", "with strict JSON-schema validation and retries for", "hallucinated outputs."], ["Spring Boot", "LLM", "JSON Schema"]),
    ("ai-agent-template", ["Production-ready AI agent template built on", "LangChain4j and Spring Boot."], ["LangChain4j", "Agents", "Spring Boot"]),
    ("kafka-event-pipeline", ["High-throughput Kafka pipeline for 500K+ events/day", "with Avro, Schema Registry, ordering guarantees and", "dead-letter handling."], ["Kafka", "Avro", "Schema Registry"]),
    ("sb3x-microservice-template", ["Spring Boot 3.x starter with WebFlux, Resilience4j,", "OpenTelemetry, Docker and CI/CD to AWS."], ["WebFlux", "Resilience4j", "AWS"]),
    ("petcare-streams", ["Microservices ecosystem with Salesforce integration,", "Redis caching and OAuth2 security."], ["Salesforce", "Redis", "OAuth2"]),
    ("system-design-archive", ["HLD and LLD documents: Kafka ingestion, national", "workflow orchestration, legacy-to-microservice", "migration strategy."], ["HLD", "LLD", "Architecture"]),
]


# ================================================================ MAIN
if __name__ == "__main__":
    hero()
    about()
    stack()
    pipeline()
    id_dashboard()
    experience()
    title("title-projects.svg", "selected work", "Reference implementations of the patterns I run in production. Click a card to open the repo.")
    title("title-activity.svg", "contribution city", "My GitHub activity as a 3D skyline, refreshed daily by a GitHub Action.")
    for slug, lines, tags in PROJECTS:
        lang = ("Markdown", "#E8E3D3") if slug == "system-design-archive" else ("Java", JAVA_ORANGE)
        project(slug, lines, tags, *lang)
    connect()
    link_card("email", "Email", "sendtoavinash@outlook.com", "gmail")
    link_card("linkedin", "LinkedIn", "linkedin.com/in/sendtoavinash", custom=ICON_IN)
    link_card("github", "GitHub", "github.com/sendtoavinash", "github")
    link_card("x", "X / Twitter", "x.com/wanderlustengr", "x")
