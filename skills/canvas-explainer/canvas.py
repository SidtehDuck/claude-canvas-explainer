"""Build and check Obsidian canvases (JSON Canvas 1.0). Stdlib only.

usage: canvas.py check FILE.canvas...
library: from canvas import Canvas   (see SKILL.md)
"""
import json
import math
import sys
from pathlib import Path

SIDES = {"top", "right", "bottom", "left"}
COLORS = {"1", "2", "3", "4", "5", "6"}
PAD, PAD_TOP = 40, 60


def _line_px(line, w):
    """Estimated rendered height of one markdown line in a node w px wide (Obsidian default theme, 100% zoom)."""
    s = line.strip()
    if not s:
        return 14
    if s.startswith("# "):
        cpl, lh, s = (w - 24) / 15, 50, s[2:]
    elif s.startswith("## "):
        cpl, lh, s = (w - 24) / 12.5, 40, s[3:]
    elif s.startswith("### "):
        cpl, lh, s = (w - 24) / 10.5, 34, s[4:]
    else:
        indent = len(line) - len(line.lstrip())
        cpl, lh = (w - 24 - 12 * indent - (22 if s[:2] in ("- ", "* ") or s[:3].rstrip(".").isdigit() else 0)) / 8.6, 26
    s = s.replace("**", "").replace("`", "")
    return lh * max(1, math.ceil(len(s) / max(cpl, 1)))


def text_height(text, w):
    return int(30 + sum(_line_px(ln, w) for ln in text.split("\n")))


def label_px(label):
    """Width an edge label needs between two side-by-side nodes (it renders centred on the edge, ~11.5 px/char)."""
    return int(11.5 * len(label or "") + 40) if label else 40


def col_for(labels, w=400):
    """Column pitch that fits the longest horizontal edge label between nodes w px wide."""
    return w + max(80, max((label_px(s) for s in labels), default=0))


class Canvas:
    def __init__(self, col=440):
        self.col, self.nodes, self.edges, self._n = col, [], [], 0

    def _id(self, p):
        self._n += 1
        return f"{p}{self._n}"

    def _node(self, d, col, x, y, w, h):
        d.update(x=int(x if x is not None else col * self.col), y=int(y), width=int(w), height=int(h))
        self.nodes.append(d)
        return d

    def text(self, text, col=0, y=0, w=400, h=None, x=None, color=None, id=None):
        d = {"id": id or self._id("n"), "type": "text", "text": text}
        if color:
            d["color"] = color
        return self._node(d, col, x, y, w, h or text_height(text, w))

    def file(self, path, col=0, y=0, w=400, h=300, x=None, color=None, id=None):
        d = {"id": id or self._id("f"), "type": "file", "file": path}
        if color:
            d["color"] = color
        return self._node(d, col, x, y, w, h)

    def group(self, label, children, color=None, pad=PAD, pad_top=PAD_TOP, id=None):
        x0 = min(c["x"] for c in children) - pad; y0 = min(c["y"] for c in children) - pad_top
        x1 = max(c["x"] + c["width"] for c in children) + pad; y1 = max(c["y"] + c["height"] for c in children) + pad
        d = {"id": id or self._id("g"), "type": "group", "label": label, "x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}
        if color:
            d["color"] = color
        self.nodes.insert(0, d)  # groups first so they render underneath
        return d

    def edge(self, a, b, label=None, color=None, sides=None, both=False):
        if sides is None:
            dx = (b["x"] + b["width"] / 2) - (a["x"] + a["width"] / 2)
            dy = (b["y"] + b["height"] / 2) - (a["y"] + a["height"] / 2)
            if abs(dx) * 0.6 >= abs(dy):
                sides = ("right", "left") if dx > 0 else ("left", "right")
            else:
                sides = ("bottom", "top") if dy > 0 else ("top", "bottom")
        e = {"id": self._id("e"), "fromNode": a["id"], "fromSide": sides[0], "toNode": b["id"], "toSide": sides[1]}
        if label:
            e["label"] = label
        if color:
            e["color"] = color
        if both:
            e["fromEnd"] = "arrow"
        self.edges.append(e)
        return e

    def save(self, path):
        groups = [n for n in self.nodes if n["type"] == "group"]
        rest = [n for n in self.nodes if n["type"] != "group"]
        groups.sort(key=lambda g: -g["width"] * g["height"])  # big groups underneath small ones
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps({"nodes": groups + rest, "edges": self.edges}, indent="\t", ensure_ascii=False))
        return path


def _vault_root(p):
    for q in [p.parent, *p.parents]:
        if (q / ".obsidian").is_dir():
            return q
    return None


def _inside(a, g):
    return a["x"] >= g["x"] and a["y"] >= g["y"] and a["x"] + a["width"] <= g["x"] + g["width"] and a["y"] + a["height"] <= g["y"] + g["height"]


def _overlap(a, b):
    return a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"] and a["y"] < b["y"] + b["height"] and b["y"] < a["y"] + a["height"]


def check(path):
    p = Path(path).resolve()
    errs, warns = [], []
    try:
        doc = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError) as e:
        return [f"cannot read: {e}"], []
    nodes, edges = doc.get("nodes", []), doc.get("edges", [])
    ids = [n.get("id") for n in nodes] + [e.get("id") for e in edges]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errs.append(f"duplicate ids: {sorted(map(str, dup))}")
    byid = {n["id"]: n for n in nodes if "id" in n}
    vault = _vault_root(p)
    for n in nodes:
        nid = n.get("id", "?")
        for k in ("x", "y", "width", "height"):
            if not isinstance(n.get(k), int):
                errs.append(f"{nid}: {k} must be an integer")
        t = n.get("type")
        if t not in ("text", "file", "link", "group"):
            errs.append(f"{nid}: bad type {t!r}")
        if n.get("color") and n["color"] not in COLORS and not str(n["color"]).startswith("#"):
            errs.append(f"{nid}: bad color {n['color']!r}")
        if t == "text":
            need = text_height(n.get("text", ""), n.get("width", 400))
            if need > n.get("height", 0) + 10:
                warns.append(f"{nid}: text likely overflows (needs ~{need}px, has {n.get('height')}): {n.get('text', '')[:40]!r}")
        if t == "file":
            if vault is None:
                warns.append(f"{nid}: not inside an Obsidian vault, cannot check file {n.get('file')!r}")
            elif not (vault / n.get("file", "")).exists():
                errs.append(f"{nid}: file not in vault: {n.get('file')!r}")
        if t == "link" and not str(n.get("url", "")).startswith(("http://", "https://")):
            errs.append(f"{nid}: link needs an http(s) url")
    solid = [n for n in nodes if n.get("type") != "group" and all(isinstance(n.get(k), int) for k in ("x", "y", "width", "height"))]
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            if _overlap(a, b):
                errs.append(f"nodes overlap: {a['id']} and {b['id']}")
    groups = [n for n in nodes if n.get("type") == "group"]
    for a in solid:
        for g in groups:
            if _overlap(a, g) and not _inside(a, g):
                warns.append(f"{a['id']} pokes out of group {g.get('label', g['id'])!r}")
    for e in edges:
        eid = e.get("id", "?")
        for end in ("fromNode", "toNode"):
            if e.get(end) not in byid:
                errs.append(f"{eid}: {end} {e.get(end)!r} does not exist")
        for s in ("fromSide", "toSide"):
            if s in e and e[s] not in SIDES:
                errs.append(f"{eid}: bad {s} {e[s]!r}")
        if not e.get("label"):
            warns.append(f"{eid}: edge has no verb label ({e.get('fromNode')} -> {e.get('toNode')})")
        a, b = byid.get(e.get("fromNode")), byid.get(e.get("toNode"))
        if a and b and e.get("label"):
            if {e.get("fromSide"), e.get("toSide")} == {"left", "right"}:
                gap = max(b["x"] - (a["x"] + a["width"]), a["x"] - (b["x"] + b["width"]))
                need = label_px(e["label"])
            elif {e.get("fromSide"), e.get("toSide")} == {"top", "bottom"}:
                gap = max(b["y"] - (a["y"] + a["height"]), a["y"] - (b["y"] + b["height"]))
                need = 60
            else:
                continue
            if gap < need:
                errs.append(f"{eid}: label {e['label']!r} needs ~{need}px between the nodes, has {gap}px (hidden behind them)")
    return errs, warns


def main():
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    bad = 0
    for f in sys.argv[2:]:
        errs, warns = check(f)
        bad += len(errs)
        print(f"{f}: {len(errs)} errors, {len(warns)} warnings")
        for m in errs:
            print("  ERROR", m)
        for m in warns:
            print("  WARN ", m)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
