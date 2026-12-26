"""Render Obsidian canvases to one PDF (one page per canvas), Obsidian dark look.
Firefox (headless screenshot, 2x) + ImageMagick; falls back to a Chromium browser + pdfunite.

usage: canvas_pdf.py OUT.pdf FILE.canvas...
"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from canvas import _vault_root

COL = {"1": "#fb464c", "2": "#e9973f", "3": "#e0de71", "4": "#44cf6e", "5": "#53dfdd", "6": "#a882ff"}
M = 60  # page margin, px
BROWSERS = ["chromium", "google-chrome-stable", "google-chrome", "brave", "brave-browser", "microsoft-edge-stable"]


def md(s):
    out, lst = [], False
    for ln in s.split("\n"):
        t = html.escape(ln.strip())
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"<u>\1</u>", t)
        if t.startswith("- "):
            out.append(("" if lst else "<ul>") + f"<li>{t[2:]}</li>"); lst = True
            continue
        if lst:
            out.append("</ul>"); lst = False
        h = re.match(r"(#{1,3}) (.*)", t)
        out.append(f"<h{len(h.group(1))}>{h.group(2)}</h{len(h.group(1))}>" if h else (f"<p>{t}</p>" if t else ""))
    return "".join(out) + ("</ul>" if lst else "")


def anchor(n, side):
    x, y, w, h = n["x"], n["y"], n["width"], n["height"]
    return {"top": (x + w / 2, y, 0, -1), "bottom": (x + w / 2, y + h, 0, 1),
            "left": (x, y + h / 2, -1, 0), "right": (x + w, y + h / 2, 1, 0)}[side]


def page(path):
    doc = json.loads(Path(path).read_text())
    nodes, edges = doc["nodes"], doc.get("edges", [])
    vault = _vault_root(Path(path).resolve())
    x0 = min(n["x"] for n in nodes) - M; y0 = min(n["y"] for n in nodes) - M - 30
    x1 = max(n["x"] + n["width"] for n in nodes) + M; y1 = max(n["y"] + n["height"] for n in nodes) + M
    W, H = x1 - x0, y1 - y0
    byid = {n["id"]: n for n in nodes}
    parts = []
    for n in nodes:
        c = COL.get(n.get("color"), n.get("color") or "#5a5a5a")
        st = f"left:{n['x'] - x0}px;top:{n['y'] - y0}px;width:{n['width']}px;height:{n['height']}px;--c:{c}"
        if n["type"] == "group":
            parts.append(f'<div class="g" style="{st}"><span>{html.escape(n.get("label", ""))}</span></div>')
        elif n["type"] == "text":
            parts.append(f'<div class="n{" col" if n.get("color") else ""}" style="{st}">{md(n.get("text", ""))}</div>')
        elif n["type"] == "file":
            f = (vault / n["file"]) if vault else Path(n["file"])
            inner = f'<img src="{f.as_uri()}">' if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp") else f"<p>{html.escape(n['file'])}</p>"
            parts.append(f'<div class="n f" style="{st}">{inner}</div>')
        else:
            parts.append(f'<div class="n" style="{st}"><p>{html.escape(n.get("url", ""))}</p></div>')
    svg, labels = [], []
    for e in edges:
        a, b = byid[e["fromNode"]], byid[e["toNode"]]
        ax, ay, adx, ady = anchor(a, e.get("fromSide", "right"))
        bx, by, bdx, bdy = anchor(b, e.get("toSide", "left"))
        k = max(60, min(250, 0.5 * ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5))
        p = [(ax - x0, ay - y0), (ax - x0 + adx * k, ay - y0 + ady * k), (bx - x0 + bdx * k, by - y0 + bdy * k), (bx - x0, by - y0)]
        c = COL.get(e.get("color"), e.get("color") or "#8a8a8a")
        svg.append(f'<path d="M{p[0][0]},{p[0][1]} C{p[1][0]},{p[1][1]} {p[2][0]},{p[2][1]} {p[3][0]},{p[3][1]}" stroke="{c}" fill="none" stroke-width="2.5"/>')
        for end, (px, py), (dx, dy) in (("toEnd", p[3], (bdx, bdy)), ("fromEnd", p[0], (adx, ady))):
            if e.get(end, "arrow" if end == "toEnd" else "none") == "arrow":
                nx, ny = -dy, dx
                q = [(px, py), (px + dx * 14 + nx * 7, py + dy * 14 + ny * 7), (px + dx * 14 - nx * 7, py + dy * 14 - ny * 7)]
                svg.append(f'<polygon points="{" ".join(f"{u},{v}" for u, v in q)}" fill="{c}"/>')
        if e.get("label"):
            mx = (p[0][0] + 3 * p[1][0] + 3 * p[2][0] + p[3][0]) / 8; my = (p[0][1] + 3 * p[1][1] + 3 * p[2][1] + p[3][1]) / 8
            labels.append(f'<div class="l" style="left:{mx}px;top:{my}px">{html.escape(e["label"])}</div>')
    title = html.escape(Path(path).stem)
    return W, H, f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: {W}px {H}px; margin: 0 }}
html,body {{ margin:0; background:#1e1e1e; }}
body {{ width:{W}px; height:{H}px; position:relative; overflow:hidden; font: 15px/1.5 "Noto Sans","DejaVu Sans",sans-serif; color:#dadada;
  background-image: radial-gradient(#3a3a3a 1px, transparent 1px); background-size: 20px 20px; -webkit-print-color-adjust: exact; print-color-adjust: exact }}
.t {{ position:absolute; left:{M}px; top:14px; color:#777; font-size:14px }}
.g {{ position:absolute; box-sizing:border-box; border:2px solid var(--c); border-radius:12px; background:color-mix(in srgb, var(--c) 6%, transparent) }}
.g span {{ position:absolute; top:-30px; left:0; font-size:18px; font-weight:600; color:#dadada }}
.n {{ position:absolute; box-sizing:border-box; border:2px solid var(--c); border-radius:10px; background:#262626; padding:2px 16px; overflow:visible }}
.n.col {{ background:color-mix(in srgb, var(--c) 12%, #262626) }}
.n.f {{ padding:0; overflow:hidden }} .n.f img {{ width:100%; height:100%; object-fit:contain; display:block }}
h1 {{ font-size:26px; margin:10px 0 6px; line-height:1.25 }} h2 {{ font-size:20px; margin:10px 0 4px }} h3 {{ font-size:16.5px; margin:10px 0 4px }}
p {{ margin:4px 0 }} ul {{ margin:4px 0; padding-left:20px }} b {{ color:#fff }}
code {{ background:#333; padding:0 4px; border-radius:4px }}
svg {{ position:absolute; left:0; top:0 }}
.l {{ position:absolute; transform:translate(-50%,-50%); background:#1e1e1e; color:#cfcfcf; padding:2px 8px; font-size:15px; white-space:nowrap; border-radius:4px }}
</style></head><body><div class="t">{title}</div>{''.join(parts)}<svg width="{W}" height="{H}">{''.join(svg)}</svg>{''.join(labels)}</body></html>"""


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, files = Path(sys.argv[1]).resolve(), sys.argv[2:]
    with tempfile.TemporaryDirectory() as td:
        ff = shutil.which("firefox")
        if ff and shutil.which("magick"):
            prof = Path(td) / "prof"; prof.mkdir()
            (prof / "user.js").write_text('user_pref("layout.css.devPixelsPerPx", "2.0");\n')
            pngs = []
            for i, f in enumerate(files):
                W, H, doc = page(f)
                h = Path(td) / f"{i}.html"; h.write_text(doc)
                png = Path(td) / f"{i}.png"
                subprocess.run([ff, "--headless", "--no-remote", "--profile", str(prof), "--screenshot", str(png),
                                f"--window-size={W},{H}", h.as_uri()], check=True, capture_output=True, timeout=180)
                pngs.append(str(png))
            subprocess.run(["magick", *pngs, "-quality", "92", "-compress", "jpeg", "-density", "192", str(out)], check=True)
        else:
            br = next((shutil.which(b) for b in BROWSERS if shutil.which(b)), None)
            if not br:
                sys.exit("need firefox + ImageMagick, or a Chromium browser + pdfunite")
            pdfs = []
            for i, f in enumerate(files):
                _, _, doc = page(f)
                h = Path(td) / f"{i}.html"; h.write_text(doc)
                p = Path(td) / f"{i}.pdf"
                subprocess.run([br, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--no-pdf-header-footer",
                                f"--user-data-dir={td}/cprof", f"--print-to-pdf={p}", h.as_uri()], check=True, capture_output=True, timeout=120)
                pdfs.append(str(p))
            subprocess.run(["pdfunite", *pdfs, str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
