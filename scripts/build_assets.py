#!/usr/bin/env python3
"""Builds the profile README's SVGs, each in a light and a dark version.

hero-decode-{light,dark}.svg  name, one line, and a made-up ticket that is
                              typed in while its triage and a cited answer
                              resolve out of noise; one ticket goes to a person.
timeline-{light,dark}.svg     the January to June 2027 build plan.

hero_field and hero_sphere are earlier designs, kept but not built.

Plain SVG + SMIL (no scripts), so GitHub renders it. Martian Mono (SIL OFL,
scripts/fonts/OFL.txt) is subset to the characters used and embedded.

Needs: pip install fonttools brotli
Run:   python3 scripts/build_assets.py
"""
import base64, io, math, random
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT_SRC = Path(__file__).resolve().parent / "fonts" / "MartianMono-latin.woff2"
FAMILY = "'Martian Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
ADV = 0.65  # Martian Mono advance width, in em

THEMES = {
    "dark": dict(ink="#e6edf3", muted="#8b949e", faint="#3d444d", accent="#7cc4d8"),
    "light": dict(ink="#1f2328", muted="#59636e", faint="#c5ced8", accent="#0b6e8a"),
}


def kt(v):
    return f"{max(0.0, min(1.0, v)):.4f}"


def on_off(intervals, T):
    pts = {0.0: "0"}
    for a, b in intervals:
        pts[round(a / T, 4)] = "1"
        pts[round(b / T, 4)] = "0"
    ks = sorted(pts)
    return (f'<animate attributeName="opacity" calcMode="discrete" dur="{T}s" repeatCount="indefinite" '
            f'values="{";".join(pts[k] for k in ks)}" keyTimes="{";".join(kt(k) for k in ks)}"/>')


def font_face(text):
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    f = TTFont(FONT_SRC)
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(set(text))))
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'Martian Mono';font-weight:100 800;"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")


def svg(w, h, body, label, used_text):
    style = f"<style>{font_face(used_text)}text{{font-family:{FAMILY}}}</style>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{style}{body}</svg>\n')


class Text:
    """Collects every string drawn, so the font subset covers exactly them."""
    def __init__(self):
        self.used = []

    def __call__(self, x, y, s, size, fill, weight=400, anchor="start", extra=""):
        self.used.append(s)
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}"'
                f'{a} xml:space="preserve" {extra}>{escape(s)}</text>')


# ---------------------------------------------------------------- hero
def hero_field(theme):
    c = THEMES[theme]
    T = Text()
    W, H = 840, 292
    T_LOOP = 18.0
    out = []

    # left column: name and statement
    out.append(T(0, 78, "Pranav Bijapur", 34, c["ink"], 500, extra='letter-spacing="-0.6"'))
    out.append(T(0, 128, "Building retrieval systems that cite", 16, c["ink"]))
    out.append(T(0, 152, "their source, or say they don't know.", 16, c["ink"]))
    out.append(T(0, 214, "Melbourne. Building in public", 12, c["muted"]))
    out.append(T(0, 232, "from January 2027.", 12, c["muted"]))

    # right column: ASCII embedding space
    fs, cw, rh = 12, 12 * ADV, 16
    cols, rows = 46, 14
    fx, fy = W - cols * cw, 40
    px = lambda col: fx + col * cw
    py = lambda row: fy + row * rh

    rnd = random.Random(7)
    clusters = [((9, 4.0), 1.6, 26), ((26, 3.5), 1.9, 30), ((17, 10.0), 1.7, 26), ((37, 10.0), 1.3, 14)]
    pts = set()
    for (cx, cy), sd, n in clusters:
        while n:
            col, row = round(rnd.gauss(cx, sd * 1.6)), round(rnd.gauss(cy, sd * 0.7))
            if 0 <= col < cols and 0 <= row < rows and (col, row) not in pts:
                pts.add((col, row)); n -= 1
    for _ in range(18):
        pts.add((rnd.randrange(cols), rnd.randrange(rows)))
    empty = (41, 1)  # top-right corner is kept clear for the query that has no answer
    pts = {p for p in pts if math.dist((px(p[0]), py(p[1])), (px(empty[0]), py(empty[1]))) > 70}
    pts = sorted(pts)

    for col, row in pts:
        out.append(T(px(col), py(row), "·", fs, c["muted"]))

    queries = [
        ((13, 6), "vpn drops after update", "answer", "kb-0007 vpn reconnect, score 0.84", True),
        (empty, "printer is making a noise", "no answer", "best match 0.21, below the cutoff", False),
    ]
    slot = T_LOOP / len(queries)
    cap_y = H - 8
    for n, ((qc, qr), qtext, verdict, detail, ok) in enumerate(queries):
        o = n * slot
        end = o + slot - 0.5
        qx, qy = px(qc) + cw / 2, py(qr) - fs * 0.35
        # rings, drawn with full stops on the character grid
        for k, r in enumerate((26, 48, 70)):
            cells = []
            for col in range(cols):
                for row in range(rows):
                    d = math.dist((px(col) + cw / 2, py(row) - fs * 0.35), (qx, qy))
                    if abs(d - r) < 4.5:
                        cells.append(T(px(col), py(row), ".", fs, c["accent"]))
            t0 = o + 1.0 + k * 0.28
            out.append(f'<g opacity="0">{on_off([(t0, t0 + 0.45)], T_LOOP)}{"".join(cells)}</g>')
        # nearest five chunks
        near = sorted(pts, key=lambda p: math.dist((px(p[0]) + cw / 2, py(p[1]) - fs * 0.35), (qx, qy)))[:5]
        lines, dots = [], []
        for col, row in near:
            x2, y2 = px(col) + cw / 2, py(row) - fs * 0.35
            L = math.dist((qx, qy), (x2, y2))
            a, b = (o + 2.1) / T_LOOP, (o + 2.6) / T_LOOP
            lines.append(
                f'<line x1="{qx:.1f}" y1="{qy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c["accent"]}" '
                f'stroke-width="0.8" stroke-opacity="{0.75 if ok else 0.35}" stroke-dasharray="{L:.1f}" '
                f'stroke-dashoffset="{L:.1f}"><animate attributeName="stroke-dashoffset" dur="{T_LOOP}s" '
                f'repeatCount="indefinite" values="{L:.1f};{L:.1f};0;0" keyTimes="0;{kt(a)};{kt(b)};1"/></line>')
            dots.append(T(px(col), py(row), "•", fs, c["ink"] if ok else c["muted"]))
        out.append(f'<g opacity="0">{on_off([(o + 2.1, end)], T_LOOP)}{"".join(lines)}</g>')
        out.append(f'<g opacity="0">{on_off([(o + 2.6, end)], T_LOOP)}{"".join(dots)}</g>')
        out.append(f'<g opacity="0">{on_off([(o + 0.5, end)], T_LOOP)}'
                   f'{T(px(qc), py(qr), "+", fs, c["accent"], 600)}</g>')
        # caption: the query, then the verdict
        out.append(f'<g opacity="0">{on_off([(o + 0.5, o + 3.1)], T_LOOP)}'
                   f'{T(fx, cap_y, "query", 11, c["muted"])}{T(fx + 11 * ADV * 11, cap_y, qtext, 11, c["ink"])}</g>')
        out.append(f'<g opacity="0">{on_off([(o + 3.1, end)], T_LOOP)}'
                   f'{T(fx, cap_y, verdict, 11, c["accent"] if ok else c["muted"])}'
                   f'{T(fx + 11 * ADV * 11, cap_y, detail, 11, c["ink"])}</g>')

    label = ("Pranav Bijapur. Building retrieval systems that cite their source, or say they don't know. "
             "Melbourne, building in public from January 2027. Beside it, an "
             "animated field of knowledge base chunks: a query finds its five nearest chunks and is "
             "answered with a cited article, and a second query finds nothing close and gets no answer. "
             "Scores are illustrative.")
    return svg(W, H, "".join(out), label, "".join(T.used))


# ---------------------------------------------------------------- decode
def hero_decode(theme):
    """A ticket comes in as typed; its triage resolves out of noise, left to right."""
    c = THEMES[theme]
    T = Text()
    W, H = 840, 292
    out = [T(0, 62, "Pranav Bijapur", 34, c["ink"], 500, extra='letter-spacing="-0.6"'),
           T(0, 100, "Turning service desk knowledge into answers that cite their source.", 15, c["muted"])]
    cases = [
        ("outlook crashes when i open the shared mailbox",
         ["email, priority 3", "kb-0021 reset the shared mailbox cache"], True),
        ("vpn drops every few minutes since the update",
         ["network, priority 2", "kb-0007 reinstall the vpn profile"], True),
        ("the third floor smells like burning",
         ["no match in the knowledge base", "sent to a person, no answer given"], False),
    ]
    fs = 14
    cw = fs * ADV
    lx = 0
    vx = 12 * cw
    rows = (178, 208, 232)
    slot = 7.0
    TL = slot * len(cases)
    noise = ".:-=+*/\\|#%0123456789abcdef"
    rnd = random.Random(3)
    out.append(f'<line x1="0" y1="140" x2="{W}" y2="140" stroke="{c["faint"]}"/>')
    labels = [("ticket", rows[0]), ("triage", rows[1]), ("answer", rows[2])]
    for lab, y in labels:
        out.append(T(lx, y, lab, 12, c["muted"]))
    for n, (ticket, (tri, ans), ok) in enumerate(cases):
        o = n * slot
        end = o + slot - 0.4
        # typed ticket
        per = 0.035
        for k in range(1, len(ticket) + 1):
            a = o + 0.3 + k * per
            b = o + 0.3 + (k + 1) * per if k < len(ticket) else end
            out.append(f'<g opacity="0">{on_off([(a, b)], TL)}{T(vx, rows[0], ticket[:k], fs, c["ink"])}</g>')
        # resolving lines
        for li, (txt, y, t0) in enumerate(((tri, rows[1], o + 2.4), (ans, rows[2], o + 3.3))):
            frames = 12
            step = 0.07
            for f in range(frames + 1):
                fixed = round(len(txt) * f / frames)
                tail = "".join(" " if ch == " " else rnd.choice(noise) for ch in txt[fixed:])
                a = t0 + f * step
                b = a + step if f < frames else end
                if f < frames:
                    out.append(f'<g opacity="0">{on_off([(a, b)], TL)}'
                               f'{T(vx, y, txt[:fixed], fs, c["ink"])}'
                               f'{T(vx + fixed * cw, y, tail, fs, c["faint"])}</g>')
                else:
                    col = c["ink"] if (ok or li == 0) else c["muted"]
                    if li == 1 and ok:
                        out.append(f'<g opacity="0">{on_off([(a, b)], TL)}'
                                   f'{T(vx, y, txt[:7], fs, c["accent"], 500)}{T(vx + 7 * cw, y, txt[7:], fs, c["ink"])}</g>')
                    else:
                        out.append(f'<g opacity="0">{on_off([(a, b)], TL)}{T(vx, y, txt, fs, col)}</g>')
    # cursor after ticket line, steady blink
    out.append(f'<rect x="{vx - 14:.1f}" y="{rows[0] - 11}" width="2" height="13" fill="{c["accent"]}">'
               '<animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" '
               'dur="1.2s" repeatCount="indefinite"/></rect>')
    out.append(T(0, H - 8, "Melbourne. Building in public from January 2027. Tickets and articles are made up.",
                 11, c["muted"]))
    label = ("Pranav Bijapur. Turning service desk knowledge into answers that cite their source. Animated: "
             "made-up tickets are typed in, and a triage and a cited knowledge base answer resolve out of "
             "noise; a ticket with no match is passed to a person instead of answered.")
    return svg(W, H, "".join(out), label, "".join(T.used) + noise)


# ---------------------------------------------------------------- sphere
def hero_sphere(theme):
    """A slowly turning sphere of points, drawn in characters by depth."""
    c = THEMES[theme]
    T = Text()
    W, H = 840, 292
    out = [T(0, 92, "Pranav Bijapur", 34, c["ink"], 500, extra='letter-spacing="-0.6"'),
           T(0, 142, "Every point is a paragraph from a", 16, c["ink"]),
           T(0, 166, "knowledge base article. I'm building", 16, c["ink"]),
           T(0, 190, "the system that finds the right one.", 16, c["ink"]),
           T(0, 246, "Melbourne. Building in public from January 2027.", 12, c["muted"])]
    cols, rows = 44, 17
    fs = 12
    cw, rh = fs * ADV, 15
    fx, fy = W - cols * cw, 22
    n = 300
    golden = math.pi * (3 - math.sqrt(5))
    base = []
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        th = golden * i
        base.append((r * math.cos(th), y, r * math.sin(th)))
    ramp = " .·:+*"
    frames, TL = 40, 16.0
    tilt = 0.35
    for f in range(frames):
        ang = 2 * math.pi * f / frames
        grid = [[(" ", -9.0)] * cols for _ in range(rows)]
        for x, y, z in base:
            x1, z1 = x * math.cos(ang) + z * math.sin(ang), -x * math.sin(ang) + z * math.cos(ang)
            y2, z2 = y * math.cos(tilt) - z1 * math.sin(tilt), y * math.sin(tilt) + z1 * math.cos(tilt)
            col = round((x1 + 1) / 2 * (cols - 1))
            row = round((1 - (y2 + 1) / 2) * (rows - 1))
            if z2 > grid[row][col][1]:
                lvl = 1 + int((z2 + 1) / 2 * (len(ramp) - 2) + 0.5)
                grid[row][col] = (ramp[min(lvl, len(ramp) - 1)], z2)
        lines = []
        for r_ in range(rows):
            line = "".join(ch for ch, _ in grid[r_]).rstrip()
            if line.strip():
                lines.append(T(fx, fy + r_ * rh, line, fs, c["muted"]))
        a = f * TL / frames
        out.append(f'<g opacity="0">{on_off([(a, a + TL / frames)], TL)}{"".join(lines)}</g>')
    label = ("Pranav Bijapur. Every point is a paragraph from a knowledge base article; I'm building the "
             "system that finds the right one. Beside it, a sphere of points drawn in characters turns slowly.")
    return svg(W, H, "".join(out), label, "".join(T.used) + ramp)


# ---------------------------------------------------------------- timeline
def timeline(theme):
    c = THEMES[theme]
    T = Text()
    W, H = 840, 112
    d0, d1 = date(2026, 12, 28), date(2027, 6, 30)
    span = (d1 - d0).days
    x = lambda d: 6 + (W - 12) * (d - d0).days / span
    ly = 66
    out = [f'<line x1="{x(d0):.1f}" y1="{ly}" x2="{W - 6}" y2="{ly}" stroke="{c["faint"]}" stroke-width="1"/>']
    for m, name in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun"], start=1):
        xm = x(date(2027, m, 1))
        out.append(f'<line x1="{xm:.1f}" y1="{ly - 4}" x2="{xm:.1f}" y2="{ly + 4}" stroke="{c["faint"]}"/>')
        out.append(T(xm, ly + 24, name, 11, c["muted"], anchor="middle"))
    milestones = [
        (date(2027, 1, 17), "v0 live", 0),
        (date(2027, 2, 7), "hybrid search", 1),
        (date(2027, 3, 7), "interview-ready", 0),
        (date(2027, 4, 4), "skills timeline", 1),
        (date(2027, 6, 27), "six-month review", 0),
    ]
    for d, label, rowi in milestones:
        xm = x(d)
        ty = 22 if rowi == 0 else 42
        anchor = "end" if xm > W - 140 else "start"
        tx = xm
        out.append(f'<line x1="{xm:.1f}" y1="{ty + 5}" x2="{xm:.1f}" y2="{ly}" stroke="{c["faint"]}"/>')
        out.append(f'<circle cx="{xm:.1f}" cy="{ly}" r="3" fill="none" stroke="{c["muted"]}" stroke-width="1.2"/>')
        out.append(T(tx, ty, label, 12, c["ink"], anchor=anchor))
    xn = x(d0)
    out.append(f'<circle cx="{xn:.1f}" cy="{ly}" r="4" fill="{c["accent"]}"/>')
    out.append(T(xn - 4, 42, "now", 12, c["accent"]))
    label = ("Build plan, January to June 2027: v0 live 17 January, hybrid search and reranking by 7 "
             "February, interview-ready case study by 7 March, skills timeline by 4 April, six-month "
             "review 27 June. Today is at the start of the line.")
    return svg(W, H, "".join(out), label, "".join(T.used))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for theme in THEMES:
        for name, fn in (("hero-decode", hero_decode), ("timeline", timeline)):
            p = OUT / f"{name}-{theme}.svg"
            p.write_text(fn(theme), encoding="utf-8")
            print("wrote", p, p.stat().st_size, "bytes")
