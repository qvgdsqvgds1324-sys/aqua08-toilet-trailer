"""Small GOST-flavoured vector drawing toolkit on top of ReportLab.

Coordinates are millimetres on an A2 landscape page unless a function says otherwise.
The drawing is deliberately built from vector primitives: it remains sharp at plot size.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Sequence

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color

MM = 72.0 / 25.4
A2_W, A2_H = 594.0, 420.0
A3_W, A3_H = 420.0, 297.0
FONT_DIR = Path('C:/Windows/Fonts')

# Palette: restrained technical-drawing colours, all with strong contrast in print.
INK = HexColor('#14262F')
INK_SOFT = HexColor('#314650')
DIM = HexColor('#3D5661')
TEAL = HexColor('#0B6B69')
TEAL_DARK = HexColor('#064C4B')
TEAL_PALE = HexColor('#DDEEE9')
TEAL_MIST = HexColor('#EEF7F4')
WARM = HexColor('#F7F4EC')
WALL = HexColor('#263E48')
WALL_LIGHT = HexColor('#5C747D')
PAPER = HexColor('#FFFFFF')
TIRE = HexColor('#202D33')
STEEL = HexColor('#455B64')
STEEL_LIGHT = HexColor('#B8C5CA')
FLOOR_FILL = HexColor('#F2F6F2')
FLOOR_ALT = HexColor('#EAF2EE')
CERAMIC = HexColor('#FFFFFF')
CERAMIC_SHADE = HexColor('#E7F2F0')
DOOR_FILL = HexColor('#D5E9E4')
DOOR_FILL_B = HexColor('#DDEBE5')
RED = HexColor('#B5483A')
AMBER = HexColor('#C78621')
BLUE = HexColor('#166A9A')
BLUE_LIGHT = HexColor('#E6F2FA')
BROWN = HexColor('#925C2E')
BROWN_LIGHT = HexColor('#F7EEDF')
GREEN = HexColor('#347A57')
GREY = HexColor('#6D7F86')
GREY_LIGHT = HexColor('#E8ECEC')
LINE_FAINT = HexColor('#D8DFDD')

FONTS = {
    'gost': 'GOST_A.TTF',
    'gostb': 'GOST_B.TTF',
    'arial': 'arial.ttf',
    'arialb': 'arialbd.ttf',
    'narrow': 'ARIALN.TTF',
    'narrowb': 'ARIALNB.TTF',
    'segoe': 'segoeui.ttf',
}


def register_fonts() -> None:
    for name, file in FONTS.items():
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))


register_fonts()


class Drawing:
    def __init__(self, path: str | Path, width: float = A2_W, height: float = A2_H,
                 title: str = '', author: str = 'DeepSeek Harness · CAD-модель'):
        self.output_path = Path(path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.w, self.h = width, height
        self.c = canvas.Canvas(str(self.output_path), pagesize=(width * MM, height * MM), pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor(author)
        self.c.setCreator('ReportLab / параметрическая CAD-модель ТП-4208')
        self.c.setSubject('Туалетный прицеп на 8 кабин, габарит кузова 4000 × 2000 мм')
        self.c.setFillColor(PAPER)
        self.c.rect(0, 0, width * MM, height * MM, stroke=0, fill=1)
        self._page = 0

    # ------------------------------------------------------------------ pages
    def new_page(self) -> None:
        self.c.showPage()
        self.c.setFillColor(PAPER)
        self.c.rect(0, 0, self.w * MM, self.h * MM, stroke=0, fill=1)
        self.c.setLineJoin(1)
        self.c.setLineCap(0)

    def save(self) -> None:
        self.c.showPage()
        self.c.save()

    # ------------------------------------------------------------------ low level
    def _color(self, value):
        if value is None:
            return None
        if isinstance(value, str):
            return HexColor(value)
        return value

    def _dash(self, dash):
        if dash is None:
            self.c.setDash()
        else:
            pattern = [float(v) * MM for v in dash]
            self.c.setDash(pattern)

    def line(self, x1, y1, x2, y2, *, color=INK, width=0.25, dash=None, cap=0, alpha=1.0):
        c = self.c
        c.saveState()
        c.setStrokeColor(self._color(color))
        c.setLineWidth(width * MM)
        c.setLineCap(cap)
        if alpha < 1:
            c.setStrokeAlpha(alpha)
        self._dash(dash)
        c.line(x1 * MM, y1 * MM, x2 * MM, y2 * MM)
        c.restoreState()

    def polyline(self, points: Sequence[tuple[float, float]], *, color=INK, width=0.25, dash=None,
                 close=False, fill=None, join=1, alpha=1.0):
        if not points:
            return
        c = self.c
        c.saveState()
        c.setLineJoin(join)
        c.setLineWidth(width * MM)
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        if fill is not None:
            c.setFillColor(self._color(fill))
        if color is not None:
            c.setStrokeColor(self._color(color))
        self._dash(dash)
        p = c.beginPath()
        p.moveTo(points[0][0] * MM, points[0][1] * MM)
        for x, y in points[1:]:
            p.lineTo(x * MM, y * MM)
        if close:
            p.close()
        c.drawPath(p, stroke=1 if color is not None and width > 0 else 0, fill=1 if fill is not None else 0)
        c.restoreState()

    def polygon(self, points, *, fill=None, stroke=INK, width=0.3, dash=None, alpha=1.0, join=1):
        self.polyline(points, color=stroke, width=width, dash=dash, close=True, fill=fill, join=join, alpha=alpha)

    def rect(self, x, y, w, h, *, fill=None, stroke=INK, width=0.25, dash=None, radius=0.0, alpha=1.0):
        if w <= 0 or h <= 0:
            return
        c = self.c
        c.saveState()
        c.setLineJoin(1)
        c.setLineWidth(width * MM)
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        if fill is not None:
            c.setFillColor(self._color(fill))
        if stroke is not None:
            c.setStrokeColor(self._color(stroke))
        self._dash(dash)
        stroke_on = 1 if stroke is not None and width > 0 else 0
        fill_on = 1 if fill is not None else 0
        if radius > 0:
            c.roundRect(x * MM, y * MM, w * MM, h * MM, radius * MM, stroke=stroke_on, fill=fill_on)
        else:
            c.rect(x * MM, y * MM, w * MM, h * MM, stroke=stroke_on, fill=fill_on)
        c.restoreState()

    def circle(self, cx, cy, r, *, fill=None, stroke=INK, width=0.25, dash=None, alpha=1.0):
        c = self.c
        c.saveState()
        c.setLineWidth(width * MM)
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        if fill is not None:
            c.setFillColor(self._color(fill))
        if stroke is not None:
            c.setStrokeColor(self._color(stroke))
        self._dash(dash)
        c.circle(cx * MM, cy * MM, r * MM, stroke=1 if stroke is not None and width > 0 else 0,
                 fill=1 if fill is not None else 0)
        c.restoreState()

    def ellipse(self, cx, cy, rx, ry, *, fill=None, stroke=INK, width=0.25, dash=None, alpha=1.0):
        c = self.c
        c.saveState()
        c.setLineWidth(width * MM)
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        if fill is not None:
            c.setFillColor(self._color(fill))
        if stroke is not None:
            c.setStrokeColor(self._color(stroke))
        self._dash(dash)
        c.ellipse((cx - rx) * MM, (cy - ry) * MM, (cx + rx) * MM, (cy + ry) * MM,
                  stroke=1 if stroke is not None and width > 0 else 0,
                  fill=1 if fill is not None else 0)
        c.restoreState()

    def arc(self, cx, cy, r, start_deg, extent_deg, *, color=INK, width=0.25, dash=None, alpha=1.0):
        c = self.c
        c.saveState()
        c.setStrokeColor(self._color(color))
        c.setLineWidth(width * MM)
        if alpha < 1:
            c.setStrokeAlpha(alpha)
        self._dash(dash)
        c.arc((cx - r) * MM, (cy - r) * MM, (cx + r) * MM, (cy + r) * MM,
              startAng=start_deg, extent=extent_deg)
        c.restoreState()

    def path(self, ops: Sequence[tuple], *, fill=None, stroke=INK, width=0.25, dash=None, alpha=1.0, close=False):
        """Path ops: ('M',x,y), ('L',x,y), ('C',x1,y1,x2,y2,x3,y3), ('Q',...), ('Z',)."""
        c = self.c
        c.saveState()
        c.setLineWidth(width * MM)
        c.setLineJoin(1)
        c.setLineCap(1)
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        if fill is not None:
            c.setFillColor(self._color(fill))
        if stroke is not None:
            c.setStrokeColor(self._color(stroke))
        self._dash(dash)
        p = c.beginPath()
        for op in ops:
            if op[0] == 'M':
                p.moveTo(op[1] * MM, op[2] * MM)
            elif op[0] == 'L':
                p.lineTo(op[1] * MM, op[2] * MM)
            elif op[0] == 'C':
                p.curveTo(op[1] * MM, op[2] * MM, op[3] * MM, op[4] * MM, op[5] * MM, op[6] * MM)
            elif op[0] == 'Z':
                p.close()
        if close:
            p.close()
        c.drawPath(p, stroke=1 if stroke is not None and width > 0 else 0, fill=1 if fill is not None else 0)
        c.restoreState()

    def hatch_polygon(self, points: Sequence[tuple[float, float]], *, spacing=1.25, angle=45.0,
                      color=INK, width=0.16, alpha=0.75):
        """Clip diagonal hatching to a polygon; coordinates remain drawing millimetres."""
        c = self.c
        c.saveState()
        p = c.beginPath()
        p.moveTo(points[0][0] * MM, points[0][1] * MM)
        for x, y in points[1:]:
            p.lineTo(x * MM, y * MM)
        p.close()
        c.clipPath(p, stroke=0, fill=0)
        c.setStrokeColor(self._color(color))
        c.setLineWidth(width * MM)
        c.setStrokeAlpha(alpha)
        self._dash(None)
        xs = [q[0] for q in points]
        ys = [q[1] for q in points]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        rad = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + spacing * 2
        a = math.radians(angle)
        dx, dy = math.cos(a) * rad, math.sin(a) * rad
        nx, ny = -math.sin(a), math.cos(a)
        k = -rad
        while k <= rad:
            ox, oy = cx + nx * k, cy + ny * k
            c.line((ox - dx) * MM, (oy - dy) * MM, (ox + dx) * MM, (oy + dy) * MM)
            k += spacing
        c.restoreState()

    def image(self, path: str | Path, x: float, y: float, w: float, h: float, *, alpha: float = 1.0):
        """Place a raster illustration (PNG/JPEG) in drawing-millimetre coordinates."""
        c = self.c
        c.saveState()
        if alpha < 1:
            c.setFillAlpha(alpha)
            c.setStrokeAlpha(alpha)
        c.drawImage(str(path), x * MM, y * MM, w * MM, h * MM, mask='auto', preserveAspectRatio=True,
                    anchor='c')
        c.restoreState()

    @contextmanager
    def clip_rect(self, x, y, w, h):
        c = self.c
        c.saveState()
        p = c.beginPath()
        p.rect(x * MM, y * MM, w * MM, h * MM)
        c.clipPath(p, stroke=0, fill=0)
        try:
            yield
        finally:
            c.restoreState()

    @contextmanager
    def clipped(self, points: Sequence[tuple[float, float]]):
        c = self.c
        c.saveState()
        p = c.beginPath()
        p.moveTo(points[0][0] * MM, points[0][1] * MM)
        for x, y in points[1:]:
            p.lineTo(x * MM, y * MM)
        p.close()
        c.clipPath(p, stroke=0, fill=0)
        try:
            yield
        finally:
            c.restoreState()

    # ------------------------------------------------------------------ text
    def text_width(self, text: str, font='arial', size=3.0) -> float:
        return pdfmetrics.stringWidth(str(text), font, size * MM) / MM

    def fit_size(self, text: str, font: str, max_width: float, start: float, minimum: float = 1.5) -> float:
        size = start
        while size > minimum and self.text_width(text, font, size) > max_width:
            size -= 0.08
        return max(size, minimum)

    def text(self, x, y, text: str, *, font='arial', size=3.0, color=INK, anchor='start',
             angle=0.0, alpha=1.0, max_width: float | None = None):
        if text is None:
            return
        text = str(text)
        if max_width is not None and self.text_width(text, font, size) > max_width:
            size = self.fit_size(text, font, max_width, size, max(1.2, size * 0.6))
        c = self.c
        c.saveState()
        c.setFillColor(self._color(color))
        if alpha < 1:
            c.setFillAlpha(alpha)
        c.setFont(font, size * MM)
        c.translate(x * MM, y * MM)
        if angle:
            c.rotate(angle)
        if anchor == 'middle':
            c.drawCentredString(0, 0, text)
        elif anchor == 'end':
            c.drawRightString(0, 0, text)
        else:
            c.drawString(0, 0, text)
        c.restoreState()

    def wrap(self, text: str, font: str, size: float, max_width: float) -> list[str]:
        result: list[str] = []
        for paragraph in str(text).split('\n'):
            words = paragraph.split(' ')
            if not words:
                result.append('')
                continue
            line = ''
            for word in words:
                candidate = word if not line else line + ' ' + word
                if self.text_width(candidate, font, size) <= max_width or not line:
                    line = candidate
                else:
                    result.append(line)
                    line = word
            if line:
                result.append(line)
        return result

    def paragraph(self, x, y_top, text: str, *, font='arial', size=2.9, leading=None, color=INK,
                  max_width=100.0, align='start') -> float:
        """Draw from top baseline; returns y of the next line after the paragraph."""
        if leading is None:
            leading = size * 1.38
        lines = self.wrap(text, font, size, max_width)
        y = y_top
        for line in lines:
            if align == 'middle':
                self.text(x, y, line, font=font, size=size, color=color, anchor='middle')
            elif align == 'end':
                self.text(x, y, line, font=font, size=size, color=color, anchor='end')
            else:
                self.text(x, y, line, font=font, size=size, color=color)
            y -= leading
        return y

    def paragraph_height(self, text: str, font: str, size: float, max_width: float, leading=None) -> float:
        if leading is None:
            leading = size * 1.38
        return len(self.wrap(text, font, size, max_width)) * leading

    # ------------------------------------------------------------------ dimensions
    def _arrow_h(self, x_tip, y, direction, *, length=2.3, width=0.72, color=DIM):
        # direction is the direction from the tip to the wide base
        self.polygon([(x_tip, y), (x_tip + direction * length, y + width / 2),
                      (x_tip + direction * length, y - width / 2)], fill=color, stroke=None, width=0)

    def _arrow_v(self, x, y_tip, direction, *, length=2.3, width=0.72, color=DIM):
        self.polygon([(x, y_tip), (x + width / 2, y_tip + direction * length),
                      (x - width / 2, y_tip + direction * length)], fill=color, stroke=None, width=0)

    def dim_h(self, x1, x2, y, label, *, ext_y1=None, ext_y2=None, ext_gap=1.1, ext_over=1.6,
              color=DIM, text_color=INK, font='gost', size=3.35, text_offset=1.15,
              arrows=True, line_w=0.22, bg=None):
        if x2 < x1:
            x1, x2 = x2, x1
            ext_y1, ext_y2 = ext_y2, ext_y1
        for xx, eye in ((x1, ext_y1), (x2, ext_y2)):
            if eye is not None and abs(y - eye) > 0.01:
                sgn = 1 if y > eye else -1
                self.line(xx, eye + sgn * ext_gap, xx, y + sgn * ext_over, color=color, width=line_w)
            elif eye is not None:
                self.line(xx, eye, xx, y + (ext_over if y >= eye else -ext_over), color=color, width=line_w)
        self.line(x1, y, x2, y, color=color, width=line_w)
        if arrows:
            self._arrow_h(x1, y, 1, color=color)
            self._arrow_h(x2, y, -1, color=color)
        if label is not None:
            if bg is not None:
                tw = self.text_width(str(label), font, size)
                self.rect((x1 + x2) / 2 - tw / 2 - 0.6, y + text_offset - 0.7, tw + 1.2, size + 0.6,
                          fill=bg, stroke=None, width=0)
            self.text((x1 + x2) / 2, y + text_offset, str(label), font=font, size=size,
                      color=text_color, anchor='middle')

    def dim_v(self, x, y1, y2, label, *, ext_x1=None, ext_x2=None, ext_gap=1.1, ext_over=1.6,
              color=DIM, text_color=INK, font='gost', size=3.35, text_offset=-1.15,
              arrows=True, line_w=0.22, bg=None):
        if y2 < y1:
            y1, y2 = y2, y1
            ext_x1, ext_x2 = ext_x2, ext_x1
        for yy, ex in ((y1, ext_x1), (y2, ext_x2)):
            if ex is not None and abs(x - ex) > 0.01:
                sgn = 1 if x > ex else -1
                self.line(ex + sgn * ext_gap, yy, x + sgn * ext_over, yy, color=color, width=line_w)
            elif ex is not None:
                self.line(ex, yy, x + (ext_over if x >= ex else -ext_over), yy, color=color, width=line_w)
        self.line(x, y1, x, y2, color=color, width=line_w)
        if arrows:
            self._arrow_v(x, y1, 1, color=color)
            self._arrow_v(x, y2, -1, color=color)
        if label is not None:
            self.text(x + text_offset, (y1 + y2) / 2, str(label), font=font, size=size,
                      color=text_color, anchor='middle', angle=90)

    def circle_tag(self, x, y, r, label, *, fill=TEAL, stroke=None, color=PAPER, font='gostb', size=3.1):
        self.circle(x, y, r, fill=fill, stroke=stroke or fill, width=0.25)
        # optical centring for one-line label
        self.text(x, y - size * 0.34, str(label), font=font, size=size, color=color, anchor='middle')


# ---------------------------------------------------------------------- sheet furniture

def frame(d: Drawing, *, margin_left=20.0, margin_other=10.0, stroke_w=0.75):
    d.rect(margin_left, margin_other, d.w - margin_left - margin_other, d.h - 2 * margin_other,
           fill=None, stroke=INK, width=stroke_w)
    # tiny regeneration/format note outside the frame, upper right
    d.text(d.w - margin_other - 1.2, d.h - margin_other + 2.0, 'Формат A2 · 594 × 420 мм · масштаб соблюдён при печати 100 %',
           font='arial', size=2.1, color=GREY, anchor='end')


def header(d: Drawing, title: str, right_label: str):
    d.rect(30, 399.5, 2.0, 7.2, fill=TEAL, stroke=None, width=0)
    d.text(34.5, 400.4, title, font='gostb', size=5.4, color=INK, max_width=400)
    d.text(580, 400.9, right_label, font='arialb', size=2.65, color=TEAL_DARK, anchor='end', max_width=160)
    d.line(30, 396.1, 580, 396.1, color=INK, width=0.35)
    d.line(30, 395.6, 580, 395.6, color=TEAL, width=0.22)


def title_block(d: Drawing, *, sheet_no: int, total: int, scale: str, sheet_name: str, mass: str = '≈ 2900*'):
    x0, y0, w, h = 399.0, 10.0, 185.0, 55.0
    # outer contour is provided by the sheet frame on bottom/right; redraw for clarity
    d.rect(x0, y0, w, h, fill=PAPER, stroke=INK, width=0.65)
    left_w = 67.0
    xl = x0 + left_w
    d.line(xl, y0, xl, y0 + h, color=INK, width=0.55)
    # ---- revision / roles block (left 67 mm)
    top_h = 7.0
    ytop = y0 + h - top_h
    d.line(x0, ytop, xl, ytop, color=INK, width=0.35)
    cols = [9.0, 10.0, 23.0, 14.0, 11.0]
    cx = x0
    heads = ['Изм.', 'Лист', '№ докум.', 'Подп.', 'Дата']
    for i, cw in enumerate(cols):
        if i:
            cx += cw
            d.line(cx, ytop, cx, y0 + h, color=INK, width=0.25)
        d.text(x0 + sum(cols[:i]) + cw / 2, ytop + 2.25, heads[i], font='gost', size=1.95,
               color=INK_SOFT, anchor='middle')
    heights = [8.0] * 6
    yy = ytop
    roles = ['Разраб.', 'Пров.', 'Т. контр.', 'Н. контр.', 'Утв.', '']
    for i, rh in enumerate(heights):
        yy -= rh
        d.line(x0, yy, xl, yy, color=INK, width=0.23 if i < len(heights) - 1 else 0)
        if i < 5:
            d.text(x0 + 1.3, yy + rh / 2 - 0.8, roles[i], font='arial', size=2.12, color=INK_SOFT)
        # merged name/signature field is intentionally mostly open; CAD role only
    d.text(x0 + 20.0, y0 + 40.5, 'CAD-модель', font='arial', size=2.1, color=INK_SOFT)
    d.text(x0 + 54.0, y0 + 40.5, '18.12.26', font='narrow', size=2.25, color=INK_SOFT, anchor='middle')
    # ---- designation / name block (right 118 mm)
    xr = xl
    ydes = y0 + 46.0
    ynamed = y0 + 28.0
    d.line(xr, ydes, x0 + w, ydes, color=INK, width=0.35)
    d.line(xr, ynamed, x0 + w, ynamed, color=INK, width=0.35)
    d.text(xr + 2.3, ydes + 2.8, 'ТП-4208.00.000 СБ', font='gostb', size=4.5, color=INK)
    d.text(x0 + w - 2.2, ydes + 2.85, 'ЭП', font='gostb', size=3.4, color=TEAL_DARK, anchor='end')
    d.text(xr + 2.3, ynamed + 6.6, 'ТУАЛЕТНЫЙ ПРИЦЕП НА 8 КАБИН', font='gostb', size=4.05,
           color=INK, max_width=113)
    d.text(xr + 2.3, ynamed + 2.1, sheet_name, font='arialb', size=2.55, color=TEAL_DARK, max_width=113)
    # bottom strip: stage / mass / scale / sheet / total
    bottom_cols = [20.0, 26.0, 33.0, 20.0, 19.0]
    xb = xr
    labels = ['Стадия', 'Масса, кг', 'Масштаб', 'Лист', 'Листов']
    values = ['ЭП', mass, scale, str(sheet_no), str(total)]
    d.line(xr, ynamed, x0 + w, ynamed, color=INK, width=0.35)
    for i, cw in enumerate(bottom_cols):
        if i:
            xb += cw
            d.line(xb, y0, xb, ynamed, color=INK, width=0.25)
        cxm = xr + sum(bottom_cols[:i]) + cw / 2
        d.text(cxm, y0 + 20.0, labels[i], font='arial', size=2.05, color=INK_SOFT, anchor='middle')
        vs = values[i]
        fs = 3.8 if i != 2 else 2.95
        if d.text_width(vs, 'gostb' if i != 2 else 'arialb', fs) > cw - 2.0:
            fs = d.fit_size(vs, 'arialb', cw - 2.0, fs)
        d.text(cxm, y0 + 7.2, vs, font='gostb' if i not in (1, 2) else 'arialb', size=fs,
               color=INK if i != 0 else TEAL_DARK, anchor='middle')
    d.line(xr, y0 + 13.5, x0 + w, y0 + 13.5, color=LINE_FAINT, width=0.2)


def caption(d: Drawing, x, y, view: str, subtitle: str = '', *, color=TEAL_DARK, num: str | None = None):
    """View caption. y is baseline."""
    xx = x
    if num:
        d.circle_tag(x + 2.2, y + 1.25, 2.25, num, fill=TEAL, size=2.65)
        xx = x + 6.0
    d.text(xx, y, view, font='gostb', size=3.65, color=color)
    if subtitle:
        w = d.text_width(view, 'gostb', 3.65)
        d.text(xx + w + 2.3, y + 0.15, subtitle, font='arial', size=2.55, color=GREY)


def small_heading(d: Drawing, x, y, text: str, *, color=INK, accent=TEAL, size=3.05):
    d.rect(x, y - 0.15, 1.15, size + 0.6, fill=accent, stroke=None, width=0)
    d.text(x + 2.7, y, text, font='gostb', size=size, color=color)


def table(d: Drawing, x: float, y_top: float, col_widths: Sequence[float], rows: Sequence[Sequence[str]],
          *, row_h: float = 6.0, header: bool = True, font='arial', header_font='arialb',
          size=2.65, header_size=2.4, zebra=True, aligns: Sequence[str] | None = None,
          stroke=LINE_FAINT, border=INK_SOFT, header_bg=INK, header_color=PAPER,
          max_widths: bool = True) -> float:
    """Simple single-line table, top-left anchored. Returns bottom y."""
    width = sum(col_widths)
    y = y_top
    for ri, row in enumerate(rows):
        ishead = header and ri == 0
        rh = row_h + (0.8 if ishead else 0)
        bg = header_bg if ishead else (TEAL_MIST if (zebra and ri % 2 == 0) else PAPER)
        d.rect(x, y - rh, width, rh, fill=bg, stroke=None, width=0)
        cx = x
        for ci, (cell, cw) in enumerate(zip(row, col_widths)):
            align = 'start' if aligns is None else aligns[ci]
            pad = 1.8
            f = header_font if ishead else font
            fs = header_size if ishead else size
            col = header_color if ishead else INK
            if max_widths and d.text_width(str(cell), f, fs) > cw - 2 * pad:
                fs = d.fit_size(str(cell), f, cw - 2 * pad, fs, 1.75)
            ty = y - rh + (rh - fs * 0.74) / 2 + 0.1
            if align == 'middle':
                d.text(cx + cw / 2, ty, str(cell), font=f, size=fs, color=col, anchor='middle')
            elif align == 'end':
                d.text(cx + cw - pad, ty, str(cell), font=f, size=fs, color=col, anchor='end')
            else:
                d.text(cx + pad, ty, str(cell), font=f, size=fs, color=col)
            cx += cw
        # row rules
        y -= rh
        d.line(x, y, x + width, y, color=stroke, width=0.22)
        if ishead:
            d.line(x, y_top, x + width, y_top, color=border, width=0.45)
    # outer side and bottom lines
    d.line(x, y_top, x, y, color=border, width=0.35)
    d.line(x + width, y_top, x + width, y, color=border, width=0.35)
    d.line(x, y_top, x + width, y_top, color=border, width=0.4)
    d.line(x, y, x + width, y, color=border, width=0.4)
    return y


def leader(d: Drawing, pts: Sequence[tuple[float, float]], text: str | Sequence[str], *, font='arial', size=2.75,
           color=INK, line_color=GREY, width=0.22, dot=True, text_offset=1.1, align='start', max_width=None):
    """Polyline leader; first point is the target, last is the landing."""
    d.polyline(list(pts), color=line_color, width=width, close=False)
    x0, y0 = pts[0]
    if dot:
        d.circle(x0, y0, 0.55, fill=line_color, stroke=None, width=0)
    lines = [text] if isinstance(text, str) else list(text)
    x, y = pts[-1]
    for i, ln in enumerate(lines):
        yy = y + text_offset - i * size * 1.3
        if align == 'end':
            d.text(x - 1.0, yy, ln, font=font, size=size, color=color, anchor='end', max_width=max_width)
        elif align == 'middle':
            d.text(x, yy, ln, font=font, size=size, color=color, anchor='middle', max_width=max_width)
        else:
            d.text(x + 1.0, yy, ln, font=font, size=size, color=color, max_width=max_width)
