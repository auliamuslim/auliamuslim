"""Phone versions of the profile charts.

The desktop charts are 860px wide, so their labels shrink to about 4px on a phone.
These are drawn 430px wide with larger type and stacked layouts, and the README
serves them through <source media="(max-width: 640px)">.
"""
import datetime as dt
import math

W = 430
PAD = 20


def build(base):
    """Return {chart name: function(theme, mode)} using the helpers of the main renderer."""
    b = base
    esc, fmt, MONTHS = b.escape, b.fmt, b.MONTHS
    DATA, CV = b.DATA, b.CV

    def svg(height, body, t, title):
        return b.svg(height, body, t, title, width=W)

    def head(t, title, sub, y=36):
        out = [f'<text x="{PAD}" y="{y}" font-size="19" font-weight="700">{esc(line)}</text>'
               .replace(f'y="{y}"', f'y="{y + 23 * i}"') for i, line in enumerate(b.wrap(title, 38))]
        y += 23 * (len(out) - 1) + 24
        for i, line in enumerate(b.wrap(sub, 52)):
            out.append(f'<text x="{PAD}" y="{y + 18 * i}" font-size="13.5" class="m">{esc(line)}</text>')
        return out, y + 18 * (len(b.wrap(sub, 52)) - 1) + 20

    def card(t, x, y, w, h):
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="12" fill="{t["track"]}" stroke="{t["border"]}"/>'

    def stats(t, mode):
        gap, h = 12, 96
        w = (W - 2 * PAD - gap) / 2
        out = []
        tiles = DATA["tiles"]
        order = [tiles[1], tiles[3], tiles[0], tiles[4]]
        for i, tile in enumerate(order):
            x, y = PAD + (i % 2) * (w + gap), 20 + (i // 2) * (h + gap)
            color = t["s2"] if tile.get("accent") else t["s1"]
            out += [card(t, x, y, w, h), f'<rect x="{x+16:.1f}" y="{y+16}" width="22" height="4" rx="2" fill="{color}"/>',
                    f'<text x="{x+16:.1f}" y="{y+54}" font-size="30" font-weight="700">{esc(tile["value"])}</text>',
                    f'<text x="{x+16:.1f}" y="{y+77}" font-size="14" class="m">{esc(tile["label"])}</text>']
        return svg(20 + 2 * (h + gap) + 8, "\n".join(out), t, "Portfolio at a glance")

    def impact(t, mode):
        out, top = head(t, "Impact highlights", "Measured from the repositories")
        gap, h = 12, 104
        w = (W - 2 * PAD - gap) / 2
        for i, it in enumerate(DATA["impact"]):
            x, y = PAD + (i % 2) * (w + gap), top + (i // 2) * (h + gap)
            out += [card(t, x, y, w, h),
                    f'<text x="{x+14:.1f}" y="{y+38}" font-size="27" font-weight="700">{esc(it["value"])}</text>',
                    f'<text x="{x+14:.1f}" y="{y+60}" font-size="14" font-weight="700">{esc(it["label"])}</text>']
            for k, line in enumerate(b.wrap(it["note"], 26)[:2]):
                out.append(f'<text x="{x+14:.1f}" y="{y+78+k*15}" font-size="12.5" class="m">{esc(line)}</text>')
        return svg(top + math.ceil(len(DATA["impact"]) / 2) * (h + gap) + 8, "\n".join(out), t, "Impact highlights")

    def shipping(t, mode):
        ns = DATA["now_shipping"]
        out, top = head(t, "Now shipping", f'{fmt(ns["total"])} commits in the last 30 days, four busiest projects')
        h, vmax = 88, max(max(r["daily"]) for r in ns["rows"]) or 1
        for i, r in enumerate(ns["rows"]):
            y = top + i * (h + 10)
            out.append(card(t, PAD, y, W - 2 * PAD, h))
            for k, line in enumerate(b.wrap(r["name"], 27)[:2]):
                out.append(f'<text x="{PAD+14}" y="{y+26+k*18}" font-size="14.5" font-weight="700">{esc(line)}</text>')
            out.append(f'<text x="{PAD+14}" y="{y+h-14}" font-size="13" class="m">{esc(r["tag"])}</text>')
            out.append(f'<text x="{W-PAD-14}" y="{y+30}" font-size="22" font-weight="700" text-anchor="end">{fmt(r["commits"])}</text>')
            x0, slot, base_y = W - PAD - 14 - 120, 4, y + h - 14
            for k, v in enumerate(r["daily"]):
                if v:
                    bh = max(2, 30 * v / vmax)
                    out.append(f'<rect class="col" x="{x0+k*slot}" y="{base_y-bh:.1f}" width="3" height="{bh:.1f}" rx="1" fill="{t["s1"]}"/>')
            out.append(f'<line x1="{x0}" x2="{x0+120}" y1="{base_y+.5}" y2="{base_y+.5}" stroke="{t["grid"]}"/>')
        return svg(top + len(ns["rows"]) * (h + 10) + 10, "\n".join(out), t, "Now shipping")

    def journey(t, mode):
        out, y = head(t, f'The journey: {CV["years"]} years', "From an informatics diploma to AI-native engineering")
        y += 10
        items = DATA["timeline"]
        body = []
        first = y
        for it in items:
            color = t["s2"] if it.get("accent") == "ai" else t["s1"]
            last = y
            body += [f'<circle cx="{PAD+8}" cy="{y}" r="8" fill="{t["bg"]}" stroke="{color}" stroke-width="2"/>',
                     f'<circle cx="{PAD+8}" cy="{y}" r="3.5" fill="{color}"/>',
                     f'<text x="{PAD+30}" y="{y+5}" font-size="15.5" font-weight="700">{it["year"]} · {esc(it["title"])}</text>']
            lines = b.wrap(it["text"], 47)
            for k, line in enumerate(lines):
                body.append(f'<text x="{PAD+30}" y="{y+26+k*18}" font-size="13.5" class="m">{esc(line)}</text>')
            y += 26 + 18 * len(lines) + 16
        out.append(f'<line x1="{PAD+8}" x2="{PAD+8}" y1="{first}" y2="{last}" stroke="{t["border"]}" stroke-width="2"/>')
        return svg(y, "\n".join(out + body), t, "The journey")

    def bars(t, spec, sub=None, limit=None):
        out, y = head(t, spec["title"], spec["subtitle"])
        rows = spec["rows"][:limit]
        vmax = max(r["value"] for r in rows)
        for r in rows:
            label = r["label"] if len(r["label"]) <= 36 else r["label"][:35] + "…"
            out.append(f'<text x="{PAD}" y="{y+14}" font-size="14" font-weight="600">{esc(label)}</text>')
            out.append(f'<text x="{W-PAD}" y="{y+14}" font-size="14" font-weight="700" text-anchor="end">{fmt(r["value"])}</text>')
            out.append(f'<rect x="{PAD}" y="{y+22}" width="{W-2*PAD}" height="8" rx="4" fill="{t["soft"]}"/>')
            out.append(f'<path class="bar" d="{b.bar_path(PAD, y+22, max(5, (W-2*PAD)*r["value"]/vmax), 8)}" fill="{t["s1"]}"/>')
            y += 44
        return svg(y + 8, "\n".join(out), t, spec["title"])

    def weekly(t, mode):
        weeks = DATA["weekly"]
        out, top = head(t, "Weekly commits, Dec 2025 to now",
                        f'{fmt(DATA["window"]["commits"])} commits across every repository')
        lx = PAD
        for color, lab in ((t["s1"], "Hand-written"), (t["s2"], "AI pair (Claude Code)")):
            out.append(f'<rect x="{lx}" y="{top-6}" width="14" height="4" rx="2" fill="{color}"/>')
            out.append(f'<text x="{lx+20}" y="{top}" font-size="13" class="m">{lab}</text>')
            lx += 20 + 7.4 * len(lab) + 22
        left, y0, ph = 52, top + 28, 190
        pw, base_y = W - left - PAD, y0 + ph
        totals = [w["human"] + w["ai"] for w in weeks]
        ymax, n = b.nice_top(max(totals) * 1.05), len(weeks)
        X = lambda i: left + pw * i / (n - 1)
        Y = lambda v: base_y - ph * v / ymax
        for k in range(0, 5, 2):
            v = ymax * k / 4
            out.append(f'<line x1="{left}" x2="{W-PAD}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{t["grid"]}"/>')
            out.append(f'<text x="{left-8}" y="{Y(v)+5:.1f}" font-size="13" class="m" text-anchor="end">{b.compact(v)}</text>')
        labs = [(i, w["label"]) for i, w in enumerate(weeks) if w.get("label")]
        for i, lab in labs[::3]:
            out.append(f'<text x="{X(i):.1f}" y="{base_y+21}" font-size="13" class="m" text-anchor="{"start" if i == 0 else "middle"}">{esc(lab)}</text>')
        hum = b.mono_segments([(X(i), Y(w["human"])) for i, w in enumerate(weeks)])
        tot = b.mono_segments([(X(i), Y(v)) for i, v in enumerate(totals)])
        out += [f'<path d="{b.seg_path(hum)}L{X(n-1):.1f} {base_y}L{X(0):.1f} {base_y}Z" fill="{t["s1"]}" fill-opacity=".16"/>',
                f'<path d="{b.seg_path(tot)}{b.seg_path_rev(hum)}Z" fill="{t["s2"]}" fill-opacity=".16"/>',
                f'<path d="{b.seg_path(hum)}" fill="none" stroke="{t["s1"]}" stroke-width="2"/>',
                f'<path d="{b.seg_path(tot)}" fill="none" stroke="{t["s2"]}" stroke-width="2"/>',
                f'<line x1="{left}" x2="{W-PAD}" y1="{base_y}" y2="{base_y}" stroke="{t["border"]}"/>']
        pk = max(range(n), key=totals.__getitem__)
        out.append(f'<circle cx="{X(pk):.1f}" cy="{Y(totals[pk]):.1f}" r="5" fill="{t["s2"]}" stroke="{t["bg"]}" stroke-width="2"/>')
        out.append(f'<text x="{X(pk)-10:.1f}" y="{Y(totals[pk])+3:.1f}" font-size="13.5" font-weight="700" text-anchor="end">peak {fmt(totals[pk])}</text>')
        return svg(base_y + 38, "\n".join(out), t, "Weekly commits")

    def momentum(t, mode):
        start = dt.date.fromisoformat(DATA["window"]["start"])
        cum, run = [], 0
        for v in DATA["daily"]:
            run += v
            cum.append(run)
        n = len(cum)
        out, top = head(t, "Momentum: cumulative commits", f"{fmt(run)} since Dec 2025, {round(run / n)} a day on average")
        left, ph = 52, 180
        y0 = top + 12
        pw, base_y = W - left - PAD - 6, y0 + ph
        ymax = b.nice_top(run * 1.05)
        X = lambda i: left + pw * i / (n - 1)
        Y = lambda v: base_y - ph * v / ymax
        for k in range(0, 5, 2):
            v = ymax * k / 4
            out.append(f'<line x1="{left}" x2="{W-PAD}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{t["grid"]}"/>')
            out.append(f'<text x="{left-8}" y="{Y(v)+5:.1f}" font-size="13" class="m" text-anchor="end">{b.compact(v)}</text>')
        for i in range(n):
            d = start + dt.timedelta(days=i)
            if d.day == 1 and d.month % 3 == 0:
                lab = MONTHS[d.month - 1] + (" '25" if i == 0 else "")
                out.append(f'<text x="{X(i):.1f}" y="{base_y+21}" font-size="13" class="m" text-anchor="{"start" if i == 0 else "middle"}">{lab}</text>')
        line = "M" + "L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(cum))
        out += [f'<path d="{line}L{X(n-1):.1f} {base_y}L{X(0):.1f} {base_y}Z" fill="{t["s1"]}" fill-opacity=".14"/>',
                f'<path d="{line}" fill="none" stroke="{t["s1"]}" stroke-width="2.2"/>',
                f'<circle cx="{X(n-1):.1f}" cy="{Y(run):.1f}" r="5" fill="{t["s1"]}" stroke="{t["bg"]}" stroke-width="2"/>',
                f'<line x1="{left}" x2="{W-PAD}" y1="{base_y}" y2="{base_y}" stroke="{t["border"]}"/>',
                f'<text x="{X(n-1)-12:.1f}" y="{Y(run)+2:.1f}" font-size="16" font-weight="700" text-anchor="end">{fmt(run)}</text>']
        return svg(base_y + 38, "\n".join(out), t, "Momentum")

    def heat(t, mode):
        days, ramp = DATA["daily"], b.HEAT[mode]
        start = dt.date.fromisoformat(DATA["window"]["start"])
        nz = sorted(v for v in days if v)
        q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
        cols, step = 26, 15
        weeks = math.ceil(len(days) / 7)
        first = max(0, weeks - cols)
        w = DATA["window"]
        out, top = head(t, "Daily commits, last six months",
                        f'Active {w["active_days"]} of {w["days"]} days since Dec 2025, longest streak {w["longest_streak"]} days')
        y0, last = top + 14, None
        for i in range(first * 7, len(days)):
            d = start + dt.timedelta(days=i)
            x, y = PAD + (i // 7 - first) * step, y0 + d.weekday() * step
            if d.weekday() == 0 and d.month != last:
                if x < W - 50 and not (i // 7 == first and d.day > 14):
                    out.append(f'<text x="{x}" y="{y0-7}" font-size="12.5" class="m">{MONTHS[d.month-1]}</text>')
                last = d.month
            lvl = 0 if not days[i] else 1 + sum(days[i] > c for c in q)
            out.append(f'<rect x="{x}" y="{y}" width="12.5" height="12.5" rx="2.5" fill="{ramp[lvl]}"/>')
        gy = y0 + 7 * step + 12
        out.append(f'<text x="{PAD}" y="{gy+11}" font-size="12.5" class="m">Less</text>')
        for k in range(5):
            out.append(f'<rect x="{PAD+36+k*step}" y="{gy}" width="12.5" height="12.5" rx="2.5" fill="{ramp[k]}"/>')
        out.append(f'<text x="{PAD+36+5*step+4}" y="{gy+11}" font-size="12.5" class="m">More</text>')
        return svg(gy + 32, "\n".join(out), t, "Daily commits")

    def punch(t, mode):
        grid = DATA["punchcard"]
        hours = [[sum(r[h:h + 2]) for h in range(0, 24, 2)] for r in grid]
        vmax = max(map(max, hours))
        out, top = head(t, "When I ship", "Commits by weekday and two-hour slot, local time (UTC+7)")
        x0, cw, rh = 64, (W - 64 - PAD) / 12, 30
        y0 = top + 26
        for h in range(0, 24, 6):
            out.append(f'<text x="{x0+(h/2+.5)*cw:.1f}" y="{y0-18}" font-size="13" class="m" text-anchor="middle">{h:02d}:00</text>')
        for d, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            y = y0 + d * rh
            out.append(f'<text x="{x0-12}" y="{y+5}" font-size="13" class="m" text-anchor="end">{name}</text>')
            out.append(f'<line x1="{x0}" x2="{W-PAD}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>')
            for h, v in enumerate(hours[d]):
                if v:
                    out.append(f'<circle cx="{x0+(h+.5)*cw:.1f}" cy="{y}" r="{max(1.8, 12.5*math.sqrt(v/vmax)):.1f}" fill="{t["s1"]}"/>')
        return svg(y0 + 7 * rh, "\n".join(out), t, "When I ship")

    def horus(t, mode):
        out, y = head(t, "HORUS: how it fits together", "Architecture sketch. The live system sits behind an admin login.")
        steps = [("1 · Browser", "An analyst opens the war room inside the hub", t["muted"]),
                 ("2 · Hub gateway", "Login and role check, allow-listed API routes only", t["s1"]),
                 ("3 · HORUS app", "3D globe on open-source OSIRIS (MIT), white-labelled", t["s1"]),
                 ("4 · AI forecasts", "Every run archived, repaired and comparable", t["s2"])]
        for i, (title, text, color) in enumerate(steps):
            out += [card(t, PAD, y, W - 2 * PAD, 70), f'<rect x="{PAD}" y="{y+16}" width="4" height="38" rx="2" fill="{color}"/>',
                    f'<text x="{PAD+18}" y="{y+29}" font-size="15.5" font-weight="700">{esc(title)}</text>',
                    f'<text x="{PAD+18}" y="{y+51}" font-size="13" class="m">{esc(text)}</text>']
            if i < 3:
                out.append(f'<path d="M{W/2-6} {y+74}h12l-6 8z" fill="{t["muted"]}"/>')
            y += 86
        return svg(y, "\n".join(out), t, "HORUS architecture")

    def career(t, mode):
        out, y = head(t, "Career timeline", "Work in red, education in gray, 2010 to 2027")
        end = dt.date.fromisoformat(DATA["window"]["end"])
        now = end.year + (end.month - 1) / 12
        X = lambda yr: PAD + (W - 2 * PAD) * (yr - 2010) / 17
        for yr in (2010, 2015, 2020, 2025):
            out.append(f'<text x="{X(yr):.1f}" y="{y+6}" font-size="13" class="m" text-anchor="{"start" if yr == 2010 else "middle"}">{yr}</text>')
        y += 18
        rows = [(e["role"], e, False) for e in CV["experience"]] + [(e["degree"], e, True) for e in CV["education"]]
        top = y
        for name, e, edu in rows:
            a, z = b.year_of(e["start"], now, edu), b.year_of(e["end"], now, edu)
            color = t["edu"] if edu else t["s1"]
            label = name if len(name) <= 50 else name[:49] + "…"
            out += [f'<text x="{PAD}" y="{y+16}" font-size="13.5" font-weight="600">{esc(label)}</text>',
                    f'<rect x="{PAD}" y="{y+24}" width="{W-2*PAD}" height="7" rx="3.5" fill="{t["track"]}"/>',
                    f'<rect class="bar" x="{X(a):.1f}" y="{y+24}" width="{max(6, X(z)-X(a)):.1f}" height="7" rx="3.5" fill="{color}"/>']
            y += 42
        return svg(y + 10, "\n".join(out), t, "Career timeline")

    def universe(t, mode):
        spec = dict(DATA["domains"], title="Projects by domain",
                    subtitle=f'Commits per domain, {b.C["project_repos"]} project repositories')
        return bars(t, spec)

    return {
        "stats": stats, "impact": impact, "now-shipping": shipping, "timeline": journey, "activity": weekly,
        "growth": momentum, "heatmap": heat, "punchcard": punch, "horus": horus, "career": career, "universe": universe,
        "top-projects": lambda t, m: bars(t, DATA["top_projects"]),
        "stack-commits": lambda t, m: bars(t, dict(DATA["stack_commits"], title="Commits by main stack")),
        "languages": lambda t, m: bars(t, DATA["languages"]),
        "beyond": lambda t, m: bars(t, dict(b.beyond_spec(), title="Work that lives outside GitHub")),
    }


def hero(base):
    return base.hero_banner(W, 372, mobile=True)
