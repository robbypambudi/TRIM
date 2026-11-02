"""Helper deck gaya ITS (dari skill presentasi-its), ditambah mode tanpa template.

Mode tanpa template: kanvas 20 x 11,25 in kosong + chrome sederhana (strip atas, footer navy,
nomor halaman). Bila template ITS asli tersedia, ganti `new_slide()` dengan duplicate_slide()
dari skill; semua fungsi gambar di bawah tetap sama.
"""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

NAVY, BLUE, YELLOW = "233D80", "0F75BC", "F5B21A"
BLUE_LT, YELLOW_LT, MUTED, GOLD, ROW_ALT = "EAF2FB", "FFF5DA", "556075", "9A6B00", "F6F9FD"
WHITE = "FFFFFF"
FONT = "Work Sans"
CHAIN = ["Experiment", "Measurement", "Observation", "Problem", "Research Q.", "Contribution", "Evaluation"]


def new_deck():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(20), Inches(11.25)
    return prs


def new_slide(prs, bg=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    if bg:
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(bg)
    return s


def text(slide, x, y, w, h, s, size=18, color=NAVY, weight="", bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None):
    """s: str, list paragraf, atau list of list [(teks, bold)] untuk run campuran."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = s if isinstance(s, list) else [s]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        parts = para if isinstance(para, list) else [(para, bold)]
        for t, b in parts:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = f"{FONT} {weight}".strip()
            f.size = Pt(size)
            f.bold = b or weight in ("SemiBold", "ExtraBold")  # tetap tebal bila Work Sans tidak terpasang
            f.color.rgb = RGBColor.from_string(color)
    return tb


def box(slide, x, y, w, h, fill=BLUE_LT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05, line=None):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line:
        sp.line.color.rgb = RGBColor.from_string(line)
        sp.line.width = Pt(1.5)
    else:
        sp.line.fill.background()
    sp.shadow.inherit = False
    style = sp._element.find(qn("p:style"))
    if style is not None:
        sp._element.remove(style)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = radius
    return sp


def label_box(slide, x, y, w, h, title, body=None, fill=NAVY, color=WHITE, tsize=19, bsize=14,
              align=PP_ALIGN.CENTER):
    """Kotak berisi judul tebal (+ isi opsional), teks di tengah vertikal."""
    box(slide, x, y, w, h, fill=fill)
    paras = [[(title, True)]]
    tb = text(slide, x + 0.15, y + 0.08, w - 0.30, h - 0.16, paras, size=tsize, color=color,
              weight="SemiBold", align=align, anchor=MSO_ANCHOR.MIDDLE)
    if body:
        p = tb.text_frame.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = body
        r.font.name = FONT
        r.font.size = Pt(bsize)
        r.font.color.rgb = RGBColor.from_string(color)
    return tb


def badge(slide, x, y, label, d=0.70, fill=BLUE, color=WHITE, size=20):
    o = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    tf = o.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = f"{FONT} ExtraBold"
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(color)
    return o


def chevron(slide, x, y, w=0.28, h=0.45):
    return box(slide, x, y, w, h, fill=YELLOW, shape=MSO_SHAPE.CHEVRON)


def arrow(slide, x1, y1, x2, y2, color=NAVY, width=2.25):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = RGBColor.from_string(color)
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def polyline(slide, pts, color=NAVY, width=3):
    """pts: [(x, y)] dalam inci."""
    fb = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]), scale=1.0)
    fb.add_line_segments([(Inches(x), Inches(y)) for x, y in pts[1:]], close=False)
    sp = fb.convert_to_shape()
    sp.fill.background()
    sp.line.color.rgb = RGBColor.from_string(color)
    sp.line.width = Pt(width)
    return sp


def _slidenum(slide, x, y, w, h, color):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    fld = p._p.makeelement(qn("a:fld"), {"id": "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", "type": "slidenum"})
    rpr = fld.makeelement(qn("a:rPr"), {"lang": "id-ID", "sz": "1400", "b": "1"})
    sf = rpr.makeelement(qn("a:solidFill"), {})
    sf.append(sf.makeelement(qn("a:srgbClr"), {"val": color}))
    rpr.append(sf)
    rpr.append(rpr.makeelement(qn("a:latin"), {"typeface": f"{FONT} SemiBold"}))
    fld.append(rpr)
    t = fld.makeelement(qn("a:t"), {})
    t.text = "‹#›"
    fld.append(t)
    p._p.append(fld)


def chrome(slide, chain_step=None):
    """Chrome slide konten: identitas kecil di atas, strip rantai riset, footer navy + nomor."""
    text(slide, 0.82, 0.42, 9.0, 0.35, "INSTITUT TEKNOLOGI SEPULUH NOPEMBER  ·  KOMPUTASI AWAN",
         size=12, color=MUTED, weight="SemiBold")
    if chain_step is not None:
        steps = chain_step if isinstance(chain_step, (list, tuple)) else [chain_step]
        x, w, gap = 9.30, 1.30, 0.17
        for i, name in enumerate(CHAIN):
            on = i in steps
            box(slide, x, 0.36, w, 0.46, fill=YELLOW if on else BLUE_LT, radius=0.3)
            text(slide, x, 0.36, w, 0.46, name, size=10.5, color=NAVY,
                 weight="SemiBold" if on else "", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            if i < len(CHAIN) - 1:
                text(slide, x + w, 0.36, gap, 0.46, "›", size=13, color=MUTED,
                     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            x += w + gap
    box(slide, 0, 10.55, 20, 0.70, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
    box(slide, 0, 10.55, 0.82, 0.70, fill=YELLOW, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 1.10, 10.55, 14, 0.70,
         "Tugas 1 · Cloud Experimental Environment · Magister Informatika ITS · 2026",
         size=13, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    _slidenum(slide, 17.5, 10.55, 1.68, 0.70, WHITE)


def header(slide, kicker, title):
    text(slide, 0.82, 1.42, 15.00, 0.45, kicker.upper(), size=17, color=BLUE, weight="SemiBold")
    text(slide, 0.82, 1.82, 18.40, 1.00, title, size=42, color=NAVY, weight="ExtraBold")


def bullets(slide, x, y, w, h, items, size=19, color=NAVY, bullet_color=BLUE, space=10):
    tb = text(slide, x, y, w, h, items, size=size, color=color)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "292608")
        pPr.set("indent", "-292608")
        p.space_after = Pt(space)
        buClr = pPr.makeelement(qn("a:buClr"), {})
        buClr.append(buClr.makeelement(qn("a:srgbClr"), {"val": bullet_color}))
        buFont = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
        buChar = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        for e in (buClr, buFont, buChar):
            pPr.append(e)
    return tb


def callout(slide, label, body, y=8.75, h=1.25, size=19):
    box(slide, 0.82, y, 18.36, h, fill=NAVY)
    tb = text(slide, 1.20, y, 17.60, h, [[(label + " ", True), (body, False)]],
              size=size, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    tb.text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string(YELLOW)


def stat_card(slide, x, y, w, h, number, label, fill=BLUE_LT, ncolor=NAVY, lcolor=NAVY, nsize=46, lsize=16):
    box(slide, x, y, w, h, fill=fill)
    text(slide, x + 0.30, y + 0.18, w - 0.60, 0.95, number, size=nsize, color=ncolor, weight="ExtraBold")
    text(slide, x + 0.30, y + 1.15, w - 0.60, h - 1.25, label, size=lsize, color=lcolor)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def table(slide, x, y, w, rows, col_widths, row_h=0.69, size=17, highlight_rows=()):
    """rows[0] = header. Kolom pertama = label (biru muda). highlight_rows diwarnai kuning muda."""
    n_r, n_c = len(rows), len(rows[0])
    gt = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(row_h * n_r))
    tbl = gt.table
    tblPr = tbl._tbl.tblPr
    for k in ("bandRow", "firstRow"):
        tblPr.set(k, "0")
    style_id = tblPr.find(qn("a:tableStyleId"))
    if style_id is not None:
        style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    for i in range(n_r):
        tbl.rows[i].height = Inches(row_h)
        for j in range(n_c):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.15)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            if i == 0:
                fill, col, wt, b, sz = NAVY, WHITE, "SemiBold", True, size
            elif i in highlight_rows:
                fill, col, wt, b, sz = YELLOW_LT, NAVY, "SemiBold" if j == 0 else "", j == 0, size
            elif j == 0:
                fill, col, wt, b, sz = BLUE_LT, NAVY, "SemiBold", True, size
            else:
                fill, col, wt, b, sz = (WHITE if i % 2 else ROW_ALT), NAVY, "", False, size
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor.from_string(fill)
            tf = c.text_frame
            tf.word_wrap = True
            r = tf.paragraphs[0].add_run()
            r.text = str(rows[i][j])
            r.font.name = f"{FONT} {wt}".strip()
            r.font.size = Pt(sz)
            r.font.bold = b
            r.font.color.rgb = RGBColor.from_string(col)
    return gt


def bar_chart(slide, x, y, w, h, categories, values, highlight=None, horizontal=False,
              number_format="0", label_size=14):
    cd = CategoryChartData()
    cd.categories = categories
    cd.add_series("S1", values)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.name = FONT
    ch.font.size = Pt(label_size)
    ch.font.color.rgb = RGBColor.from_string(NAVY)
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = number_format
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.bold = True
    va, ca = ch.value_axis, ch.category_axis
    va.has_major_gridlines = False
    va.visible = False
    ca.format.line.color.rgb = RGBColor.from_string("B8C4D4")
    ca.tick_labels.font.size = Pt(label_size)
    if horizontal:
        ca.reverse_order = True
    ser = plot.series[0]
    hl = set(highlight or [])
    for i in range(len(values)):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = RGBColor.from_string(YELLOW if i in hl else NAVY)
    return gf
