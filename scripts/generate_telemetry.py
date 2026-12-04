#!/usr/bin/env python3
"""Generate dual-theme (dark/light) Language Radar SVGs from GitHub repo language bytes.
Stdlib only; zero external image dependencies.
"""
from __future__ import annotations

import json
import math
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE_PATH = ROOT / "scripts" / "lang_baseline.json"
ASSETS = ROOT / "assets"

THEMES = {
    "dark": {
        "bg": "#080D19",
        "surface": "#111C30",
        "border": "#1E293B",
        "grid": "#1E293B",
        "spoke": "#17253B",
        "title": "#F8FAFC",
        "sub": "#94A3B8",
        "label": "#E2E8F0",
        "accent": "#22D3EE",
        "fill": "#22D3EE",
        "dot": "#3B82F6",
    },
    "light": {
        "bg": "#FFFFFF",
        "surface": "#F8FAFC",
        "border": "#E2E8F0",
        "grid": "#E2E8F0",
        "spoke": "#CBD5E1",
        "title": "#0F172A",
        "sub": "#475569",
        "label": "#1E293B",
        "accent": "#0284C7",
        "fill": "#0EA5E9",
        "dot": "#2563EB",
    },
}


def fetch_github_languages(user: str, token: str | None) -> dict[str, int]:
    if not token:
        return {}
    headers = {"User-Agent": "akhouriprakhar-telemetry", "Authorization": f"Bearer {token}"}
    req = urllib.request.Request(f"https://api.github.com/user/repos?per_page=100&affiliation=owner", headers=headers)
    totals: dict[str, int] = {}
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            repos = json.loads(resp.read().decode())
        for repo in repos:
            lreq = urllib.request.Request(repo["languages_url"], headers=headers)
            with urllib.request.urlopen(lreq, timeout=10) as lresp:
                for lang, count in json.loads(lresp.read().decode()).items():
                    totals[lang] = totals.get(lang, 0) + count
    except Exception:
        return {}
    return totals


def render_radar(langs: list[tuple[str, int]], total_bytes: int, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 440, 290
    cx, cy, r_max = 155, 162, 82
    n = len(langs)
    max_val = max(v for _, v in langs) or 1

    # Grid rings
    rings = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        r = r_max * frac
        pts = []
        for i in range(n):
            ang = -math.pi / 2 + 2 * math.pi * i / n
            pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
        rings.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="{t["grid"]}" stroke-width="1" />')

    # Spokes & axis labels
    spokes = []
    axis_labels = []
    poly_pts = []
    dots = []
    for i, (name, val) in enumerate(langs):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        x_end = cx + r_max * math.cos(ang)
        y_end = cy + r_max * math.sin(ang)
        spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="{t["spoke"]}" stroke-width="1" />')

        # Normalized visual radius (sqrt scaling so smaller languages stay legible)
        ratio = math.sqrt(val / max_val)
        px = cx + (r_max * max(0.18, ratio)) * math.cos(ang)
        py = cy + (r_max * max(0.18, ratio)) * math.sin(ang)
        poly_pts.append(f"{px:.1f},{py:.1f}")
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{t["dot"]}" stroke="{t["bg"]}" stroke-width="1.2" />')

        lx = cx + (r_max + 18) * math.cos(ang)
        ly = cy + (r_max + 18) * math.sin(ang) + 4
        anchor = "middle"
        if math.cos(ang) > 0.25:
            anchor = "start"
        elif math.cos(ang) < -0.25:
            anchor = "end"
        axis_labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" fill="{t["label"]}" font-size="10.5" font-weight="600" class="mono">{name}</text>'
        )

    # Right-hand breakdown list
    bars = []
    bar_colors = ["#3B82F6", "#22D3EE", "#F59E0B", "#A78BFA", "#10B981", "#EC4899"]
    for idx, (name, val) in enumerate(langs):
        pct = (val / total_bytes * 100) if total_bytes else 0
        y = 82 + idx * 32
        col = bar_colors[idx % len(bar_colors)]
        bw = max(6, min(115, pct * 2.8))
        bars.append(
            f'<text x="295" y="{y}" fill="{t["label"]}" font-size="11" font-weight="600" class="sans">{name}</text>'
            f'<text x="418" y="{y}" text-anchor="end" fill="{t["sub"]}" font-size="10.5" class="mono">{pct:.1f}%</text>'
            f'<rect x="295" y="{y + 6}" width="123" height="5" rx="2.5" fill="{t["surface"]}" />'
            f'<rect x="295" y="{y + 6}" width="{bw:.1f}" height="5" rx="2.5" fill="{col}" />'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Language Distribution Radar">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  </style>
  <rect width="{w}" height="{h}" rx="12" fill="{t["bg"]}" />
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.25" stroke="{t["border"]}" stroke-width="1.5" fill="none" />
  <text x="20" y="28" fill="{t["accent"]}" font-size="10" font-weight="700" class="mono" letter-spacing="0.08em">LANGUAGE TELEMETRY</text>
  <text x="20" y="47" fill="{t["title"]}" font-size="15" font-weight="700" class="sans">Codebase Distribution (11 Repos)</text>
  {"".join(rings)}
  {"".join(spokes)}
  <polygon points="{" ".join(poly_pts)}" fill="{t["fill"]}" fill-opacity="0.22" stroke="{t["accent"]}" stroke-width="2" />
  {"".join(dots)}
  {"".join(axis_labels)}
  {"".join(bars)}
</svg>'''


def main() -> None:
    baseline = json.loads(BASELINE_PATH.read_text())
    live = fetch_github_languages("akhouriprakhar", os.environ.get("CARDS_TOKEN") or os.environ.get("GITHUB_TOKEN"))
    data = live if sum(live.values()) > sum(baseline.values()) else baseline
    if live and sum(live.values()) > sum(baseline.values()):
        BASELINE_PATH.write_text(json.dumps(data, indent=2) + "\n")

    total = sum(data.values())
    top6 = sorted(data.items(), key=lambda x: -x[1])[:6]

    for theme in ("dark", "light"):
        svg = render_radar(top6, total, theme)
        (ASSETS / f"lang-radar-{theme}.svg").write_text(svg)
        print(f"Wrote assets/lang-radar-{theme}.svg")


if __name__ == "__main__":
    main()
