# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["build123d==0.15.0", "pillow", "pymupdf"]
# ///
"""二重管ガラスの STEP と PDF を out/ に作る。単位 mm、管の軸は X。"""
import base64
import io
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import build123d as b
import numpy as np
import pymupdf
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE / "out"
NAME = "PT-G01"

INNER = 85, 2.4   # 内管の外径, 肉厚
OUTER = 100, 2.4  # 外管の外径, 肉厚
LENGTH = 200
STEM = 4, 2       # 吸引管の外径, 内径
STEM_LEN = 6      # 封じ切った後に残る長さ
MUFFLER = 240 / math.pi  # 円周 24 cm
SCALE = 0.5       # 断面図の縮尺

# 図面に書く許容範囲。外管の外径は内側からの足し算で決まるので書かない
BORE = 78, 85
WALL = 2, 3
GAP = 2, 6
LENGTHS = 195, 205
STEM_OD = 3, 5
STEM_LEN_MAX = 10

R1, R2 = INNER[0] / 2 - INNER[1], INNER[0] / 2  # 内管の内面, 外面
R3, R4 = OUTER[0] / 2 - OUTER[1], OUTER[0] / 2  # 外管の内面, 外面
RC = (R2 + R3) / 2                              # ガス層の中心
CAP = ((R4 - R1) - (R3 - R2)) / 2               # 端の厚さ


def build():
    """(ガラス, ガス)"""
    def ring(x0, x1, ra, rb):  # 端が半円の環
        slot = b.Pos((x0 + x1) / 2, (ra + rb) / 2) * b.SlotOverall(x1 - x0, rb - ra)
        return b.revolve(slot, b.Axis.X, 360)

    def rod(x0, x1, d):
        return b.Pos((x0 + x1) / 2, RC) * b.Rot(0, 90, 0) * b.Cylinder(d / 2, x1 - x0)

    end = LENGTH + STEM_LEN - STEM[0] / 2
    gas = ring(CAP, LENGTH - CAP, R2, R3) + rod(LENGTH - CAP - 2, end, STEM[1])
    stem = rod(LENGTH - CAP / 2, end, STEM[0]) + b.Pos(end, RC) * b.Sphere(STEM[0] / 2)
    return ring(0, LENGTH, R1, R4) + stem - gas, gas


def check(step):
    """書き出した STEP を読み直して確かめる"""
    glass = b.import_step(step)
    assert glass.is_valid and len(glass.solids()) == 1
    assert len(glass.shells()) == 2, "ガス層が外とつながっている"  # 外面と空洞の 2 つ
    assert abs(glass.bounding_box().size.X - LENGTH - STEM_LEN) < 0.01
    ray = b.Edge.make_line((LENGTH / 2, 0, 0), (LENGTH / 2, -2 * R4, 0))
    walls = sorted(-v.Y for e in (ray & glass).edges() for v in e.vertices())
    assert np.allclose(walls, [R1, R2, R3, R4], atol=2e-3), walls
    assert MUFFLER < BORE[0]
    for value, (low, high) in ((2 * R1, BORE), (INNER[1], WALL), (OUTER[1], WALL),
                               (R3 - R2, GAP), (LENGTH, LENGTHS), (STEM[0], STEM_OD), (STEM_LEN, (0, STEM_LEN_MAX))):
        assert low <= value <= high


def limits(value, low_high, sign=""):
    low, high = low_high
    return f"min {sign}{low}", f"max {sign}{high}", f"example {sign}{value:.0f}"


def section(glass, gas):
    """寸法を付けた縦断面の SVG"""
    svg = b.ExportSVG(scale=SCALE, margin=1.5)
    for name, weight, line, fill in (("gas", 0.1, "#D65A82", "#FFCDDE"), ("glass", 0.35, "#14283C", "#BEDCF0"),
                                     ("dim", 0.13, "#000000", None), ("text", 0.01, "#000000", "#000000")):
        svg.add_layer(name, line_weight=weight, line_color=b.Color(line), fill_color=fill and b.Color(fill))
    svg.add_layer("center", line_weight=0.13, line_type=b.LineType.CENTER)
    u = 1 / SCALE  # 紙の上の 1 mm

    def line(*pts, layer="dim"):
        for p, q in zip(pts, pts[1:]):
            svg.add_shape(b.Edge.make_line(p, q), layer)

    def text(x, y, *lines, align=b.Align.MIN):  # y は 1 行目の高さ
        for i, s in enumerate(lines):
            label = b.Text(s, 3.2 * u, font="Arial", align=(align, b.Align.CENTER))
            svg.add_shape(b.Pos(x, y - 4.6 * u * i) * label, "text")

    def arrow(x, y, dx, dy):  # (x, y) を指し、(dx, dy) 側に伸びる
        a, w = 2.2 * u, 0.4 * u
        pts = (x, y), (x + a * dx - w * dy, y + a * dy + w * dx), (x + a * dx + w * dy, y + a * dy - w * dx)
        svg.add_shape(b.make_face(b.Polyline(*pts, close=True)), "text")

    def leader(x, y, ty, *lines):
        arrow(x, y, 0, math.copysign(1, ty - y))
        line((x, y), (x, ty), (x + 2 * u, ty))
        text(x + 3 * u, ty, *lines)

    svg.add_shape(b.section(gas, b.Plane.XY), "gas")
    svg.add_shape(b.section(glass, b.Plane.XY), "glass")
    line((3 * u, 0), (LENGTH + 8 * u, 0), layer="center")

    x = -10 * u  # 内径
    for s in (1, -1):
        line((-u, s * R1), (x - u, s * R1))
        line((x, s * R1), (x, s * 7.5 * u))
        arrow(x, s * R1, 0, -s)
    text(x, 4.6 * u, *limits(2 * R1, BORE, "Ø"), align=b.Align.CENTER)

    y, mid = -R4 - 8 * u, LENGTH / 2  # 長さ
    for s, end in ((1, 0), (-1, LENGTH)):
        line((end, -R4 - u), (end, y - u))
        line((end, y), (mid - s * 13 * u, y))
        arrow(end, y, s, 0)
    text(mid, y + 4.6 * u, *limits(LENGTH, LENGTHS), align=b.Align.CENTER)

    x = LENGTH + 5 * u  # ガス層。狭いので外側から矢印で挟む
    for s, edge in ((1, -R2), (-1, -R3)):
        line((LENGTH - CAP - 3, edge), (x + 1.2 * u, edge))
        line((x, edge), (x, edge + s * 6 * u))
        arrow(x, edge, 0, s)
    text(x + 3 * u, -RC + 6.9 * u, "Gas gap", *limits(R3 - R2, GAP))

    x = 15 * u
    leader(x, R4, R4 + 7 * u, f"Outer tube example Ø{OUTER[0]}")
    leader(x, R1, R1 - 8 * u, f"Glass wall min {WALL[0]}, max {WALL[1]}")
    leader(LENGTH + 3, RC - STEM[0] / 2, RC - 11 * u, "Sealed exhaust tube",
           "min Ø{}, max Ø{}, example Ø{}".format(*STEM_OD, STEM[0]),
           f"length max {STEM_LEN_MAX}, example {STEM_LEN}")

    buf = io.BytesIO()
    svg.write(buf)
    text = buf.getvalue().decode()
    return text[text.index("<svg"):]


def picture(solids, width=1100):
    """斜視図を z バッファで描き、HTML に埋め込める形で返す"""
    view = np.array([0.48, 0.36, 0.8])  # 右, 上, 手前から見る向き
    view /= np.linalg.norm(view)
    right = np.cross([0, 1, 0], view)
    right /= np.linalg.norm(right)
    axes = np.stack([right, np.cross(view, right), view], 1)
    points, colors = [], []
    for solid, color in zip(solids, ((150, 198, 226), (246, 120, 160))):
        vertices, triangles = solid.tessellate(0.2, 0.15)
        p = np.array([tuple(v) for v in vertices])[np.array(triangles)]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        front = n @ view > 0  # 裏を向いた面は描かない
        p, n = p[front], n[front]
        points.append(p @ axes)
        colors.append((0.55 + 0.45 * np.abs(n @ [0.25, 0.7, 0.67]))[:, None] * color)
    points, colors = np.concatenate(points), np.concatenate(colors)
    low, high = points[..., :2].min((0, 1)), points[..., :2].max((0, 1))
    zoom = (width - 20) / (high - low)[0]
    points[..., :2] = (points[..., :2] - low) * zoom + 10
    height = int((high - low)[1] * zoom + 20)

    image, depth = np.full((height, width, 3), 255.0), np.full((height, width), -np.inf)
    for (p, q, r), color in zip(points, colors):
        x0, y0 = np.min((p, q, r), 0)[:2].astype(int)
        x1, y1 = np.max((p, q, r), 0)[:2].astype(int) + 2
        (ax, ay, az), (bx, by, bz) = q - p, r - p
        det = ax * by - bx * ay
        if abs(det) < 1e-9:
            continue
        y, x = np.mgrid[y0:y1, x0:x1]
        x, y = x - p[0], y - p[1]
        s, t = (x * by - bx * y) / det, (ax * y - x * ay) / det
        z = p[2] + s * az + t * bz
        hit = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6) & (z > depth[y0:y1, x0:x1])
        depth[y0:y1, x0:x1][hit] = z[hit]
        image[y0:y1, x0:x1][hit] = color
    buf = io.BytesIO()
    Image.fromarray(image[::-1].astype("uint8")).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def print_pdf(pdf, **values):
    """sheet.html の {{名前}} を埋めて、ブラウザで PDF にする"""
    html = (HERE / "sheet.html").read_text(encoding="utf8")
    for key, value in values.items():
        html = html.replace("{{" + key + "}}", value)
    browsers = [shutil.which(n) for n in ("chrome", "google-chrome", "chromium", "msedge")] + [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    browser = next((p for p in browsers if p and Path(p).exists()), None) or sys.exit("Chrome か Edge が必要")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = Path(tmp, "sheet.html")
        page.write_text(html, encoding="utf8")
        subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/browser",
                        f"--print-to-pdf={pdf}", page.as_uri()], check=True, capture_output=True, timeout=60)
    doc = pymupdf.open(pdf)
    assert len(doc) == 1
    length = SCALE * LENGTH * 72 / 25.4  # 紙の上での管の長さ
    assert any(abs(d["rect"].width - length) < 0.6 for d in doc[0].get_drawings()), "縮尺が合わない"


def main():
    OUT.mkdir(exist_ok=True)
    solids = glass, gas = build()
    b.export_step(glass, OUT / f"{NAME}.step")
    check(OUT / f"{NAME}.step")
    back = b.Pos(0, 0, -500) * b.Box(1000, 1000, 1000)  # 奥の半分
    (OUT / f"{NAME}.pdf").unlink(missing_ok=True)
    print_pdf(OUT / f"{NAME}.pdf", NAME=NAME, SCALE=f"1:{1 / SCALE:g}", SVG=section(glass, gas),
              WHOLE=picture([glass]), HALF=picture([s & back for s in solids]))


if __name__ == "__main__":
    main()
