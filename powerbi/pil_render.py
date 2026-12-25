"""Draw the page backgrounds (sidebar, cards, icon tiles, cover) as 2560 x 1440 PNG files with Pillow.

Light on memory (about 30 MB), no browser. Coordinates are the 1280 x 720 page grid; the output is drawn at 2x, so Power BI
shows it sharp when it scales the image to the page. Lucide icons (24 x 24 outline SVG: path, rect, circle, line) are read from
powerbi/icons and stroked at the requested size.
"""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

K = 2  # output pixels per page pixel
FONTS = {"regular": "C:/Windows/Fonts/segoeui.ttf", "bold": "C:/Windows/Fonts/segoeuib.ttf"}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _arc(x1, y1, rx, ry, phi, fa, fs, x2, y2, steps=20):
    """SVG elliptical arc (implementation notes F.6.5) to a list of points after (x1, y1)."""
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    rx, ry, ph = abs(rx), abs(ry), math.radians(phi)
    c, s_ = math.cos(ph), math.sin(ph)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = c * dx + s_ * dy, -s_ * dx + c * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0, num / den)) * (-1 if fa == fs else 1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = c * cxp - s_ * cyp + (x1 + x2) / 2, s_ * cxp + c * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    pts = []
    for i in range(1, steps + 1):
        t = t1 + dt * i / steps
        pts.append((c * rx * math.cos(t) - s_ * ry * math.sin(t) + cx, s_ * rx * math.cos(t) + c * ry * math.sin(t) + cy))
    return pts


def path_polylines(d):
    """Subpaths of an SVG path made of M m L l H h V v A a Z z."""
    toks = re.findall(r"[MmLlHhVvAaZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    out, cur, x, y, sx, sy, i, cmd = [], [], 0.0, 0.0, 0.0, 0.0, 0, None
    n = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "Z": 0}
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if cur:
                    cur.append((sx, sy))
                    out.append((cur, True))
                    cur, x, y = [], sx, sy
                continue
        up, rel = cmd.upper(), cmd.islower()
        a = [float(v) for v in toks[i:i + n[up]]]
        i += n[up]
        if up == "M":
            if cur:
                out.append((cur, False))
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            sx, sy, cur = x, y, [(x, y)]
            cmd = "l" if rel else "L"
        elif up == "L":
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            cur.append((x, y))
        elif up == "H":
            x = x + a[0] if rel else a[0]
            cur.append((x, y))
        elif up == "V":
            y = y + a[0] if rel else a[0]
            cur.append((x, y))
        elif up == "A":
            ex, ey = (x + a[5], y + a[6]) if rel else (a[5], a[6])
            cur += _arc(x, y, a[0], a[1], a[2], int(a[3]), int(a[4]), ex, ey)
            x, y = ex, ey
    if cur:
        out.append((cur, False))
    return out


class Canvas:
    def __init__(self, page_colour, icons_dir):
        self.img = Image.new("RGB", (1280 * K, 720 * K), rgb(page_colour))
        self.d = ImageDraw.Draw(self.img)
        self.icons = Path(icons_dir)
        self.shadow = Image.new("L", self.img.size, 0)

    def rect(self, x, y, w, h, fill, radius=0, outline=None):
        self.d.rounded_rectangle([x * K, y * K, (x + w) * K - 1, (y + h) * K - 1], radius=radius * K, fill=rgb(fill),
                                 outline=rgb(outline) if outline else None, width=K if outline else 0)

    def gradient(self, x, y, w, h, top, bottom):
        mask = Image.linear_gradient("L").resize((w * K, h * K))
        self.img.paste(Image.composite(Image.new("RGB", mask.size, rgb(bottom)), Image.new("RGB", mask.size, rgb(top)), mask), (x * K, y * K))

    def card(self, x, y, w, h, radius=14):
        ImageDraw.Draw(self.shadow).rounded_rectangle([x * K, (y + 3) * K, (x + w) * K, (y + h + 3) * K], radius=radius * K, fill=255)

    def cards_done(self, colour, edge="#EDF1F5", cards=()):
        """Blur the collected shadows (about 10 % of the text colour), then draw the card faces on top."""
        blurred = self.shadow.filter(ImageFilter.GaussianBlur(6 * K)).point(lambda v: int(v * 0.10))
        self.img = Image.composite(Image.new("RGB", self.img.size, rgb(colour)), self.img, blurred)
        self.d = ImageDraw.Draw(self.img)
        for x, y, w, h in cards:
            self.rect(x, y, w, h, "#FFFFFF", 14, edge)

    def circle(self, cx, cy, r, colour, alpha):
        over = Image.new("L", (int(2 * r * K), int(2 * r * K)), 0)
        ImageDraw.Draw(over).ellipse([0, 0, over.size[0] - 1, over.size[1] - 1], fill=int(255 * alpha))
        self.img.paste(Image.new("RGB", over.size, rgb(colour)), (int((cx - r) * K), int((cy - r) * K)), over)

    def text(self, x, y, s, size, fill, weight="regular", spacing=0):
        f = ImageFont.truetype(FONTS[weight], int(size * K))
        if not spacing:
            self.d.text((x * K, y * K), s, font=f, fill=rgb(fill), anchor="ls")
            return
        for ch in s:
            self.d.text((x * K, y * K), ch, font=f, fill=rgb(fill), anchor="ls")
            x += f.getlength(ch) / K + spacing

    def icon(self, name, x, y, size, colour):
        root = ET.parse(self.icons / f"{name}.svg").getroot()
        k, sw, col = size / 24 * K, 2 * size / 24 * K, rgb(colour)
        P = lambda p: (x * K + p[0] * k, y * K + p[1] * k)

        def stroke(points, closed=False):
            pts = [P(p) for p in points]
            self.d.line(pts, fill=col, width=int(round(sw)), joint="curve")
            for px, py in (pts if len(pts) < 3 else [pts[0], pts[-1]]) + ([] if closed else []):
                self.d.ellipse([px - sw / 2, py - sw / 2, px + sw / 2, py + sw / 2], fill=col)

        for el in root:
            tag = el.tag.split("}")[1]
            a = el.attrib
            if tag == "path":
                for pts, closed in path_polylines(a["d"]):
                    stroke(pts, closed)
            elif tag == "circle":
                cx, cy, r = float(a["cx"]), float(a["cy"]), float(a["r"])
                (x0, y0), (x1, y1) = P((cx - r, cy - r)), P((cx + r, cy + r))
                self.d.ellipse([x0, y0, x1, y1], outline=col, width=int(round(sw)))
            elif tag == "rect":
                rx0, ry0, rw, rh = float(a["x"]), float(a["y"]), float(a["width"]), float(a["height"])
                (x0, y0), (x1, y1) = P((rx0, ry0)), P((rx0 + rw, ry0 + rh))
                self.d.rounded_rectangle([x0, y0, x1, y1], radius=float(a.get("rx", 0)) * k, outline=col, width=int(round(sw)))
            elif tag == "line":
                stroke([(float(a["x1"]), float(a["y1"])), (float(a["x2"]), float(a["y2"]))])
            elif tag in ("polyline", "polygon"):
                nums = [float(v) for v in re.findall(r"-?\d*\.?\d+", a["points"])]
                stroke(list(zip(nums[::2], nums[1::2])), tag == "polygon")

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.img.save(path, optimize=True)
        assert self.img.size == (2560, 1440)
        return self.img.size
