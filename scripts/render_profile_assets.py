#!/usr/bin/env python3
"""Render the profile README charts and project catalogue.

Reads data/profile.json (aggregated stats), data/projects.json (the
anonymised project catalogue) and data/beyond.json (work outside GitHub).
Every chart is written twice (assets/<name>-light.svg and -dark.svg) so the
README can swap them with <picture> to follow the viewer's GitHub theme, and
the generated sections are rewritten between their <!-- NAME:START/END -->
markers in README.md.
Only the Python standard library is used.

    python3 scripts/render_profile_assets.py
"""
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "profile.json").read_text())
C = DATA["counts"]
BEYOND = json.loads((ROOT / "data" / "beyond.json").read_text())
CV = json.loads((ROOT / "data" / "cv.json").read_text())
OUT = ROOT / "assets"

THEMES = {
    "light": {
        "bg": "#ffffff", "border": "#d1d9e0", "text": "#1f2328", "muted": "#59636e",
        "grid": "#eaeef2", "track": "#f6f8fa", "s1": "#E11D2E", "s2": "#7C3AED",
        "soft": "#fde8ea", "soft2": "#ede9fe", "edu": "#6e7781",
    },
    "dark": {
        "bg": "#0d1117", "border": "#3d444d", "text": "#e6edf3", "muted": "#9198a1",
        "grid": "#21262d", "track": "#151b23", "s1": "#F2545B", "s2": "#9B7BF0",
        "soft": "#2a1215", "soft2": "#221a3d", "edu": "#768390",
    },
}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"
W = 860


def fmt(n):
    return f"{n:,}"


def svg(height, body, t, title, width=None):
    w = width or W
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{height}" '
        f'viewBox="0 0 {w} {height}" role="img" aria-label="{escape(title)}">\n'
        f"<title>{escape(title)}</title>\n"
        f"<style>text{{font-family:{SANS};fill:{t['text']}}}"
        f".m{{fill:{t['muted']}}}.n{{font-family:{MONO}}}"
        f"</style>\n"
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{height-1}" rx="12" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>\n{body}</svg>\n'
    )


def heading(t, title, subtitle):
    return (
        f'<text x="28" y="40" font-size="17" font-weight="700">{escape(title)}</text>\n'
        f'<text x="28" y="62" font-size="12.5" class="m">{escape(subtitle)}</text>\n'
    )


# --------------------------------------------------------------------- shapes
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def compact(v):
    if v >= 1000:
        s = f"{v / 1000:.1f}".rstrip("0").rstrip(".")
        return f"{s}K"
    return f"{int(v)}"


def bar_path(x, y, w, h, r=4):
    """Horizontal bar: square at the baseline, 4px rounded data-end."""
    r = max(0.0, min(r, h / 2, w / 2))
    return (f"M{x:.1f} {y:.1f}H{x + w - r:.1f}A{r:.1f} {r:.1f} 0 0 1 {x + w:.1f} {y + r:.1f}"
            f"V{y + h - r:.1f}A{r:.1f} {r:.1f} 0 0 1 {x + w - r:.1f} {y + h:.1f}H{x:.1f}Z")


def mono_segments(pts):
    """Monotone cubic (Fritsch-Carlson) through pts, as bezier segments; never overshoots."""
    n = len(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            k = 3 / math.sqrt(s)
            m[i], m[i + 1] = k * a * d[i], k * b * d[i]
    segs = []
    for i in range(n - 1):
        h = xs[i + 1] - xs[i]
        segs.append(((xs[i], ys[i]), (xs[i] + h / 3, ys[i] + m[i] * h / 3),
                     (xs[i + 1] - h / 3, ys[i + 1] - m[i + 1] * h / 3), (xs[i + 1], ys[i + 1])))
    return segs


def seg_path(segs):
    p = f"M{segs[0][0][0]:.1f} {segs[0][0][1]:.1f}"
    for _, c1, c2, p1 in segs:
        p += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p1[0]:.1f} {p1[1]:.1f}"
    return p


def seg_path_rev(segs):
    p = f"L{segs[-1][3][0]:.1f} {segs[-1][3][1]:.1f}"
    for p0, c1, c2, _ in reversed(segs):
        p += f"C{c2[0]:.1f} {c2[1]:.1f} {c1[0]:.1f} {c1[1]:.1f} {p0[0]:.1f} {p0[1]:.1f}"
    return p


def legend(t, items, right):
    """Legend row in the heading band, right-aligned: (color, label) pairs."""
    out, x = [], right
    for color, label in reversed(items):
        x -= 6.9 * len(label)
        out.append(f'<text x="{x:.0f}" y="44" font-size="12" class="m">{escape(label)}</text>')
        x -= 20
        out.append(f'<rect x="{x:.0f}" y="37" width="14" height="4" rx="2" fill="{color}"/>')
        x -= 18
    return out


def reveal(cid, x, y, w, h):
    """Clip that wipes a chart in from the left (skipped under reduced motion)."""
    return (f'<clipPath id="{cid}"><rect class="bar" x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')


# --------------------------------------------------------------------------- stats
def weekly_active_days():
    days = DATA["daily"]
    return [sum(1 for v in days[i:i + 7] if v) for i in range(0, len(days), 7)]


def stats_card(t):
    tiles = DATA["tiles"]
    weekly = DATA["weekly"]
    n = len(tiles)
    pad, gap, top, h = 24, 12, 24, 132
    tw = (W - 2 * pad - gap * (n - 1)) / n
    full = weekly[:-1]  # the current week is still in progress
    commits_wk = [w["human"] + w["ai"] for w in full][-20:]
    active_wk = weekly_active_days()[:-1][-20:]
    meters = {"Repositories": (C["project_repos"] / C["repositories"], "s1", "soft"),
              "In production": (C["live"] / C["project_repos"], "s1", "soft"),
              "AI-paired": (DATA["totals"]["ai_share"] / 100, "s2", "soft2")}
    out = []
    for i, tile in enumerate(tiles):
        x = pad + i * (tw + gap)
        ix, iw = x + 16, tw - 32
        out.append(f'<g class="fd" style="animation-delay:{i*0.08:.2f}s">'
                   f'<rect x="{x:.1f}" y="{top}" width="{tw:.1f}" height="{h}" rx="12" fill="{t["track"]}" stroke="{t["border"]}"/>'
                   f'<text x="{ix:.1f}" y="{top+26}" font-size="12" font-weight="600" class="m">{escape(tile["label"])}</text>'
                   f'<text x="{ix:.1f}" y="{top+62}" font-size="30" font-weight="700">{escape(tile["value"])}</text>'
                   f'<text x="{ix:.1f}" y="{top+81}" font-size="11" class="m">{escape(tile["note"])}</text>')
        vy, vh = top + 96, 22
        if tile["label"] in meters:
            ratio, key, soft = meters[tile["label"]]
            my = vy + 12
            if not tile["value"].endswith("%"):
                out.append(f'<text x="{ix + iw:.1f}" y="{top+26}" font-size="11" font-weight="600" class="m" text-anchor="end">{round(ratio*100)}%</text>')
            out.append(f'<rect x="{ix:.1f}" y="{my}" width="{iw:.1f}" height="6" rx="3" fill="{t[soft]}"/>')
            out.append(f'<rect class="bar" x="{ix:.1f}" y="{my}" width="{iw*ratio:.1f}" height="6" rx="3" fill="{t[key]}"/>')
        elif tile["label"] == "Commits":
            vmax = max(commits_wk) or 1
            pts = [(ix + iw * k / (len(commits_wk) - 1), vy + vh - vh * v / vmax) for k, v in enumerate(commits_wk)]
            segs = mono_segments(pts)
            out.append(f'<path d="{seg_path(segs)}L{ix+iw:.1f} {vy+vh}L{ix:.1f} {vy+vh}Z" fill="{t["s1"]}" fill-opacity=".12"/>')
            out.append(f'<path d="{seg_path(segs)}" fill="none" stroke="{t["s1"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
            ex, ey = pts[-1]
            out.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{t["s1"]}" stroke="{t["track"]}" stroke-width="2"/>')
        elif tile["label"] == "Active days":
            slot = iw / len(active_wk)
            for k, v in enumerate(active_wk):
                bh = max(2, vh * v / 7)
                out.append(f'<rect class="col" style="animation-delay:{k*0.02:.2f}s" x="{ix + k*slot:.1f}" y="{vy+vh-bh:.1f}" '
                           f'width="{max(2, slot-2):.1f}" height="{bh:.1f}" rx="1.5" fill="{t["s1"]}" fill-opacity="{0.35 + 0.65*v/7:.2f}"/>')
        out.append("</g>")
    cap = (f'Sparklines: last {len(commits_wk)} full weeks · meters: share of repositories with custom work, '
           'of project repos in production, and of commits paired with Claude Code')
    out.append(f'<text x="{pad}" y="{top+h+22}" font-size="10.5" class="m">{escape(cap)}</text>')
    return svg(top + h + 36, "\n".join(out), t, "Portfolio at a glance")


# ------------------------------------------------------------------------ activity
def nice_max(v):
    if v <= 0:
        return 10
    mag = 10 ** math.floor(math.log10(v))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * mag >= v:
            return m * mag
    return 10 * mag


def nice_top(v, n=4):
    """Axis top whose n equal steps are round numbers (1, 2, 2.5, 3, 4 or 5 × 10^k)."""
    raw = max(v, 1) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 3, 4, 5, 10) if m * mag >= raw)
    return step * n


def activity(t):
    weeks = DATA["weekly"]
    left, right, top, bottom = 56, 28, 100, 44
    height = 380
    ph, pw = height - top - bottom, W - left - right
    base = top + ph
    totals = [w["human"] + w["ai"] for w in weeks]
    ymax = nice_top(max(totals) * 1.1)
    n = len(weeks)
    X = lambda i: left + pw * i / (n - 1)
    Y = lambda v: base - ph * v / ymax
    out = [heading(t, DATA["activity"]["title"], DATA["activity"]["subtitle"])]
    out += legend(t, [(t["s1"], "Hand-written"), (t["s2"], "AI pair (Claude Code)")], W - right)
    for k in range(5):
        v = ymax * k / 4
        out.append(f'<line x1="{left}" x2="{W-right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{t["grid"]}"/>')
        out.append(f'<text x="{left-10}" y="{Y(v)+4:.1f}" font-size="11" class="m n" text-anchor="end">{compact(v)}</text>')
    for i, w in enumerate(weeks):
        if w.get("label"):
            out.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{base}" y2="{base+5}" stroke="{t["border"]}"/>')
            out.append(f'<text x="{X(i):.1f}" y="{base+19}" font-size="11" class="m" text-anchor="middle">{escape(w["label"])}</text>')
    hum = mono_segments([(X(i), Y(w["human"])) for i, w in enumerate(weeks)])
    tot = mono_segments([(X(i), Y(v)) for i, v in enumerate(totals)])
    out.append("<defs>" + reveal("rv-act", left - 6, top - 30, pw + 12, ph + 36) + "</defs>")
    out.append('<g clip-path="url(#rv-act)">')
    out.append(f'<path d="{seg_path(hum)}L{X(n-1):.1f} {base}L{X(0):.1f} {base}Z" fill="{t["s1"]}" fill-opacity=".14"/>')
    out.append(f'<path d="{seg_path(tot)}{seg_path_rev(hum)}Z" fill="{t["s2"]}" fill-opacity=".14"/>')
    out.append(f'<path d="{seg_path(hum)}" fill="none" stroke="{t["s1"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<path d="{seg_path(tot)}" fill="none" stroke="{t["s2"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append("</g>")
    full = totals[:-1] if n > 1 else totals
    avg = sum(full) / len(full)
    out.append(f'<line x1="{left}" x2="{W-right}" y1="{Y(avg):.1f}" y2="{Y(avg):.1f}" stroke="{t["muted"]}" stroke-opacity=".7"/>')
    out.append(f'<text x="{left+8}" y="{Y(avg)-6:.1f}" font-size="11" font-weight="600" class="m">avg {fmt(round(avg))} / week</text>')
    peak = max(range(n), key=lambda i: totals[i])
    px, py = X(peak), Y(totals[peak])
    pk = __import__("datetime").date.fromisoformat(weeks[peak]["week"])
    label = f'peak {fmt(totals[peak])} · week of {pk.day} {MONTHS[pk.month-1]}'
    anchor = "end" if px > W - 160 else "middle"
    out.append(f'<circle class="fd" cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{t["s2"]}" stroke="{t["bg"]}" stroke-width="2"/>')
    out.append(f'<text class="fd" x="{px:.1f}" y="{py-12:.1f}" font-size="11.5" font-weight="700" text-anchor="{anchor}">{escape(label)}</text>')
    out.append(f'<line x1="{left}" x2="{W-right}" y1="{base}" y2="{base}" stroke="{t["border"]}"/>')
    return svg(height, "\n".join(out), t, DATA["activity"]["title"])


# ------------------------------------------------------------------------ growth
def growth(t):
    import datetime as dt
    w = DATA["window"]
    days = DATA["daily"]
    start = dt.date.fromisoformat(w["start"])
    cum, run = [], 0
    for v in days:
        run += v
        cum.append(run)
    total, n = cum[-1], len(cum)
    left, right, top, bottom = 56, 104, 100, 44
    height = 340
    ph, pw = height - top - bottom, W - left - right
    base = top + ph
    ymax = nice_top(total * 1.08)
    X = lambda i: left + pw * i / (n - 1)
    Y = lambda v: base - ph * v / ymax
    share = round(100 * w["ai"] / max(1, w["commits"]))
    sub = (f'{fmt(total)} commits in {n} days · {round(total / n)} a day on average · '
           f'{share}% paired with Claude Code')
    out = [heading(t, "Momentum — cumulative commits since Dec 2025", sub)]
    for k in range(5):
        v = ymax * k / 4
        out.append(f'<line x1="{left}" x2="{left+pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{t["grid"]}"/>')
        out.append(f'<text x="{left-10}" y="{Y(v)+4:.1f}" font-size="11" class="m n" text-anchor="end">{compact(v)}</text>')
    for i in range(n):
        d = start + dt.timedelta(days=i)
        if d.day == 1:
            out.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{base}" y2="{base+5}" stroke="{t["border"]}"/>')
            lab = MONTHS[d.month - 1] + (f" '{str(d.year)[2:]}" if d.month == 1 or i == 0 else "")
            out.append(f'<text x="{X(i):.1f}" y="{base+19}" font-size="11" class="m" text-anchor="middle">{lab}</text>')
    line = "M" + "L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(cum))
    out.append("<defs>" + reveal("rv-gr", left - 6, top - 30, pw + 12, ph + 36) + "</defs>")
    out.append('<g clip-path="url(#rv-gr)">')
    out.append(f'<path d="{line}L{X(n-1):.1f} {base}L{X(0):.1f} {base}Z" fill="{t["s1"]}" fill-opacity=".12"/>')
    out.append(f'<path d="{line}" fill="none" stroke="{t["s1"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    for k, mark in enumerate(m for m in (1000, 5000, 10000, 15000) if m <= total):
        i = next(j for j, v in enumerate(cum) if v >= mark)
        d = start + dt.timedelta(days=i)
        x, y = X(i), Y(cum[i])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{t["s1"]}" stroke="{t["bg"]}" stroke-width="2"/>')
        out.append(f'<text x="{x-8:.1f}" y="{y-24:.1f}" font-size="11.5" font-weight="700" text-anchor="end">{compact(mark)}</text>')
        out.append(f'<text x="{x-8:.1f}" y="{y-11:.1f}" font-size="10.5" class="m" text-anchor="end">{d.day} {MONTHS[d.month-1]}</text>')
    out.append("</g>")
    ex, ey = X(n - 1), Y(total)
    out.append(f'<circle class="fd" cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="{t["s1"]}" stroke="{t["bg"]}" stroke-width="2"/>')
    out.append(f'<text class="fd" x="{ex+12:.1f}" y="{ey+2:.1f}" font-size="15" font-weight="700">{fmt(total)}</text>')
    out.append(f'<text class="fd m" x="{ex+12:.1f}" y="{ey+17:.1f}" font-size="10.5">commits</text>')
    out.append(f'<line x1="{left}" x2="{left+pw}" y1="{base}" y2="{base}" stroke="{t["border"]}"/>')
    return svg(height, "\n".join(out), t, "Momentum — cumulative commits")


# ----------------------------------------------------------------------- heatmap
HEAT = {
    "light": ["#ebedf0", "#fbd0d4", "#f48b95", "#e3303d", "#a3101d"],
    "dark": ["#161b22", "#4c1219", "#8f1d29", "#d4303d", "#ff6b76"],
}


def heatmap(t, mode):
    import datetime as dt
    days = DATA["daily"]
    start = dt.date.fromisoformat(DATA["window"]["start"])
    nz = sorted(v for v in days if v)
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)] if nz else [1, 2, 3]
    ramp = HEAT[mode]

    def level(v):
        if not v:
            return 0
        return 1 + sum(v > x for x in q)

    x0, y0, gap = 66, 104, 2.6
    pitch = min(15, (W - x0 - 28) / math.ceil(len(days) / 7))
    cell = round(pitch - gap, 2)
    out = [heading(t, "Daily commit calendar — Dec 2025 to now",
                   "Every repository, private included · darker = more commits that day")]
    for r, name in ((0, "Mon"), (2, "Wed"), (4, "Fri"), (6, "Sun")):
        out.append(f'<text x="{x0-10}" y="{y0 + r*(cell+gap) + 10}" font-size="10.5" class="m" text-anchor="end">{name}</text>')
    abbr = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    last_month = None
    for i, v in enumerate(days):
        d = start + dt.timedelta(days=i)
        col, row = i // 7, d.weekday()
        x = x0 + col * (cell + gap)
        y = y0 + row * (cell + gap)
        if d.month != last_month and row == 0 or (i == 0):
            if d.month != last_month:
                out.append(f'<text x="{x}" y="{y0-10}" font-size="10.5" class="m">{abbr[d.month-1]}</text>')
                last_month = d.month
        out.append(f'<rect class="fd" style="animation-delay:{col*0.02:.2f}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{ramp[level(v)]}"><title>{d.isoformat()}: {v} commits</title></rect>')
    gy = y0 + 7 * (cell + gap) + 16
    # legend
    lx = W - 28 - (5 * (cell + gap)) - 64
    out.append(f'<text x="{lx-8}" y="{gy+10}" font-size="10.5" class="m" text-anchor="end">Less</text>')
    for k in range(5):
        out.append(f'<rect x="{lx + k*(cell+gap)}" y="{gy}" width="{cell}" height="{cell}" rx="2.5" fill="{ramp[k]}"/>')
    out.append(f'<text x="{lx + 5*(cell+gap) + 4}" y="{gy+10}" font-size="10.5" class="m">More</text>')
    # KPI strip
    w = DATA["window"]
    bd = dt.date.fromisoformat(w["busiest_day"])
    kpis = [(fmt(w["commits"]), "commits in window"),
            (f'{w["active_days"]}/{w["days"]}', "active days"),
            (f'{w["longest_streak"]} days', "longest streak"),
            (fmt(w["busiest_count"]), f'busiest day · {bd.day} {abbr[bd.month-1]} {bd.year}'),
            (f'{round(w["commits"] / max(1, w["active_days"]))}', "avg per active day")]
    ky = gy + 40
    kw = (W - 56) / len(kpis)
    for k, (val, lab) in enumerate(kpis):
        x = 28 + k * kw
        out.append(f'<text x="{x}" y="{ky}" font-size="21" font-weight="700">{escape(val)}</text>')
        out.append(f'<text x="{x}" y="{ky+18}" font-size="11" class="m">{escape(lab)}</text>')
    return svg(ky + 40, "\n".join(out), t, "Daily commit calendar")


# --------------------------------------------------------------------- punchcard
def punchcard(t):
    grid = DATA["punchcard"]
    vmax = max(max(r) for r in grid) or 1
    x0, y0, cw, rh = 92, 108, (W - 92 - 40) / 24, 30
    out = [heading(t, "When I ship — commits by weekday and hour",
                   "Dec 2025 to now · local time (UTC+7) · circle area = number of commits")]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for h in range(0, 24, 3):
        out.append(f'<text x="{x0 + h*cw + cw/2:.1f}" y="{y0-14}" font-size="10.5" class="m n" text-anchor="middle">{h:02d}:00</text>')
    best = max(((d, h) for d in range(7) for h in range(24)), key=lambda p: grid[p[0]][p[1]])
    for d in range(7):
        y = y0 + d * rh
        out.append(f'<text x="{x0-14}" y="{y+4}" font-size="11.5" class="m" text-anchor="end">{names[d]}</text>')
        out.append(f'<line x1="{x0}" x2="{W-40}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>')
        for h in range(24):
            v = grid[d][h]
            if not v:
                continue
            r = max(1.6, 12.5 * math.sqrt(v / vmax))
            cx = x0 + h * cw + cw / 2
            out.append(f'<circle class="fd" style="animation-delay:{(d*24+h)*0.004:.2f}s" cx="{cx:.1f}" cy="{y}" r="{r:.1f}" fill="{t["s1"]}"><title>{names[d]} {h:02d}:00 — {v} commits</title></circle>')
    totals_d = [sum(r) for r in grid]
    totals_h = [sum(grid[d][h] for d in range(7)) for h in range(24)]
    bd = max(range(7), key=lambda d: totals_d[d])
    bh = max(range(24), key=lambda h: totals_h[h])
    fy = y0 + 7 * rh + 6
    out.append(f'<text x="28" y="{fy}" font-size="12" class="m">Busiest slot <tspan font-weight="700" fill="{t["text"]}">{names[best[0]]} {best[1]:02d}:00</tspan> '
               f'({fmt(grid[best[0]][best[1]])}) · busiest day <tspan font-weight="700" fill="{t["text"]}">{names[bd]}</tspan> '
               f'· busiest hour <tspan font-weight="700" fill="{t["text"]}">{bh:02d}:00</tspan></text>')
    return svg(fy + 22, "\n".join(out), t, "When I ship")


# --------------------------------------------------------------- ranked bars
def rank_bars(t, spec):
    rows = spec["rows"]
    top, row_h, label_w, bh = 96, 40, 300, 10
    height = top + row_h * len(rows) + 10
    vmax = max(r["value"] for r in rows)
    x0 = 28 + label_w
    value_w = 10 + 7.2 * max(len(r["display"]) for r in rows)
    track_w = W - x0 - 28 - value_w
    out = [heading(t, spec["title"], spec["subtitle"])]
    out.append(f'<line x1="{x0}" x2="{x0}" y1="{top-6}" y2="{top + row_h*len(rows) - 12}" stroke="{t["border"]}"/>')
    for i, r in enumerate(rows):
        y = top + i * row_h
        w = max(4, track_w * r["value"] / vmax)
        by = y + 6
        out.append(f'<text x="28" y="{y+10}" font-size="11" font-weight="700" class="m n">{i+1:02d}</text>')
        out.append(f'<text x="52" y="{y+10}" font-size="13" font-weight="600">{escape(r["label"] if len(r["label"]) <= 38 else r["label"][:37] + "…")}</text>')
        out.append(f'<text x="52" y="{y+25}" font-size="10.5" class="m">{escape(r["tag"])}</text>')
        out.append(f'<path class="bar" style="animation-delay:{i*0.05:.2f}s" d="{bar_path(x0, by, w, bh)}" fill="{t["s1"]}"/>')
        out.append(f'<text class="fd" x="{x0 + w + 10:.1f}" y="{by + 9}" font-size="12" font-weight="700">{escape(r["display"])}</text>')
    return svg(height, "\n".join(out), t, spec["title"])


# ------------------------------------------------------------ merah-putih banner
FLAG_RED = "#E70011"


def wave_path(width, base, amp, period, height):
    pts = [f"M0 0 H{width} V{base}"]
    x = width
    while x > 0:
        pts.append(f"Q{x - period/4:.1f} {base + amp} {x - period/2:.1f} {base} T{x - period:.1f} {base}")
        x -= period
    pts.append("Z")
    return " ".join(pts)


def hero_banner(w=W, height=292, mobile=False):
    """Merah-putih hero: name and role on red, the headline numbers on the white wave."""
    t = DATA["totals"]
    name, (first, *rest) = CV["headline"], DATA["profile"]["name"].split(" ")
    base = height - (118 if mobile else 92)
    long = w * 2
    period = w / 4 if not mobile else w / 2

    def wave(y, amp):
        pts = [f"M0 {height}V{y}"]
        x = 0
        while x < long:
            pts.append(f"Q{x + period/4:.1f} {y - amp} {x + period/2:.1f} {y}T{x + period:.1f} {y}")
            x += period
        return "".join(pts) + f"V{height}Z"

    px = 24 if mobile else 40
    kpis = [(f'{CV["years"]}', "years"), (fmt(C["project_repos"]), "projects"), (fmt(C["live"]), "live"),
            (fmt(t["commits"]), "commits")]
    if not mobile:
        kpis.insert(2, (fmt(C["repositories"]), "repositories"))
    kw = (w - 2 * px) / len(kpis)
    ky = height - (44 if mobile else 36)
    nums = "".join(
        f'<text x="{px + i*kw:.1f}" y="{ky}" font-size="{25 if mobile else 27}" font-weight="800" fill="#1f2328">{v}</text>'
        f'<text x="{px + i*kw:.1f}" y="{ky+20}" font-size="{14 if mobile else 13}" fill="#59636e">{lab}</text>'
        for i, (v, lab) in enumerate(kpis))
    if mobile:
        text = (f'<text x="{px}" y="50" font-size="15" font-weight="600" fill-opacity=".9">Hi, I\'m</text>'
                f'<text x="{px}" y="90" font-size="37" font-weight="800">{first} {rest[0]}</text>'
                f'<text x="{px}" y="130" font-size="37" font-weight="800">{" ".join(rest[1:])}</text>'
                f'<text x="{px}" y="168" font-size="17" font-weight="600">Senior Full Stack &amp; AI</text>'
                f'<text x="{px}" y="190" font-size="17" font-weight="600">Automation Engineer</text>'
                f'<text x="{px}" y="217" font-size="14.5" fill-opacity=".9">{escape(CV["location"])}</text>')
    else:
        text = (f'<text x="{px}" y="50" font-size="15" font-weight="600" fill-opacity=".9">Hi, I\'m</text>'
                f'<text x="{px}" y="96" font-size="43" font-weight="800">{escape(DATA["profile"]["name"])}</text>'
                f'<text x="{px}" y="128" font-size="19" font-weight="600">{escape(name)}</text>'
                f'<text x="{px}" y="153" font-size="14.5" fill-opacity=".9">{escape(CV["location"])}  ·  ERP, SaaS, AI, GIS &amp; 3D  ·  Remote or hybrid</text>')
    dots = "".join(f'<circle cx="{w - 18 - c*18}" cy="{20 + r*18}" r="1.7" fill="#fff" fill-opacity="{max(0, .5 - .05*c - .04*r):.2f}"/>'
                   for c in range(6 if mobile else 10) for r in range(6))
    label = f'{DATA["profile"]["name"]}, {name}, {CV["location"]}'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{height}" viewBox="0 0 {w} {height}" role="img" aria-label="{escape(label)}">
<title>{escape(label)}</title>
<style>text{{font-family:{SANS};fill:#fff}}
@keyframes flow{{from{{transform:translateX(0)}}to{{transform:translateX(-{w}px)}}}}
.f1{{animation:flow 16s linear infinite}}.f2{{animation:flow 24s linear infinite}}
@media (prefers-reduced-motion:reduce){{.f1,.f2{{animation:none}}}}</style>
<defs><clipPath id="c"><rect width="{w}" height="{height}" rx="16"/></clipPath>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{FLAG_RED}"/><stop offset=".55" stop-color="#C4001A"/><stop offset="1" stop-color="#7A0A2C"/></linearGradient></defs>
<g clip-path="url(#c)"><rect width="{w}" height="{height}" fill="url(#g)"/>{dots}
<path class="f2" d="{wave(base - 9, 13)}" fill="#fff" fill-opacity=".28"/>
<path class="f1" d="{wave(base, 11)}" fill="#fff"/>
{text}
{nums.replace('fill="#1f2328"', 'style="fill:#1f2328"').replace('fill="#59636e"', 'style="fill:#59636e"')}</g>
<rect x=".5" y=".5" width="{w-1}" height="{height-1}" rx="16" fill="none" stroke="#d1d9e0" stroke-opacity=".7"/>
</svg>
'''


def banner_footer():
    height, base, amp, period = 72, 34, 9, 215
    parts = [f"M0 {height} V{base}"]
    x = 0
    while x < W * 2:
        parts.append(f"Q{x + period/4:.1f} {base - amp} {x + period/2:.1f} {base} T{x + period:.1f} {base}")
        x += period
    parts.append(f"V{height} Z")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Merah putih footer wave">
<style>@keyframes flow{{from{{transform:translateX(0)}}to{{transform:translateX(-{W}px)}}}}.f1{{animation:flow 10s linear infinite}}
@media (prefers-reduced-motion:reduce){{.f1{{animation:none}}}}</style>
<defs><clipPath id="c"><rect width="{W}" height="{height}" rx="12"/></clipPath></defs>
<g clip-path="url(#c)"><path class="f1" d="{" ".join(parts)}" fill="{FLAG_RED}"/></g>
</svg>
'''


# ---------------------------------------------------------------- impact wall
def impact_wall(t):
    items = DATA["impact"]
    cols, gap, top, ch = 4, 12, 92, 104
    cw = (W - 56 - gap * (cols - 1)) / cols
    rows = math.ceil(len(items) / cols)
    out = [heading(t, "Impact highlights", "Concrete numbers from shipped work · measured from the repositories")]
    for i, it in enumerate(items):
        x = 28 + (i % cols) * (cw + gap)
        y = top + (i // cols) * (ch + gap)
        out.append(f'<g class="fd" style="animation-delay:{i*0.07:.2f}s">'
                   f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="12" fill="{t["track"]}" stroke="{t["border"]}"/>'
                   f'<rect x="{x+18:.1f}" y="{y+52}" width="24" height="3" rx="1.5" fill="{t["s1"]}"/>'
                   f'<text x="{x+18:.1f}" y="{y+42}" font-size="28" font-weight="700">{escape(it["value"])}</text>'
                   f'<text x="{x+18:.1f}" y="{y+72}" font-size="12.5" font-weight="700">{escape(it["label"])}</text>'
                   f'<text x="{x+18:.1f}" y="{y+89}" font-size="10.5" class="m">{escape(it["note"])}</text></g>')
    return svg(top + rows * (ch + gap) + 16, "\n".join(out), t, "Impact highlights")


# --------------------------------------------------------------- now shipping
def now_shipping(t):
    import datetime as dt
    ns = DATA["now_shipping"]
    rows = ns["rows"]
    start = dt.date.fromisoformat(ns["start"])
    end = dt.date.fromisoformat(ns["end"])
    abbr = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    sub = (f'{fmt(ns["total"])} commits from {start.day} {abbr[start.month-1]} to {end.day} {abbr[end.month-1]} '
           f'{end.year} · the four busiest projects right now')
    out = [heading(t, "Now shipping — last 30 days", sub)]
    # pulsing live dot next to the title
    dot = 28 + 9.6 * len("Now shipping — last 30 days") + 14
    out.append(f'<circle cx="{dot:.0f}" cy="34" r="5" fill="{t["s1"]}"/>'
               f'<circle class="pulse" cx="{dot:.0f}" cy="34" r="5" fill="none" stroke="{t["s1"]}" stroke-width="2"/>')
    cols, gap, top, ch = len(rows), 12, 86, 150
    cw = (W - 56 - gap * (cols - 1)) / cols
    vmax = max(max(r["daily"]) for r in rows) or 1
    for i, r in enumerate(rows):
        x = 28 + i * (cw + gap)
        out.append(f'<rect x="{x:.1f}" y="{top}" width="{cw:.1f}" height="{ch}" rx="12" fill="{t["track"]}" stroke="{t["border"]}"/>')
        lines = wrap(r["name"], int((cw - 28) / 6.6))[:2]
        for j, line in enumerate(lines):
            out.append(f'<text x="{x+14:.1f}" y="{top+24+j*15}" font-size="12.5" font-weight="700">{escape(line)}</text>')
        out.append(f'<text x="{x+14:.1f}" y="{top+24+len(lines)*15}" font-size="10.5" class="m">{escape(r["tag"])}</text>')
        out.append(f'<text x="{x+14:.1f}" y="{top+90}" font-size="26" font-weight="700">{fmt(r["commits"])}</text>')
        out.append(f'<text x="{x+22 + 16*len(fmt(r["commits"])):.1f}" y="{top+90}" font-size="11" class="m">commits</text>')
        sx0, sx1, base, sh = x + 14, x + cw - 14, top + ch - 14, 30
        slot = (sx1 - sx0) / len(r["daily"])
        for k, v in enumerate(r["daily"]):
            if v:
                bh = max(1.5, sh * v / vmax)
                out.append(f'<rect class="col" style="animation-delay:{k*0.02:.2f}s" x="{sx0 + k*slot:.1f}" y="{base-bh:.1f}" '
                           f'width="{max(1.5, slot-1.2):.1f}" height="{bh:.1f}" rx="1" fill="{t["s1"]}"/>')
        out.append(f'<line x1="{sx0:.1f}" x2="{sx1:.1f}" y1="{base+0.5}" y2="{base+0.5}" stroke="{t["grid"]}"/>')
    doc = svg(top + ch + 22, "\n".join(out), t, "Now shipping")
    return doc.replace("@media (prefers-reduced-motion:reduce)",
                       "@keyframes pulse{0%{r:5;opacity:.9}100%{r:13;opacity:0}}.pulse{animation:pulse 1.6s ease-out infinite}"
                       "@media (prefers-reduced-motion:reduce){.pulse{animation:none}}"
                       "@media (prefers-reduced-motion:reduce)", 1)


# ----------------------------------------------------------- project universe
TREE = {
    "light": {"ramp": ["#fde2e4", "#fbbcc2", "#f48b95", "#e3303d", "#a3101d"], "ink": ["#1f2328"] * 3 + ["#ffffff"] * 2},
    "dark": {"ramp": ["#3a1418", "#5c1a22", "#8f1d29", "#d4303d", "#ff8a93"], "ink": ["#e6edf3"] * 4 + ["#0d1117"]},
}
BUCKETS = [10, 50, 200, 800]


def squarify(areas, x, y, w, h):
    rects, i = [], 0

    def worst(row, side):
        s = sum(row)
        return max(max(side * side * r / (s * s), (s * s) / (side * side * r)) for r in row)

    while i < len(areas):
        side = min(w, h)
        row = [areas[i]]
        i += 1
        while i < len(areas) and worst(row + [areas[i]], side) <= worst(row, side):
            row.append(areas[i])
            i += 1
        s = sum(row)
        if w >= h:
            cw = s / h if h else 0
            yy = y
            for a in row:
                rh = a / cw if cw else 0
                rects.append((x, yy, cw, rh))
                yy += rh
            x += cw
            w -= cw
        else:
            rh = s / w if w else 0
            xx = x
            for a in row:
                rw = a / rh if rh else 0
                rects.append((xx, y, rw, rh))
                xx += rw
            y += rh
            h -= rh
    return rects


def universe(t, mode, catalog):
    pal = TREE[mode]
    titles = {c["key"]: c["title"] for c in catalog["categories"]}
    groups = {}
    for u in DATA["universe"]:
        groups.setdefault(u["cat"], []).append(u)
    weight = lambda c: math.sqrt(max(c, 1)) + 3
    cats = sorted(groups, key=lambda k: -sum(weight(u["commits"]) for u in groups[k]))
    x0, y0, tw, th = 28, 92, W - 56, 600
    cat_w = [sum(weight(u["commits"]) for u in groups[k]) for k in cats]
    scale = tw * th / sum(cat_w)
    crects = squarify([v * scale for v in cat_w], x0, y0, tw, th)
    out = [heading(t, "Project universe — every project, grouped by domain",
                   f"Tile area grows with commits (square-root scale) · darker red = more commits · "
                   f"{C['catalogue_rows']} catalogue entries, {C['project_repos']} repos")]
    for k, (cx, cy, cw, chh) in zip(cats, crects):
        g = 3
        cx, cy, cw, chh = cx + g / 2, cy + g / 2, cw - g, chh - g
        total = sum(u["commits"] for u in groups[k])
        out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{chh:.1f}" rx="6" fill="{t["track"]}" stroke="{t["border"]}"/>')
        label = titles[k]
        maxc = int((cw - 12) / 6.3)
        head = label if len(label) <= maxc else label[:max(0, maxc - 1)] + "…"
        out.append(f'<text x="{cx+7:.1f}" y="{cy+14:.1f}" font-size="10.5" font-weight="700" class="m">{escape(head)}</text>')
        items = sorted(groups[k], key=lambda u: -u["commits"])
        iw = [weight(u["commits"]) for u in items]
        ix, iy, iww, ihh = cx + 3, cy + 20, cw - 6, chh - 23
        s2 = iww * ihh / sum(iw)
        for u, (rx, ry, rw, rh) in zip(items, squarify([v * s2 for v in iw], ix, iy, iww, ihh)):
            lvl = sum(u["commits"] >= b for b in BUCKETS)
            rx, ry, rw, rh = rx + 1, ry + 1, max(0, rw - 2), max(0, rh - 2)
            out.append(f'<rect class="fd" x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="3" fill="{pal["ramp"][lvl]}">'
                       f'<title>{escape(u["name"])}: {fmt(u["commits"])} commits</title></rect>')
            if rw >= 56 and rh >= 22:
                n = max(4, int((rw - 10) / 5.7))
                lines = wrap(u["name"], n)
                room = 1 if rh < 44 else 2 if rh < 70 else 3
                shown = lines[:room]
                if len(lines) > room:
                    last = shown[-1]
                    shown[-1] = (last if len(last) < n else last[:n - 1]) + "…"
                ink = pal["ink"][lvl]
                for j, line in enumerate(shown):
                    out.append(f'<text x="{rx+5:.1f}" y="{ry+14+j*12:.1f}" font-size="10" font-weight="600" style="fill:{ink}">{escape(line[:n])}</text>')
                cy2 = ry + 14 + len(shown) * 12 + 2
                if cy2 + 4 <= ry + rh:
                    out.append(f'<text x="{rx+5:.1f}" y="{cy2:.1f}" font-size="10" class="n" style="fill:{ink};opacity:.85">{fmt(u["commits"])}</text>')
    ly = y0 + th + 22
    labels = ["1–9", "10–49", "50–199", "200–799", "800+ commits"]
    lx = 28
    for i, lab in enumerate(labels):
        out.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" rx="2.5" fill="{pal["ramp"][i]}"/>')
        out.append(f'<text x="{lx+17}" y="{ly}" font-size="10.5" class="m">{lab}</text>')
        lx += 17 + 7 * len(lab) + 16
    return svg(ly + 16, "\n".join(out), t, "Project universe")


# -------------------------------------------------------------------------- bars
def bars(t, spec, share=False):
    rows = spec["rows"]
    top, row_h, label_w, bh = 92, 32, 250, 10
    height = top + row_h * len(rows) + 14
    vmax = max(r["value"] for r in rows)
    total = sum(r["value"] for r in rows)
    x0 = 28 + label_w
    disp = [r.get("display", str(r["value"])) for r in rows]
    pct = [f'{100 * r["value"] / total:.1f}%' for r in rows] if share else [""] * len(rows)
    value_w = 14 + 7.2 * max(len(d) for d in disp) + 6.4 * max(len(p) for p in pct)
    track_w = W - x0 - 28 - value_w
    out = [heading(t, spec["title"], spec["subtitle"])]
    out.append(f'<line x1="{x0}" x2="{x0}" y1="{top-4}" y2="{top + row_h*len(rows) - 6}" stroke="{t["border"]}"/>')
    for i, r in enumerate(rows):
        y = top + i * row_h
        w = max(4, track_w * r["value"] / vmax)
        by = y + 6
        out.append(f'<text x="28" y="{by+9}" font-size="13">{escape(r["label"])}</text>')
        out.append(f'<path class="bar" style="animation-delay:{i*0.05:.2f}s" d="{bar_path(x0, by, w, bh)}" fill="{t["s1"]}"/>')
        tip = f'<tspan font-weight="700">{escape(disp[i])}</tspan>'
        if share:
            tip += f'<tspan class="m" dx="6">{pct[i]}</tspan>'
        out.append(f'<text class="fd" x="{x0 + w + 10:.1f}" y="{by+9}" font-size="12">{tip}</text>')
    return svg(height, "\n".join(out), t, spec["title"])


# ------------------------------------------------------------------- career
def year_of(s, now, edu=False):
    if s is None:
        return now
    if len(s) == 4:
        return int(s) + (7 / 12 if edu else 0)
    return int(s[:4]) + (int(s[5:7]) - 1) / 12


def career(t):
    import datetime as dt
    end = dt.date.fromisoformat(DATA["window"]["end"])
    now = end.year + (end.month - 1) / 12 + end.day / 365
    work = CV["experience"]
    edu = CV["education"]
    top, row_h, label_w = 112, 34, 292
    x0, x1 = 28 + label_w, W - 36
    y_lo, y_hi = 2010, 2027
    X = lambda yr: x0 + (x1 - x0) * (yr - y_lo) / (y_hi - y_lo)
    edu_gap = 30
    n_rows = len(work) + len(edu)
    bottom = top + n_rows * row_h + edu_gap
    out = [heading(t, f'Career timeline — {CV["years"]} years',
                   f'{len(work)} roles across engineering, product and operations · {len(edu)} degrees · '
                   'overlapping bars are parallel roles')]
    out += legend(t, [(t["s1"], "Role"), (t["edu"], "Education")], W - 36)
    for yr in range(y_lo, y_hi + 1, 2):
        x = X(yr)
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top-12}" y2="{bottom}" stroke="{t["grid"]}"/>')
        out.append(f'<text x="{x:.1f}" y="{top-20}" font-size="10.5" class="m n" text-anchor="middle">{yr}</text>')
    xn = X(now)
    out.append(f'<line x1="{xn:.1f}" x2="{xn:.1f}" y1="{top-12}" y2="{bottom}" stroke="{t["s1"]}" stroke-opacity=".5"/>')

    def period(s, e):
        f = lambda v: "now" if v is None else (v if len(v) == 4 else f'{MONTHS[int(v[5:7]) - 1]} {v[:4]}')
        return f"{f(s)} – {f(e)}"

    def row(i, title, sub, start, stop, color, current, y_off=0):
        y = top + i * row_h + y_off
        out.append(f'<text x="28" y="{y+13}" font-size="12.5" font-weight="700">{escape(title)}</text>')
        out.append(f'<text x="28" y="{y+28}" font-size="10.5" class="m">{escape(sub)}</text>')
        bx, bw = X(start), max(8, X(stop) - X(start))
        out.append(f'<rect class="bar" style="animation-delay:{i*0.06:.2f}s" x="{bx:.1f}" y="{y+9}" width="{bw:.1f}" '
                   f'height="12" rx="6" fill="{color}"/>')
        if current:
            cx = bx + bw
            out.append(f'<circle cx="{cx:.1f}" cy="{y+15}" r="5" fill="{color}" stroke="{t["bg"]}" stroke-width="2"/>'
                       f'<circle class="pulse" cx="{cx:.1f}" cy="{y+15}" r="5" fill="none" stroke="{color}" stroke-width="2"/>')

    for i, e in enumerate(work):
        org = e.get("short", e["org"])
        row(i, e["role"], f'{org} · {period(e["start"], e["end"])}',
            year_of(e["start"], now), year_of(e["end"], now), t["s1"], e["end"] is None)
    ey = top + len(work) * row_h + 18
    out.append(f'<text x="28" y="{ey}" font-size="10.5" font-weight="700" class="m" letter-spacing=".8">EDUCATION</text>')
    out.append(f'<line x1="104" x2="{x1}" y1="{ey-4}" y2="{ey-4}" stroke="{t["grid"]}"/>')
    for k, e in enumerate(edu):
        row(len(work) + k, e.get("short", e["degree"]), f'{e["school"]} · {e["start"]} – {e["end"]}',
            year_of(e["start"], now, True), year_of(e["end"], now, True), t["edu"], False, edu_gap)
    doc = svg(bottom + 16, "\n".join(out), t, "Career timeline")
    return doc.replace("@media (prefers-reduced-motion:reduce)",
                       "@keyframes pulse{0%{r:5;opacity:.9}100%{r:12;opacity:0}}.pulse{animation:pulse 1.6s ease-out infinite}"
                       "@media (prefers-reduced-motion:reduce){.pulse{animation:none}}"
                       "@media (prefers-reduced-motion:reduce)", 1)


# ---------------------------------------------------------------------- timeline
def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def timeline(t):
    items = DATA["timeline"]
    n = len(items)
    left, right = 125, 125
    axis_y = 112
    span = W - left - right
    out = [heading(t, f'The journey — {CV["years"]} years', "From an informatics diploma to AI-native engineering")]
    out.append(f'<line x1="{left-30}" x2="{W-right+30}" y1="{axis_y}" y2="{axis_y}" stroke="{t["border"]}" stroke-width="2"/>')
    col_w = span / (n - 1) if n > 1 else span
    chars = max(16, int(min(col_w, 2 * left - 20) / 6.2))
    max_lines = 0
    for i, it in enumerate(items):
        x = left + col_w * i if n > 1 else W / 2
        color = t["s2"] if it.get("accent") == "ai" else t["s1"]
        out.append(f'<g class="fd" style="animation-delay:{i*0.12:.2f}s">')
        out.append(f'<circle cx="{x:.1f}" cy="{axis_y}" r="9" fill="{t["bg"]}" stroke="{color}" stroke-width="2"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{axis_y}" r="4" fill="{color}"/>')
        out.append(f'<text x="{x:.1f}" y="{axis_y-22}" font-size="15" font-weight="700" text-anchor="middle">{escape(it["year"])}</text>')
        out.append(f'<text x="{x:.1f}" y="{axis_y+34}" font-size="12.5" font-weight="700" text-anchor="middle">{escape(it["title"])}</text>')
        lines = wrap(it["text"], chars)
        max_lines = max(max_lines, len(lines))
        for j, line in enumerate(lines):
            out.append(f'<text x="{x:.1f}" y="{axis_y+54+j*16}" font-size="11.5" class="m" text-anchor="middle">{escape(line)}</text>')
        out.append("</g>")
    height = axis_y + 54 + max_lines * 16 + 14
    return svg(height, "\n".join(out), t, "The journey")


# --------------------------------------------------------------------- HORUS card
def horus_card(t):
    """Architecture sketch of HORUS: the live system is behind an admin login, so no screenshot."""
    height = 404
    out = [heading(t, "HORUS — a 3D global-intelligence war room",
                   "How I self-hosted and hardened an open-source OSINT globe inside our AI operations hub "
                   "· architecture sketch")]

    def box(x, y, w, h, title, lines, accent):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{t["track"]}" stroke="{t["border"]}"/>')
        out.append(f'<rect x="{x+16}" y="{y+16}" width="24" height="3" rx="1.5" fill="{accent}"/>')
        out.append(f'<text x="{x+16}" y="{y+40}" font-size="13.5" font-weight="700">{escape(title)}</text>')
        for k, line in enumerate(lines):
            out.append(f'<text x="{x+16}" y="{y+60+k*17}" font-size="11.5" class="m">{escape(line)}</text>')

    def arrow(x1, x2, y):
        out.append(f'<line x1="{x1}" x2="{x2-7}" y1="{y}" y2="{y}" stroke="{t["muted"]}" stroke-width="1.5"/>')
        out.append(f'<path d="M{x2-8} {y-4.5}L{x2} {y}L{x2-8} {y+4.5}Z" fill="{t["muted"]}"/>')

    y, h = 92, 112
    box(28, y, 150, h, "Browser", ["Analyst opens", "/warroom in the hub"], t["muted"])
    box(214, y, 300, h, "Hub gateway", ["Admin session + role check on every call",
                                        "Allow-listed API routes, nothing else",
                                        "SSRF and ../ path tricks refused"], t["s1"])
    box(550, y, 282, h, "HORUS app", ["Next.js 16 + MapLibre 3D globe",
                                      "Open-source OSIRIS (MIT), pinned to",
                                      "one reviewed commit, white-labelled"], t["s1"])
    arrow(178, 214, y + h / 2)
    arrow(514, 550, y + h / 2)
    tiles = [("AI forecasts kept", ["Runs archived, compared,", "scored against reality"], t["s2"]),
             ("CCTV relay", ["City HLS cameras played", "through one origin"], t["s1"]),
             ("Idle power saving", ["GPU 973 → 39 ms/s", "when nobody is watching"], t["s1"]),
             ("White-label build", ["Patch scripts that fail", "loudly if upstream drifts"], t["s1"])]
    tw, gap, ty = (W - 56 - 3 * 14) / 4, 14, 232
    for k, (title, lines, accent) in enumerate(tiles):
        box(28 + k * (tw + gap), ty, tw, 104, title, lines, accent)
    out.append(f'<text x="28" y="{ty + 136}" font-size="11.5" class="m">OSIRIS is '
               'MIT-licensed; HORUS is my integration, security and white-label layer on top of it,</text>')
    out.append(f'<text x="28" y="{ty + 154}" font-size="11.5" class="m">running inside the AI operations hub I build '
               'at KOMINA, next to Juno 3D GIS and the document-automation tools.</text>')
    return svg(height, "\n".join(out), t, "HORUS architecture")


def live_total(projects):
    return sum(p.get("live_count", p.get("count", 1)) for p in projects if p["live"])


def repo_total(projects):
    return sum(p.get("count", 1) for p in projects)


def chips(stack):
    # non-breaking spaces keep each tag on one line ("PHP&nbsp;8.1")
    return " ".join(f"<code>{escape(part.strip()).replace(' ', '&nbsp;')}</code>" for part in stack.split("·"))


def status_label(p):
    n = p.get("count", 1)
    if not p["live"]:
        return "⚪ <sub>delivered</sub>"
    lc = p.get("live_count", n)
    return "🟢 <sub>live</sub>" if lc == n else f"🟢 <sub>{lc}/{n} live</sub>"


def beyond_spec():
    rows = sorted((c for c in BEYOND["categories"] if "sessions" in c), key=lambda c: -c["sessions"])
    return {"title": "Beyond the commit log — work that lives outside GitHub",
            "subtitle": f'{BEYOND["non_code_sessions"]} of {BEYOND["sessions"]} Claude Code sessions since Nov 2025 '
                        'produced a non-code deliverable · one session can count twice',
            "rows": [{"label": c["short"], "tag": c["lives_in"], "value": c["sessions"],
                      "display": f'{c["sessions"]} sessions'} for c in rows]}


def cv_text(text):
    return text.replace("{live}", str(C["live"])).replace("{repositories}", str(C["repositories"]))


def cv_period(start, end):
    f = lambda v: "now" if v is None else (v if len(v) == 4 else f'{MONTHS[int(v[5:7]) - 1]} {v[:4]}')
    return f"{f(start)} – {f(end)}"


GALLERY = json.loads((ROOT / "data" / "gallery.json").read_text())
FLAGSHIPS = json.loads((ROOT / "data" / "flagships.json").read_text())


def readme_ai_profile(catalog):
    t, w, pr = DATA["totals"], DATA["window"], DATA["profile"]
    q = lambda v: '"' + str(v).replace('"', "'") + '"'
    out = ["<details>", "<summary><b>🤖 Machine-readable profile</b> — structured summary for AI assistants, "
           "recruiters and tools</summary>", "", "```yaml",
           f"name: {q(pr['name'])}", f"github: {pr['github']}", f"role: {q(pr['role'])}",
           f"company: {q(pr['company'])}", f"website: {pr['website']}", f"location: {pr['location']}",
           f"linkedin: {pr['linkedin']}", f"email: {pr['email']}", f"on_github_since: {pr['on_github_since']}",
           f"open_to: {pr['open_to']}", f"updated: {DATA['generated']}", "stats:",
           f"  repositories: {C['repositories']}", f"  project_repos: {C['project_repos']}",
           f"  live_systems: {C['live']}",
           f"  commits_total: {t['commits']}", f"  commits_ai_paired_pct: {t['ai_share']}",
           f"  repos_with_ai_pairing: {t['ai_repos']}", f"  active_days: {t['active_days']}",
           f"  window_since: {w['start']}", f"  window_commits: {w['commits']}",
           f"  window_active_days: {w['active_days']}", f"  window_longest_streak_days: {w['longest_streak']}",
           "focus:"]
    out += [f"  - {q(f)}" for f in pr["focus"]]
    out.append("domains:")
    for c in catalog["categories"]:
        act = DATA["category_activity"][c["key"]]
        out += [f"  - name: {q(c['title'])}", f"    repos: {repo_total(c['projects'])}",
                f"    live: {live_total(c['projects'])}", f"    commits: {act['commits']}",
                f"    purpose: {q(c['tagline'])}"]
    out.append("main_stacks:")
    for r in DATA["stack_commits"]["rows"]:
        out.append(f"  - {{stack: {q(r['label'])}, repos: {r['repos']}, commits: {r['value']}}}")
    out.append("career:")
    out.append(f"  headline: {q(CV['headline'])}")
    out.append(f"  location: {q(CV['location'])}")
    out.append(f"  years_experience: {q(CV['years'])}")
    out.append(f"  open_to: {q(CV['open_to'])}")
    out.append("  experience:")
    for e in CV["experience"]:
        out.append(f"    - {{role: {q(e['role'])}, org: {q(e['org'])}, from: {q(e['start'])}, to: {q(e['end'] or 'present')}}}")
    out.append("  education:")
    for e in CV["education"]:
        out.append(f"    - {{degree: {q(e['degree'])}, field: {q(e['field'])}, school: {q(e['school'])}, years: {q(e['start'] + '-' + e['end'])}}}")
    out.append("  certifications:")
    for c in CV["certifications"]:
        out.append(f"    - {{name: {q(c['name'])}, year: {c['year'] or 'null'}}}")
    out.append("  languages: [" + ", ".join(q(f"{x['name']} ({x['level']})") for x in CV["languages"]) + "]")
    out.append("  leadership:")
    for l in CV["leadership"]:
        out.append(f"    - {q(l['role'] + ', ' + l['org'] + ' (' + l['when'] + ')')}")
    out.append("skills:")
    for k in CV["skills"]:
        out.append(f"  {k['area'].lower().replace(' & ', '_').replace(', ', '_').replace(' ', '_')}: {q(k['items'])}")
    seo = CV["seo"]
    out.append("seo_geo_aeo:")
    out += [f"  brands: {seo['brands']}", f"  since: {seo['since']}", f"  markets: {q(seo['markets'])}",
            f"  outcome: {q(seo['growth'])}"]
    out.append("beyond_github:")
    out.append(f"  claude_code_sessions: {BEYOND['sessions']}")
    out.append(f"  sessions_with_non_code_deliverables: {BEYOND['non_code_sessions']}")
    out.append("  categories:")
    for b in BEYOND["categories"]:
        vol = ", ".join(f"{k}: {b[k]}" for k in ("sessions", "designs", "brands") if k in b)
        out.append(f"    - {{name: {q(b['title'])}, {vol}, lives_in: {q(b['lives_in'])}}}")
    out.append("spotlight:")
    out += ['  - {name: "HORUS", what: "Self-hosted, hardened and white-labelled 3D OSINT war-room globe (built on MIT-licensed OSIRIS) inside an AI operations hub", period: "2026-07..2026-12"}',
            '  - {name: "Juno 3D GIS", what: "Map area to glTF 3D model; GeoLibre, QGIS, Unity, npm/CLI, CesiumJS and WordPress front ends", version: "6.29", releases: 289, test_suites: 272}',
            '  - {name: "AI roleplay trainer", what: "Voice conversation practice with lip-synced 3D avatars, coaching reports and a tested knowledge base", version: "1.145", automated_tests: 1442}']
    out.append("featured_work:")
    out += [f"  - {q(tile['title'])}" for tile in GALLERY["tiles"]]
    out.append("ai_in_products:")
    out += [f"  - {q(a)}" for a in pr["ai_in_products"]]
    out.append("top_projects_since_dec_2025:")
    out += [f"  - {{name: {q(r['label'])}, domain: {q(r['tag'])}, commits: {r['value']}}}"
            for r in DATA["top_projects"]["rows"]]
    out += ["note: \"Client names are withheld; most work is private client work under NDA.\"", "```", "", "</details>"]
    return "\n".join(out)


def alt_attr(text):
    return escape(text, {'"': "&quot;"})



def alt_attr(text):
    return escape(text, {'"': "&quot;"})


def pic(name, alt):
    """Theme- and width-aware chart: phones get their own, larger-type drawing."""
    return (f'<p><picture>\n'
            f'  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="assets/m/{name}-dark.svg"/>\n'
            f'  <source media="(max-width: 640px)" srcset="assets/m/{name}-light.svg"/>\n'
            f'  <source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg"/>\n'
            f'  <img width="100%" alt="{alt_attr(alt)}" src="assets/{name}-light.svg"/>\n</picture></p>\n')


def fold(summary, body, extra=""):
    return f'<details>\n<summary>{summary}</summary>\n<br/>\n\n{body}\n\n{extra}</details>\n'


def stacked(rows):
    """One-column table: reads the same on a phone and on a desktop."""
    return "\n".join(["<table>"] + [f'<tr><td width="1200" valign="top">{r}</td></tr>' for r in rows] + ["</table>"])


def readme_hero():
    t = DATA["totals"]
    alt = (f'{DATA["profile"]["name"]}, {CV["headline"]}, {CV["location"]}. {CV["years"]} years, '
           f'{C["repositories"]} repositories, {C["project_repos"]} projects, {C["live"]} live, {fmt(t["commits"])} commits')
    return (f'<picture>\n  <source media="(max-width: 640px)" srcset="assets/m/hero.svg"/>\n'
            f'  <img width="100%" alt="{alt_attr(alt)}" src="assets/hero.svg"/>\n</picture>')


def readme_about():
    t = DATA["totals"]
    return f'''I build the software organisations run on every day: ERPs for government labs, full university systems, courier SaaS,
tills and online stores. Around them I build AI tools that turn meetings, forms and recordings into finished documents,
and 3D tools that turn a map into a model.

- **Now:** CTO &amp; R&amp;D Lead at Newtype (since 2012), and Full Stack &amp; AI Engineer at KOMINA
- **Background:** {CV["years"]} years of shipping, M.T. from Institut Teknologi Bandung
- **Clients in:** {", ".join(CV["markets"][:-1])} and {CV["markets"][-1]}
- **Daily tools:** Laravel, TypeScript and Node, React and Vue, Python, n8n, WordPress, Docker
- **How I work:** {t["ai_share"]}% of my {fmt(t["commits"])} commits were written together with Claude Code, with tests and reviews before anything ships
- **Open to:** {CV["open_to"][0].lower() + CV["open_to"][1:].replace(" · ", ", ")}

<sub>🔒 Most of this is private client work under NDA, so client names are left out. <a href="mailto:auliamuslim@gmail.com">Ask me</a> and I'll walk you through any of it.</sub>'''


def readme_gallery():
    out, row = ["<table>"], []

    def cell(tile, wide):
        img = f'<img width="100%" alt="{alt_attr(tile["title"] + ". " + tile["caption"])}" src="assets/gallery/{tile["img"]}.jpg"/>'
        attrs = ' colspan="2"' if wide else ' width="50%"'
        return (f'<td{attrs} valign="top"><a href="assets/gallery/{tile["img"]}.jpg">{img}</a><br/>'
                f'<b>{escape(tile["title"])}</b><br/><sub>{escape(tile["caption"])}</sub></td>')

    for tile in GALLERY["tiles"]:
        if tile.get("wide"):
            out.append("<tr>" + cell(tile, True) + "</tr>")
            continue
        row.append(cell(tile, False))
        if len(row) == 2:
            out.append("<tr>" + "".join(row) + "</tr>")
            row = []
    assert not row, "gallery tiles must pair up"
    return "\n".join(out + ["</table>"])


def readme_glance():
    t, ns = DATA["totals"], DATA["now_shipping"]
    return "\n".join([
        pic("stats", f'{C["repositories"]} repositories, {fmt(t["commits"])} commits, {t["active_days"]} active days, '
                     f'{C["live"]} systems in production, {t["ai_share"]}% of commits paired with Claude Code'),
        pic("now-shipping", f'Now shipping, last 30 days: {fmt(ns["total"])} commits. Busiest: '
            + "; ".join(f'{r["name"]} {fmt(r["commits"])}' for r in ns["rows"])),
        pic("impact", "Impact highlights: " + "; ".join(f'{i["value"]} {i["label"]} ({i["note"]})' for i in DATA["impact"])),
    ])


def readme_experience():
    exp = CV["experience"]

    def item(e):
        now = " 🟢" if e["end"] is None else ""
        mode = f' · {escape(e["mode"].lower())}' if e.get("mode") else ""
        return (f'<b>{escape(e["role"])}</b>{now}<br/>{escape(e["org"])}{mode} · <sub>{cv_period(e["start"], e["end"])}</sub><br/><br/>'
                + "<br/>".join(f"• {escape(cv_text(h))}" for h in e["highlights"]))

    alt = (f'Career timeline: {len(exp)} roles and {len(CV["education"])} degrees from 2010 to now. '
           + "; ".join(f'{e["role"]}, {e["org"]}, {cv_period(e["start"], e["end"])}' for e in exp))
    return "\n".join([pic("career", alt), stacked([item(e) for e in exp[:4]]) + "\n",
                      fold(f"<b>Earlier roles, {exp[-1]['start'][:4]} to {exp[4]['start'][:4]}</b> <sub>· {len(exp) - 4} more</sub>",
                           stacked([item(e) for e in exp[4:]])),
                      fold("<b>The journey in one picture</b>", pic("timeline", "Journey: " + "; ".join(
                          f'{i["year"]} {i["title"]}: {i["text"]}' for i in DATA["timeline"])))])


def project_rows(projects):
    def item(p):
        n = p.get("count", 1)
        name = f'<a href="{p["url"]}">{escape(p["name"])}</a>' if p.get("url") else escape(p["name"])
        count = f" <sub>×{n}</sub>" if n > 1 else ""
        public = " 🔓" if p.get("public") else ""
        return (f'<b>{name}</b>{count}{public} {status_label(p)}<br/>{escape(p["function"])}.<br/>'
                f'<sub>{escape(p["highlights"])}</sub><br/>{chips(p["stack"])}')
    return stacked([item(p) for p in projects])


def readme_projects(catalog):
    cats = catalog["categories"]
    out = [f"{C['project_repos']} project repositories in {len(cats)} groups. Tap a group to open it. "
           "🟢 is running in production, ⚪ is delivered, internal or in staging, and ×N means sibling repositories.\n",
           pic("universe", "Projects by domain, sized by commits: " + "; ".join(
               f'{r["label"]} {fmt(r["value"])}' for r in DATA["domains"]["rows"]))]
    for c in cats:
        n, live = repo_total(c["projects"]), live_total(c["projects"])
        out.append(fold(f'<b>{c["emoji"]} {escape(c["title"])}</b> <sub>· {n} repos · {live} live · '
                        f'{fmt(DATA["category_activity"][c["key"]]["commits"])} commits</sub>',
                        escape(c["tagline"]) + ".\n\n" + project_rows(c["projects"])))
    collab = catalog["collaborations"]
    out.append(fold(f"<b>🤝 Collaborations &amp; open source</b> <sub>· {len(collab)} repos</sub>", project_rows(collab)))
    hidden = C["repositories"] - C["project_repos"] - 1
    out.append(f"<sub>Not listed: {hidden} version-pinned baselines, forks, archives and empty placeholders.</sub>")
    return "\n".join(out)


def readme_flagships():
    out = []
    for f in FLAGSHIPS:
        live = " 🟢" if f["live"] else ""
        body = (escape(f["what"]) + "\n\n" + "\n".join(f"- {escape(x)}" for x in f["points"])
                + "\n\n" + " ".join(f"<code>{escape(x)}</code>" for x in f["stack"]))
        out.append(fold(f'<b>{f["emoji"]} {escape(f["title"])}</b>{live} <sub>· {escape(f["when"])}</sub>', body))
    return "\n".join(out)


def readme_activity():
    import datetime as dt
    w, grid = DATA["window"], DATA["punchcard"]
    end, bd = dt.date.fromisoformat(w["end"]), dt.date.fromisoformat(w["busiest_day"])
    peak = max(DATA["weekly"], key=lambda x: x["human"] + x["ai"])
    best = max(((d, h) for d in range(7) for h in range(24)), key=lambda q: grid[q[0]][q[1]])
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    more = "\n".join([
        pic("growth", f'Cumulative commits since 1 December 2025, reaching {fmt(w["commits"])}'),
        pic("punchcard", f'Commits by weekday and hour in WIB; busiest slot {days[best[0]]} {best[1]:02d}:00'),
        pic("top-projects", "Most active projects since December 2025: "
            + "; ".join(f'{r["label"]} {fmt(r["value"])}' for r in DATA["top_projects"]["rows"]))])
    return "\n".join([
        f"My own commits plus Claude Code sessions in my repositories, private ones included, from 1 Dec 2025 to "
        f"{end.day} {MONTHS[end.month-1]} {end.year}. Other contributors are left out.\n",
        pic("activity", f'Weekly commits since December 2025, hand-written vs Claude Code: {fmt(w["commits"])} commits, '
                        f'peak week {fmt(peak["human"] + peak["ai"])}'),
        pic("heatmap", f'Daily commit calendar: {w["active_days"]} active days of {w["days"]}, longest streak '
                       f'{w["longest_streak"]} days, busiest day {bd.day} {MONTHS[bd.month-1]} {bd.year} with {w["busiest_count"]} commits'),
        fold("<b>More charts</b> <sub>· momentum, working hours, busiest projects</sub>", more)])


def readme_stack():
    rows = DATA["stack_commits"]["rows"]
    skills = stacked([f'<b>{k["emoji"]} {escape(k["area"])}</b><br/>{escape(k["items"])}' for k in CV["skills"]])
    return "\n".join([
        pic("stack-commits", "Commits per main stack: " + "; ".join(
            f'{r["label"]} {fmt(r["value"])} across {r["repos"]} repo{"s" if r["repos"] != 1 else ""}' for r in rows)),
        fold("<b>🧩 Full skills list</b>", skills),
        fold("<b>📚 Technologies by number of projects</b>", pic("languages", "Project repos using each technology: " + "; ".join(
            f'{r["label"]} {r["value"]}' for r in DATA["languages"]["rows"])))])


def readme_beyond():
    spec = beyond_spec()

    def item(c):
        vol = " · ".join(f"{c[k]} {k}" for k in ("sessions", "designs", "brands") if k in c)
        return f'<b>{c["emoji"]} {escape(c["title"])}</b> <sub>· {vol}</sub><br/>{escape(c["what"])}.<br/><sub>{escape(c["examples"])}</sub>'
    return "\n".join([
        f'Not everything ships as a commit. By mid-October 2026, {BEYOND["non_code_sessions"]} of {BEYOND["sessions"]} Claude Code '
        'sessions had produced something outside GitHub: decks, estimates, guides, compliance studies, server work and content.\n',
        pic("beyond", "Sessions per deliverable type: " + "; ".join(f'{r["label"]} {r["value"]}' for r in spec["rows"])),
        fold("<b>What that work looked like</b>",
             stacked([item(c) for c in sorted(BEYOND["categories"], key=lambda c: -c.get("sessions", 0))]))])


def readme_education():
    out = [f'- **{e["degree"]}**, {escape(e["field"])}, {escape(e["school"])} <sub>({e["start"]}–{e["end"]})</sub>' for e in CV["education"]]
    out += [f'- 🏅 **{escape(l["role"])}**, {escape(l["org"])}: {escape(l["what"])} <sub>({escape(l["when"])})</sub>' for l in CV["leadership"]]
    out.append("- 🗣️ **Languages:** " + ", ".join(f'{x["name"]} ({x["level"]})' for x in CV["languages"]) + "\n")
    groups = {}
    for c in CV["certifications"]:
        groups.setdefault(c["group"], []).append(escape(c["name"]) + (f' <sub>{c["year"]}</sub>' if c["year"] else ""))
    out.append(fold(f'<b>📜 {len(CV["certifications"])} certifications</b>',
                    stacked([f"<b>{escape(g)}</b><br/>" + " · ".join(v) for g, v in groups.items()])))
    return "\n".join(out)


def inject_readme(marker, section):
    path = ROOT / "README.md"
    text = path.read_text()
    start, end = f"<!-- {marker}:START -->", f"<!-- {marker}:END -->"
    a, b = text.index(start) + len(start), text.index(end)
    path.write_text(text[:a] + "\n" + section + "\n" + text[b:])


def main():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import mobile_charts
    catalog = json.loads((ROOT / "data" / "projects.json").read_text())
    (OUT / "m").mkdir(parents=True, exist_ok=True)
    charts = {
        "stats": lambda t, m: stats_card(t), "impact": lambda t, m: impact_wall(t),
        "now-shipping": lambda t, m: now_shipping(t), "timeline": lambda t, m: timeline(t),
        "career": lambda t, m: career(t), "horus": lambda t, m: horus_card(t),
        "universe": lambda t, m: universe(t, m, catalog), "heatmap": heatmap,
        "activity": lambda t, m: activity(t), "growth": lambda t, m: growth(t), "punchcard": lambda t, m: punchcard(t),
        "top-projects": lambda t, m: rank_bars(t, DATA["top_projects"]),
        "stack-commits": lambda t, m: bars(t, DATA["stack_commits"], share=True),
        "languages": lambda t, m: bars(t, DATA["languages"]),
        "beyond": lambda t, m: rank_bars(t, beyond_spec()),
    }
    phone = mobile_charts.build(sys.modules[__name__])
    assert phone.keys() == charts.keys(), phone.keys() ^ charts.keys()
    for name in charts:
        for mode, theme in THEMES.items():
            (OUT / f"{name}-{mode}.svg").write_text(charts[name](theme, mode))
            (OUT / "m" / f"{name}-{mode}.svg").write_text(phone[name](theme, mode))
    (OUT / "hero.svg").write_text(hero_banner())
    (OUT / "m" / "hero.svg").write_text(hero_banner(430, 366, mobile=True))
    (OUT / "banner-footer.svg").write_text(banner_footer())
    print(f"wrote {len(charts)} charts for desktop and phone, light and dark")
    for marker, section in {
        "HERO": readme_hero(), "ABOUT": readme_about(), "GALLERY": readme_gallery(), "GLANCE": readme_glance(),
        "EXPERIENCE": readme_experience(), "PROJECTS": readme_projects(catalog), "FLAGSHIPS": readme_flagships(),
        "HORUS": pic("horus", "HORUS architecture: browser, hub gateway with login and allow-listed routes, 3D globe app, archived AI forecasts"),
        "ACTIVITY": readme_activity(), "STACK": readme_stack(), "BEYOND": readme_beyond(),
        "EDUCATION": readme_education(), "AI-PROFILE": readme_ai_profile(catalog),
    }.items():
        inject_readme(marker, section)
    print("updated README.md")


if __name__ == "__main__":
    main()
