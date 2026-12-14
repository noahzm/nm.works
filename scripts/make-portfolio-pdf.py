"""Generate public/portfolio.pdf in Noah's landscape print-spec style.

Uses Cairo's native PDF backend (vector text, vector wordmark from
public/wordmark.svg, embedded subsetted Liberation Mono, clickable internal
TOC and external links, and PDF sidebar outlines) plus Pillow for image
preparation.

Run: /opt/homebrew/bin/python3.14 scripts/make-portfolio-pdf.py
"""

from __future__ import annotations

import ctypes
import io
import re
from pathlib import Path
from typing import Sequence

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "src" / "assets" / "projects"
OUT_PDF = ROOT / "public" / "portfolio.pdf"

PAGE_W, PAGE_H = 792.0, 612.0  # 11 x 8.5 in landscape

# Palette matching the clean print-spec PDF aesthetic
INK = (0.11, 0.11, 0.11)
BODY = (0.16, 0.16, 0.16)
MUTED = (0.45, 0.45, 0.44)
MAT = (0.957, 0.957, 0.945)
RULE = (0.83, 0.83, 0.81)
WHITE = (1.0, 1.0, 1.0)
CUT_RED = (0.76, 0.16, 0.16)
CREASE_BLUE = (0.12, 0.35, 0.72)
CUTCONTOUR_MAG = (0.85, 0.12, 0.50)
PMS_116 = (0.98, 0.78, 0.05)

LIBERATION_MONO = Path(
    "/Applications/LibreOffice.app/Contents/Resources/fonts/truetype/"
    "LiberationMono-Regular.ttf"
)
LIBERATION_MONO_BOLD = Path(
    "/Applications/LibreOffice.app/Contents/Resources/fonts/truetype/"
    "LiberationMono-Bold.ttf"
)

CAIRO_FORMAT_RGB24 = 1
CAIRO_FILL_RULE_EVEN_ODD = 1
CAIRO_FILL_RULE_WINDING = 0
CAIRO_PDF_METADATA_TITLE = 0
CAIRO_PDF_METADATA_AUTHOR = 1
CAIRO_PDF_METADATA_SUBJECT = 2
CAIRO_PDF_METADATA_CREATOR = 4
CAIRO_PDF_OUTLINE_ROOT = 0


class CairoTextExtents(ctypes.Structure):
    _fields_ = [
        ("x_bearing", ctypes.c_double),
        ("y_bearing", ctypes.c_double),
        ("width", ctypes.c_double),
        ("height", ctypes.c_double),
        ("x_advance", ctypes.c_double),
        ("y_advance", ctypes.c_double),
    ]


def load_cairo():
    cairo = ctypes.CDLL("/opt/homebrew/lib/libcairo.2.dylib")
    c_void = ctypes.c_void_p
    c_d = ctypes.c_double
    c_i = ctypes.c_int
    c_s = ctypes.c_char_p

    sigs = {
        "cairo_pdf_surface_create": ([c_s, c_d, c_d], c_void),
        "cairo_pdf_surface_set_metadata": ([c_void, c_i, c_s], None),
        "cairo_pdf_surface_add_outline": ([c_void, c_i, c_s, c_s, c_i], c_i),
        "cairo_create": ([c_void], c_void),
        "cairo_destroy": ([c_void], None),
        "cairo_surface_finish": ([c_void], None),
        "cairo_surface_destroy": ([c_void], None),
        "cairo_show_page": ([c_void], None),
        "cairo_save": ([c_void], None),
        "cairo_restore": ([c_void], None),
        "cairo_set_source_rgb": ([c_void, c_d, c_d, c_d], None),
        "cairo_set_line_width": ([c_void, c_d], None),
        "cairo_set_dash": ([c_void, ctypes.POINTER(c_d), c_i, c_d], None),
        "cairo_rectangle": ([c_void, c_d, c_d, c_d, c_d], None),
        "cairo_fill": ([c_void], None),
        "cairo_stroke": ([c_void], None),
        "cairo_move_to": ([c_void, c_d, c_d], None),
        "cairo_line_to": ([c_void, c_d, c_d], None),
        "cairo_curve_to": ([c_void, c_d, c_d, c_d, c_d, c_d, c_d], None),
        "cairo_close_path": ([c_void], None),
        "cairo_new_path": ([c_void], None),
        "cairo_set_fill_rule": ([c_void, c_i], None),
        "cairo_translate": ([c_void, c_d, c_d], None),
        "cairo_scale": ([c_void, c_d, c_d], None),
        "cairo_select_font_face": ([c_void, c_s, c_i, c_i], None),
        "cairo_set_font_face": ([c_void, c_void], None),
        "cairo_set_font_size": ([c_void, c_d], None),
        "cairo_show_text": ([c_void, c_s], None),
        "cairo_text_extents": ([c_void, c_s, ctypes.POINTER(CairoTextExtents)], None),
        "cairo_tag_begin": ([c_void, c_s, c_s], None),
        "cairo_tag_end": ([c_void, c_s], None),
        "cairo_image_surface_create": ([c_i, c_i, c_i], c_void),
        "cairo_image_surface_create_from_png": ([c_s], c_void),
        "cairo_set_source_surface": ([c_void, c_void, c_d, c_d], None),
        "cairo_paint": ([c_void], None),
        "cairo_surface_set_mime_data": (
            [c_void, c_s, c_void, ctypes.c_ulong, c_void, c_void],
            c_i,
        ),
        "cairo_ft_font_face_create_for_ft_face": ([c_void, c_i], c_void),
        "cairo_font_face_destroy": ([c_void], None),
    }
    for name, (argtypes, restype) in sigs.items():
        fn = getattr(cairo, name)
        fn.argtypes = argtypes
        fn.restype = restype
    return cairo


class PortfolioDoc:
    def __init__(self, out_path: Path):
        self.cairo = load_cairo()
        self.keepalive: list[object] = []
        self.ft_lib = None
        self.ft_faces: list[object] = []
        self.font_faces: dict[str, int] = {}

        self.surf = self.cairo.cairo_pdf_surface_create(
            str(out_path).encode(), PAGE_W, PAGE_H
        )
        self.cairo.cairo_pdf_surface_set_metadata(
            self.surf,
            CAIRO_PDF_METADATA_TITLE,
            b"Noah Michaels \xe2\x80\x94 Print & Packaging Production Portfolio",
        )
        self.cairo.cairo_pdf_surface_set_metadata(
            self.surf, CAIRO_PDF_METADATA_AUTHOR, b"Noah Michaels"
        )
        self.cairo.cairo_pdf_surface_set_metadata(
            self.surf,
            CAIRO_PDF_METADATA_SUBJECT,
            b"Print production, variable data, signage, packaging & flexo prepress",
        )
        self.cairo.cairo_pdf_surface_set_metadata(
            self.surf, CAIRO_PDF_METADATA_CREATOR, b"nm.works/scripts/make-portfolio-pdf.py"
        )
        self.cr = self.cairo.cairo_create(self.surf)
        self._load_fonts()
        self.page_num = 0
        self.total_pages = 8

    def _load_fonts(self):
        if LIBERATION_MONO.exists():
            ft = ctypes.CDLL("/opt/homebrew/lib/libfreetype.dylib")
            ft.FT_Init_FreeType.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
            ft.FT_Init_FreeType.restype = ctypes.c_int
            ft.FT_New_Face.argtypes = [
                ctypes.c_void_p,
                ctypes.c_char_p,
                ctypes.c_long,
                ctypes.POINTER(ctypes.c_void_p),
            ]
            ft.FT_New_Face.restype = ctypes.c_int

            lib = ctypes.c_void_p()
            if ft.FT_Init_FreeType(ctypes.byref(lib)) == 0:
                self.ft_lib = (ft, lib)
                for key, path in (
                    ("regular", LIBERATION_MONO),
                    ("bold", LIBERATION_MONO_BOLD),
                ):
                    if not path.exists():
                        continue
                    face = ctypes.c_void_p()
                    if ft.FT_New_Face(lib, str(path).encode(), 0, ctypes.byref(face)) == 0:
                        self.ft_faces.append(face)
                        ff = self.cairo.cairo_ft_font_face_create_for_ft_face(face, 0)
                        self.font_faces[key] = ff

    def set_font(self, size: float, bold: bool = False):
        key = "bold" if (bold and "bold" in self.font_faces) else "regular"
        if key in self.font_faces:
            self.cairo.cairo_set_font_face(self.cr, self.font_faces[key])
        else:
            self.cairo.cairo_select_font_face(
                self.cr, b"Courier Prime", 0, 1 if bold else 0
            )
        self.cairo.cairo_set_font_size(self.cr, size)

    def text_width(self, s: str, size: float, bold: bool = False) -> float:
        self.set_font(size, bold)
        ext = CairoTextExtents()
        self.cairo.cairo_text_extents(self.cr, s.encode("utf-8"), ctypes.byref(ext))
        return ext.x_advance

    def text(
        self,
        s: str,
        x: float,
        y: float,
        size: float = 8.8,
        color: tuple[float, float, float] = BODY,
        bold: bool = False,
        underline: bool = False,
        align: str = "left",
    ) -> float:
        self.set_font(size, bold)
        w = self.text_width(s, size, bold)
        if align == "right":
            x -= w
        elif align == "center":
            x -= w / 2
        self.cairo.cairo_set_source_rgb(self.cr, *color)
        self.cairo.cairo_move_to(self.cr, x, y)
        self.cairo.cairo_show_text(self.cr, s.encode("utf-8"))
        if underline:
            self.cairo.cairo_set_line_width(self.cr, 0.55)
            self.cairo.cairo_move_to(self.cr, x, y + 1.8)
            self.cairo.cairo_line_to(self.cr, x + w, y + 1.8)
            self.cairo.cairo_stroke(self.cr)
        return w

    def link_text(
        self,
        s: str,
        x: float,
        y: float,
        attrs: str,
        size: float = 8.8,
        color: tuple[float, float, float] = INK,
        underline: bool = True,
    ) -> float:
        self.cairo.cairo_tag_begin(self.cr, b"Link", attrs.encode("utf-8"))
        w = self.text(s, x, y, size=size, color=color, underline=underline)
        self.cairo.cairo_tag_end(self.cr, b"Link")
        return w

    def wrap_lines(self, paragraph: str, max_w: float, size: float) -> list[str]:
        words = paragraph.split()
        lines: list[str] = []
        cur = ""
        for word in words:
            cand = word if not cur else f"{cur} {word}"
            if self.text_width(cand, size) <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def paragraph(
        self,
        text: str,
        x: float,
        y: float,
        max_w: float,
        size: float = 8.6,
        leading: float = 13.0,
        color: tuple[float, float, float] = BODY,
    ) -> float:
        for line in self.wrap_lines(text, max_w, size):
            self.text(line, x, y, size=size, color=color)
            y += leading
        return y

    def spec_table(
        self,
        rows: Sequence[tuple[str, str]],
        x: float,
        y: float,
        label_w: float,
        total_w: float,
        size: float = 8.3,
        leading: float = 12.2,
        row_gap: float = 3.5,
    ) -> float:
        val_x = x + label_w
        val_w = total_w - label_w
        for label, value in rows:
            self.text(label, x, y, size=size, color=MUTED)
            lines = self.wrap_lines(value, val_w, size)
            for idx, line in enumerate(lines):
                self.text(line, val_x, y + idx * leading, size=size, color=BODY)
            y += max(1, len(lines)) * leading + row_gap
        return y

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: tuple[float, float, float],
    ):
        self.cairo.cairo_set_source_rgb(self.cr, *fill)
        self.cairo.cairo_rectangle(self.cr, x, y, w, h)
        self.cairo.cairo_fill(self.cr)

    def dashed_rule(self, x0: float, x1: float, y: float):
        self.cairo.cairo_save(self.cr)
        self.cairo.cairo_set_source_rgb(self.cr, *RULE)
        self.cairo.cairo_set_line_width(self.cr, 0.6)
        dashes = (ctypes.c_double * 2)(2.0, 2.0)
        self.cairo.cairo_set_dash(self.cr, dashes, 2, 0.0)
        self.cairo.cairo_move_to(self.cr, x0, y)
        self.cairo.cairo_line_to(self.cr, x1, y)
        self.cairo.cairo_stroke(self.cr)
        self.cairo.cairo_restore(self.cr)

    def draw_wordmark(self, x: float, y: float, target_w: float):
        svg = (ROOT / "public" / "wordmark.svg").read_text()
        vx, vy, vw, vh = map(
            float, re.search(r'viewBox="([^"]+)"', svg).group(1).split()
        )
        d = re.search(r' d="([^"]+)"', svg).group(1)
        scale = target_w / vw

        self.cairo.cairo_save(self.cr)
        self.cairo.cairo_translate(self.cr, x - vx * scale, y - vy * scale)
        self.cairo.cairo_scale(self.cr, scale, scale)
        self.cairo.cairo_new_path(self.cr)

        tokens = re.findall(r"[MLHVQZ]|-?\d*\.?\d+", d)
        cmd, i = None, 0
        cx = cy = 0.0

        def num() -> float:
            nonlocal i
            v = float(tokens[i])
            i += 1
            return v

        while i < len(tokens):
            t = tokens[i]
            if t.isalpha():
                cmd = t
                i += 1
                if cmd == "Z":
                    self.cairo.cairo_close_path(self.cr)
                    continue
            elif cmd == "M":
                cmd = "L"
            if cmd == "M":
                cx, cy = num(), num()
                self.cairo.cairo_move_to(self.cr, cx, cy)
            elif cmd == "L":
                cx, cy = num(), num()
                self.cairo.cairo_line_to(self.cr, cx, cy)
            elif cmd == "H":
                cx = num()
                self.cairo.cairo_line_to(self.cr, cx, cy)
            elif cmd == "V":
                cy = num()
                self.cairo.cairo_line_to(self.cr, cx, cy)
            elif cmd == "Q":
                qx, qy, ex, ey = num(), num(), num(), num()
                c1x = cx + (2.0 / 3.0) * (qx - cx)
                c1y = cy + (2.0 / 3.0) * (qy - cy)
                c2x = ex + (2.0 / 3.0) * (qx - ex)
                c2y = ey + (2.0 / 3.0) * (qy - ey)
                self.cairo.cairo_curve_to(self.cr, c1x, c1y, c2x, c2y, ex, ey)
                cx, cy = ex, ey

        self.cairo.cairo_set_source_rgb(self.cr, *INK)
        self.cairo.cairo_set_fill_rule(self.cr, CAIRO_FILL_RULE_EVEN_ODD)
        self.cairo.cairo_fill(self.cr)
        self.cairo.cairo_set_fill_rule(self.cr, CAIRO_FILL_RULE_WINDING)
        self.cairo.cairo_restore(self.cr)

    def place_image_in_mat(
        self,
        img_path: Path,
        x: float,
        y: float,
        w: float,
        h: float,
        pad: float = 12.0,
        lossless: bool = False,
        max_px: int = 1400,
    ):
        self.rect(x, y, w, h, MAT)

        im = Image.open(img_path)
        if im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            im = bg
        else:
            im = im.convert("RGB")

        limit = min(max_px, 900) if lossless else max_px
        if max(im.size) > limit:
            im.thumbnail((limit, limit), Image.Resampling.LANCZOS)

        iw, ih = im.size
        if lossless:
            tmp_png = ROOT / ".astro" / f"_tmp_pdf_{len(self.keepalive)}.png"
            tmp_png.parent.mkdir(parents=True, exist_ok=True)
            im.save(tmp_png, format="PNG", optimize=True)
            img_surf = self.cairo.cairo_image_surface_create_from_png(
                str(tmp_png).encode("utf-8")
            )
            tmp_png.unlink(missing_ok=True)
            self.keepalive.append(img_surf)
        else:
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=84, subsampling=0, optimize=True)
            raw_bytes = buf.getvalue()
            c_buf = ctypes.create_string_buffer(raw_bytes)
            self.keepalive.append(c_buf)
            img_surf = self.cairo.cairo_image_surface_create(CAIRO_FORMAT_RGB24, iw, ih)
            self.cairo.cairo_surface_set_mime_data(
                img_surf,
                b"image/jpeg",
                ctypes.addressof(c_buf),
                len(raw_bytes),
                None,
                None,
            )
            self.keepalive.append(img_surf)

        avail_w = w - 2 * pad
        avail_h = h - 2 * pad
        scale = min(avail_w / iw, avail_h / ih)
        draw_w = iw * scale
        draw_h = ih * scale
        dx = x + (w - draw_w) / 2
        dy = y + (h - draw_h) / 2

        self.cairo.cairo_save(self.cr)
        self.cairo.cairo_translate(self.cr, dx, dy)
        self.cairo.cairo_scale(self.cr, scale, scale)
        self.cairo.cairo_set_source_surface(self.cr, img_surf, 0.0, 0.0)
        self.cairo.cairo_paint(self.cr)
        self.cairo.cairo_restore(self.cr)

    def start_page(self, outline_title: str, show_back: bool = True):
        if self.page_num > 0:
            self.cairo.cairo_show_page(self.cr)
        self.page_num += 1
        self.rect(0, 0, PAGE_W, PAGE_H, WHITE)
        self.cairo.cairo_pdf_surface_add_outline(
            self.surf,
            CAIRO_PDF_OUTLINE_ROOT,
            outline_title.encode("utf-8"),
            f"page={self.page_num}".encode("utf-8"),
            0,
        )
        if show_back:
            self.link_text("<< Contents", 36.0, 44.0, "page=1", size=8.5, color=INK)
        self.text(
            f"{self.page_num} / {self.total_pages}",
            756.0,
            584.0,
            size=8.3,
            color=MUTED,
            align="right",
        )

    def finish(self):
        self.cairo.cairo_show_page(self.cr)
        self.cairo.cairo_destroy(self.cr)
        self.cairo.cairo_surface_finish(self.surf)
        for img_surf in self.keepalive:
            if isinstance(img_surf, int):
                self.cairo.cairo_surface_destroy(img_surf)
        for ff in self.font_faces.values():
            self.cairo.cairo_font_face_destroy(ff)
        self.cairo.cairo_surface_destroy(self.surf)


def build_portfolio():
    doc = PortfolioDoc(OUT_PDF)

    # ------------------------------------------------------------------
    # Page 1: Cover & Contents
    # ------------------------------------------------------------------
    doc.start_page("Contents", show_back=False)
    doc.draw_wordmark(504.0, 32.0, 214.0)

    x0 = 118.0
    doc.text("Print & packaging production portfolio:", x0, 46.0, size=9.2, color=INK)

    toc = [
        ("1. ", "NC General Assembly · Variable-data stationery (2026)", 2),
        ("2. ", "NC General Assembly · Signage, stickers & volume VDP (2024–2026)", 3),
        ("3. ", "Print Split Calculator · Multi-press scheduling (2026)", 4),
        ("4. ", "Creative Printing promo box (2020)", 5),
        ("5. ", "Apple pie tuck box (2020)", 6),
        ("6. ", "Flexo spot plates & 12,500 labels on press (2019–2020)", 7),
        ("7. ", "About & contact", 8),
    ]
    y = 78.0
    for prefix, title, target_page in toc:
        pw = doc.text(prefix, x0, y, size=9.0, color=INK)
        doc.link_text(title, x0 + pw, y, f"page={target_page}", size=9.0, color=INK)
        y += 16.0

    y += 22.0
    y = doc.paragraph(
        "Hi, I’m Noah, a print production specialist preparing print-ready files "
        "for variable-data mailings, signage, packaging, and narrow-web flexo, "
        "including dielines, named spot plates, flexo distortion, and press QA.",
        x0,
        y,
        max_w=470.0,
        size=9.0,
        leading=14.0,
        color=BODY,
    )
    y += 10.0
    y = doc.paragraph(
        "Currently handling variable-data workflows, signage, and digital press "
        "output at the NC General Assembly print shop in Raleigh. Looking for "
        "in-person roles (happy to relocate) or remote work.",
        x0,
        y,
        max_w=470.0,
        size=9.0,
        leading=14.0,
        color=BODY,
    )

    y += 18.0
    doc.dashed_rule(x0, 594.0, y)
    y += 22.0
    doc.paragraph(
        "Selected work, 2019–2026. Current 2024–2026 in-house production comes "
        "first; earlier packaging and flexo presswork follows. Every entry notes "
        "its plates, structure, and whether it was in-house production or coursework.",
        x0,
        y,
        max_w=470.0,
        size=8.4,
        leading=13.0,
        color=MUTED,
    )

    # ------------------------------------------------------------------
    # Page 2: NCGA Variable-Data Stationery (2026)
    # ------------------------------------------------------------------
    doc.start_page("NCGA Variable-Data Stationery (2026)")

    doc.place_image_in_mat(
        ASSETS / "ncga-stationery" / "letterhead-house.png",
        118.0,
        36.0,
        408.0,
        220.0,
        pad=10.0,
    )
    doc.text(
        "Letterhead editor: locked state seal, masthead, and print-accurate preview",
        118.0,
        270.0,
        size=8.1,
        color=BODY,
    )

    doc.place_image_in_mat(
        ASSETS / "ncga-stationery" / "envelope-editor.png",
        118.0,
        286.0,
        408.0,
        214.0,
        pad=10.0,
    )
    doc.text(
        "Envelope editor: official building picker and one-pass recipient merge",
        118.0,
        514.0,
        size=8.1,
        color=BODY,
    )

    rx, rw = 548.0, 208.0
    y = 46.0
    doc.text("NCGA Variable-Data Stationery", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2026 · in-house production, NC General Assembly · #vdp #prepress",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "Official stationery system for all 170 NC legislators. One legislator "
        "record drives locked letterhead and envelope templates, keeping the "
        "state seal, licensed type, margins, and ink colors consistent across "
        "every repeat order.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "A merge step lays each recipient’s address and letter body onto the "
        "template so mailings run in one pass instead of two on the shop’s "
        "Xanté En/Press. Both the browser merge and Python CLI output flat "
        "PDF 1.3 files with automated page-size, page-count, and transparency "
        "QA manifests.",
        rx,
        y,
        rw,
    )
    y += 9.0
    doc.spec_table(
        [
            ("Scope", "170 legislators, letterhead & envelopes"),
            ("Press", "Xanté En/Press digital press (50% fewer passes)"),
            ("Output", "Flat PDF 1.3, transparency audit, QA manifest"),
            ("Built with", "HTML/CSS/JS browser merge & Python CLI pipeline"),
            ("Note", "Internal tool; screenshots use fictional legislator data"),
        ],
        rx,
        y,
        label_w=64.0,
        total_w=rw,
    )

    # ------------------------------------------------------------------
    # Page 3: NCGA Signage, Stickers & Volume Mailings (2024–2026)
    # ------------------------------------------------------------------
    doc.start_page("NCGA Signage, Stickers & Volume Mailings (2024–2026)")

    doc.place_image_in_mat(
        ASSETS / "ncga-signage-and-volume-print" / "ncga-tabletop-display.png",
        118.0,
        36.0,
        186.0,
        460.0,
        pad=14.0,
    )
    doc.text("Tabletop display, 12 × 20 in", 118.0, 512.0, size=8.1, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "ncga-signage-and-volume-print" / "ncga-stickers-cutcontour.png",
        318.0,
        36.0,
        208.0,
        460.0,
        pad=14.0,
    )
    # Magenta legend line matching original portfolio
    doc.cairo.cairo_set_source_rgb(doc.cr, *CUTCONTOUR_MAG)
    doc.cairo.cairo_set_line_width(doc.cr, 1.3)
    doc.cairo.cairo_move_to(doc.cr, 318.0, 509.0)
    doc.cairo.cairo_line_to(doc.cr, 332.0, 509.0)
    doc.cairo.cairo_stroke(doc.cr)
    doc.text("CutContour, 2 in round, 12-up", 337.0, 512.0, size=8.1, color=BODY)

    y = 46.0
    doc.text("NCGA Signage & Volume Mailings", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2024–2026 · in-house production · #pos #stickers #vdp",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "The 12 × 20 in career fair tabletop sign was built to the display "
        "vendor’s template and corrected to vendor spec before press. The 2-in "
        "round visitor sticker is imposed 12-up on letter with its cut path "
        "on a 0.25 pt CutContour spot plate set to overprint.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "For high-volume duplex constituent mailings (7 × 5 in, 11k–25k "
        "pieces), I wrote a Python script that imposes merged VDP PDFs 2-up on "
        "letter in cut-and-stack order and splits them into 500-sheet press "
        "files so every stack stays in postal order after cutting.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "Also designed the official logo for the NCGA America 250 Committee.",
        rx,
        y,
        rw,
    )
    y += 8.0
    y = doc.spec_table(
        [
            ("Display", "12 × 20 in tabletop sign, vendor template"),
            ("Stickers", "2 in round, 12-up; CutContour 0.25 pt overprint"),
            ("VDP", "2-up cut-and-stack Python imposition, 500-sheet chunks"),
        ],
        rx,
        y,
        label_w=58.0,
        total_w=rw,
    )
    # Compact stack sequence table (like original page 8)
    y += 6.0
    doc.text("File", rx, y, size=8.0, color=MUTED)
    doc.text("Top stack", rx + 56.0, y, size=8.0, color=MUTED)
    doc.text("Bottom stack", rx + 132.0, y, size=8.0, color=MUTED)
    y += 12.0
    for f_col, t_col, b_col in (
        ("part-01", "1–500", "501–1000"),
        ("…", "…", "…"),
        ("part-12", "11001–11063", "11064–11126"),
    ):
        doc.text(f_col, rx, y, size=8.0, color=BODY)
        doc.text(t_col, rx + 56.0, y, size=8.0, color=BODY)
        doc.text(b_col, rx + 132.0, y, size=8.0, color=BODY)
        y += 11.5

    # ------------------------------------------------------------------
    # Page 4: Print Split Calculator (2026)
    # ------------------------------------------------------------------
    doc.start_page("Print Split Calculator (2026)")

    doc.place_image_in_mat(
        ASSETS / "print-split-calculator" / "calculator-full.png",
        118.0,
        36.0,
        408.0,
        460.0,
        pad=14.0,
    )
    doc.text(
        "Built-in example: 25 originals × 55 copies → 3 printers (KM 1, 2, 4) in 4m 22s",
        118.0,
        512.0,
        size=8.1,
        color=BODY,
    )

    y = 46.0
    doc.text("Print Split Calculator", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2026 · in-house production, NC General Assembly · #workflow #press",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "An internal press-floor scheduling tool that turns originals, copies, "
        "press speeds, staggered setup time, and a minimum time-saving "
        "threshold into a recommended machine split: which printers to run, in "
        "what order, and how many copies to send each.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "Handles multi-file runs with color-tagged queue ordering and ships as "
        "one self-contained HTML file with zero dependencies or network access "
        "so operators can run it on any shop workstation.",
        rx,
        y,
        rw,
    )
    y += 10.0
    doc.spec_table(
        [
            ("Inputs", "Originals, copies, press IPM, setup time, threshold"),
            ("Output", "Recommended machines, sequence & per-press copy split"),
            ("Format", "Single offline HTML/CSS/JS file, shop defaults reset"),
            ("Impact", "Eliminates operator guesswork on high-volume runs"),
        ],
        rx,
        y,
        label_w=54.0,
        total_w=rw,
    )

    # ------------------------------------------------------------------
    # Page 5: Creative Printing Promo Box (2020)
    # ------------------------------------------------------------------
    doc.start_page("Creative Printing Promo Box (2020)")

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "promo-box-folded.jpg",
        118.0,
        36.0,
        214.0,
        460.0,
        pad=14.0,
    )
    doc.text("Printed and folded", 118.0, 512.0, size=8.1, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "promo-box-fold-detail.jpg",
        346.0,
        36.0,
        180.0,
        238.0,
        pad=10.0,
    )
    doc.text("Detail: art and tagline across a fold", 346.0, 288.0, size=8.1, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "promo-box-lid.jpg",
        346.0,
        312.0,
        180.0,
        184.0,
        pad=10.0,
    )
    doc.text("Detail: logo on the tuck lid", 346.0, 512.0, size=8.1, color=BODY)

    y = 46.0
    doc.text("Creative Printing Promo Box", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2020 · in-house production, Creative Printing, Boone, NC · #packaging #carton",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "A self-promo cube box for the commercial print shop I worked at. The "
        "shop had surplus box stock on hand, so I designed a promo carton to "
        "put it to use: a storefront scene wraps all four sides, the tagline "
        "runs continuously along the bottom edge across the folds, and the "
        "logo sits on the tuck lid.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "The artwork breaks cleanly at every crease so the scene and tagline "
        "register once the box is folded.",
        rx,
        y,
        rw,
    )
    y += 10.0
    doc.spec_table(
        [
            ("Structure", "Cube carton, ~3 × 3 × 3 in, tuck top, surplus stock"),
            ("Detail", "Wraparound art and copy registered across folds"),
            ("Status", "Printed and assembled in-house"),
        ],
        rx,
        y,
        label_w=64.0,
        total_w=rw,
    )

    # ------------------------------------------------------------------
    # Page 6: Apple Pie Tuck Box (2020)
    # ------------------------------------------------------------------
    doc.start_page("Apple Pie Tuck Box (2020)")

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "apple-pie-folded.png",
        118.0,
        36.0,
        196.0,
        460.0,
        pad=14.0,
    )
    doc.text("Folded: front + info panel", 118.0, 512.0, size=8.1, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "apple-pie-flat.png",
        328.0,
        36.0,
        198.0,
        216.0,
        pad=10.0,
    )
    doc.text("Printed flat, CMYK", 328.0, 266.0, size=8.1, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "apple-pie-dieline.png",
        328.0,
        282.0,
        198.0,
        214.0,
        pad=10.0,
        lossless=True,
    )
    # Cut / crease legend matching original page 2
    doc.cairo.cairo_set_source_rgb(doc.cr, *CUT_RED)
    doc.cairo.cairo_set_line_width(doc.cr, 1.1)
    doc.cairo.cairo_move_to(doc.cr, 328.0, 509.0)
    doc.cairo.cairo_line_to(doc.cr, 342.0, 509.0)
    doc.cairo.cairo_stroke(doc.cr)
    doc.text("cut", 346.0, 512.0, size=8.1, color=BODY)

    doc.cairo.cairo_save(doc.cr)
    doc.cairo.cairo_set_source_rgb(doc.cr, *CREASE_BLUE)
    doc.cairo.cairo_set_line_width(doc.cr, 1.1)
    dashes = (ctypes.c_double * 2)(2.2, 1.6)
    doc.cairo.cairo_set_dash(doc.cr, dashes, 2, 0.0)
    doc.cairo.cairo_move_to(doc.cr, 372.0, 509.0)
    doc.cairo.cairo_line_to(doc.cr, 388.0, 509.0)
    doc.cairo.cairo_stroke(doc.cr)
    doc.cairo.cairo_restore(doc.cr)
    doc.text("crease", 392.0, 512.0, size=8.1, color=BODY)
    doc.text("Artios plates", 526.0, 512.0, size=8.1, color=MUTED, align="right")

    y = 46.0
    doc.text("Apple Pie Tuck Box", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2020 · coursework, GCM 3525 Packaging Design & Production · #packaging #carton",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "A reverse-tuck carton for a single apple hand pie, built on an "
        "ArtiosCAD dieline. Cut, crease, and print registration stay on their "
        "own named spot plates so the die-maker and printer each get clean "
        "separations.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "Product name and net weight sit on the front (bottom 30% for net "
        "weight). The right panel carries Nutrition Facts, ingredients, "
        "allergen statement, and distributor copy; the UPC-A sits on the "
        "bottom flap.",
        rx,
        y,
        rw,
    )
    y += 10.0
    doc.spec_table(
        [
            ("Structure", "Reverse tuck end, ~1.9 × 1.3 × 5.4 in"),
            ("Plates", "CMYK + Artios_Cut, Artios_Crease, registration"),
            (
                "Required",
                "Net weight, Nutrition Facts, ingredients, allergen, distributor, UPC-A",
            ),
            ("Software", "ArtiosCAD, Illustrator, Photoshop"),
        ],
        rx,
        y,
        label_w=64.0,
        total_w=rw,
    )

    # ------------------------------------------------------------------
    # Page 7: Flexo Spot Plates & 12,500 Labels on Press (2019–2020)
    # ------------------------------------------------------------------
    doc.start_page("Flexo Spot Plates & 12,500 Labels on Press (2019–2020)")

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "flexo-press-run.jpg",
        118.0,
        36.0,
        162.0,
        460.0,
        pad=10.0,
    )
    doc.text("Mountaineer Printing, App State", 118.0, 512.0, size=7.8, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "flexo-distorted-3spot.png",
        294.0,
        36.0,
        232.0,
        180.0,
        pad=10.0,
        max_px=1200,
    )
    doc.text("Three-spot distorted proof with bearer bars", 294.0, 230.0, size=7.9, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "flexo-composite.png",
        294.0,
        246.0,
        232.0,
        116.0,
        pad=10.0,
        max_px=700,
    )
    doc.text("Two-color label composite", 294.0, 376.0, size=7.9, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "flexo-plate-yellow.png",
        294.0,
        390.0,
        110.0,
        106.0,
        pad=8.0,
        max_px=550,
    )
    doc.rect(294.0, 505.5, 6.5, 6.5, PMS_116)
    doc.text("Plate 1, PMS 116 C", 304.0, 512.0, size=7.6, color=BODY)

    doc.place_image_in_mat(
        ASSETS / "earlier-packaging-and-flexo" / "flexo-plate-black.png",
        416.0,
        390.0,
        110.0,
        106.0,
        pad=8.0,
        max_px=550,
    )
    doc.rect(416.0, 505.5, 6.5, 6.5, INK)
    doc.text("Plate 2, Black", 426.0, 512.0, size=7.6, color=BODY)

    y = 46.0
    doc.text("Flexo Plates & 12,500 Labels", rx, y, size=9.4, color=INK)
    y += 13.0
    y = doc.paragraph(
        "2019–2020 · App State print lab & Mountaineer Printing · #flexo #prepress",
        rx,
        y,
        rw,
        size=8.2,
        leading=11.8,
        color=MUTED,
    )
    y += 8.0
    y = doc.paragraph(
        "Narrow-web roll labels separated into named spot plates and distorted "
        "around the cylinder to compensate for photopolymer plate stretch on "
        "mounting, with bearer bars and die layouts matched to 44T and 88T "
        "cylinders.",
        rx,
        y,
        rw,
    )
    y += 7.0
    y = doc.paragraph(
        "On press at Mountaineer Printing, I ran 25 rolls of 500 semi-gloss "
        "campus dining labels start to finish: mounting plates, registering "
        "to the rotary die-cut, threading waste matrix, and troubleshooting "
        "stripping.",
        rx,
        y,
        rw,
    )
    y += 9.0
    doc.spec_table(
        [
            ("Inks", "2-color (PMS 116 C + K); 3-spot (169 C, 9380 C, 072 C)"),
            ("Distort", "92.9% on 44T (5.5 in); 96.5% on 88T (11 in)"),
            ("Formula", "(R − K) / R, K = 2π × (0.067 − 0.005 in) ≈ 0.39 in"),
            ("Press run", "25 rolls × 500 = 12,500 labels (1 × 2.5 in, rewound)"),
            ("Stock", "Platinum semi-gloss adhesive, die-cut"),
        ],
        rx,
        y,
        label_w=60.0,
        total_w=rw,
    )

    # ------------------------------------------------------------------
    # Page 8: About & Contact
    # ------------------------------------------------------------------
    doc.start_page("About & Contact")

    ax, aw = 118.0, 384.0
    y = 46.0
    doc.text("About", ax, y, size=9.4, color=INK)
    y += 13.0
    doc.text("Raleigh, NC · open to relocating & remote", ax, y, size=8.4, color=MUTED)
    y += 22.0
    y = doc.paragraph(
        "I’m a print production specialist with 7+ years in prepress, "
        "variable-data workflows, signage, and commercial print. I currently "
        "handle VDP production, digital press output, and Adobe layout at the "
        "NC General Assembly print shop. Before that, I worked in print and "
        "web production at Creative Printing in Boone, NC.",
        ax,
        y,
        aw,
        size=9.0,
        leading=14.0,
    )
    y += 10.0
    y = doc.paragraph(
        "I focus on the technical side of production: accurate dielines, "
        "correctly named spot plates, clean flexo distortion, flat press-ready "
        "PDFs, and automated QA before a job hits press.",
        ax,
        y,
        aw,
        size=9.0,
        leading=14.0,
    )
    y += 16.0
    doc.dashed_rule(ax, ax + aw, y)
    y += 20.0
    doc.spec_table(
        [
            ("Software", "InDesign, Illustrator, Photoshop, Acrobat Pro; ArtiosCAD (coursework)"),
            ("Prepress", "Dielines, CutContour & spot plates, overprint, flexo distortion, imposition, preflight"),
            ("Data / VDP", "InDesign Data Merge, Python & HTML/CSS/JS workflow tools, CSV cleanup"),
            ("Press", "Production digital presses (Xanté En/Press, Fiery CWS), narrow-web flexo"),
            ("School", "B.S. Graphic Arts & Imaging Technology, Appalachian State, 2020 (Cross-Media Production, General Business minor)"),
        ],
        ax,
        y,
        label_w=72.0,
        total_w=aw,
        size=8.4,
        leading=12.6,
        row_gap=5.0,
    )

    cx, cw = 548.0, 208.0
    cy = 46.0
    doc.text("Contact:", cx, cy, size=9.4, color=INK)
    cy += 24.0
    for idx, (label, uri) in enumerate(
        [
            ("hi@nm.works", "mailto:hi@nm.works"),
            ("nm.works", "https://nm.works"),
            ("linkedin.com/in/noahzm", "https://www.linkedin.com/in/noahzm/"),
        ],
        start=1,
    ):
        pw = doc.text(f"{idx}. ", cx, cy, size=9.0, color=INK)
        doc.link_text(label, cx + pw, cy, f"uri='{uri}'", size=9.0, color=INK)
        cy += 16.0

    cy += 16.0
    cy = doc.paragraph(
        "Looking for print production, packaging, or graphic design roles, "
        "ideally in person (happy to relocate) or remote. Email is the "
        "quickest way to reach me.",
        cx,
        cy,
        cw,
        size=8.8,
        leading=13.5,
    )
    cy += 10.0
    doc.text("- Noah", cx, cy, size=8.8, color=BODY)

    doc.finish()
    print(f"wrote {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_portfolio()
