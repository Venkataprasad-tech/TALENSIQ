"""Candidate-safe PDF score report (TALENSIQ).

The PDF is generated from the *approved* ``CandidateReport.snapshot`` only,
so it can never contain transcripts, internal notes or admin-only data.
It is attached to the result e-mail and can also be downloaded from the
candidate portal and the admin workspace.
"""
from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# --------------------------------------------------------------------------
# Brand + palette
# --------------------------------------------------------------------------
BRAND_NAME = "TALENSIQ"
BRAND_TAGLINE = "AI-POWERED TALENT INTELLIGENCE"

EMBER = colors.HexColor("#ff6a1a")
EMBER_LIGHT = colors.HexColor("#ff8a3d")
EMBER_DARK = colors.HexColor("#e8500a")
EMBER_SOFT = colors.HexColor("#fff1e8")
INK = colors.HexColor("#0b0b0c")
TEXT = colors.HexColor("#1f2430")
MUTED = colors.HexColor("#6b7280")
LINE = colors.HexColor("#e5e7eb")
TRACK = colors.HexColor("#eceef2")
GREEN = colors.HexColor("#16a34a")
AMBER = colors.HexColor("#d97706")
RED = colors.HexColor("#dc2626")

PAGE_W, PAGE_H = A4
MARGIN_X = 18 * mm
HEADER_H = 24 * mm
FOOTER_H = 16 * mm

# --------------------------------------------------------------------------
# Level bands (based on the overall 0-100 interview score)
# --------------------------------------------------------------------------
LEVELS: list[tuple[float, str, str]] = [
    (85, "Expert", "Outstanding performance. Your answers were accurate, well reasoned and clearly explained."),
    (70, "Advanced", "Strong performance. You show solid command of the role with only a few gaps to close."),
    (55, "Proficient", "Good working knowledge. Sharpening depth and precision will move you to the next level."),
    (40, "Developing", "You have the basics in place. Focused practice on the areas below will raise your level quickly."),
    (0, "Foundational", "You are early in your journey. Build the core concepts first, then practise explaining them."),
]

DIMENSION_LABELS = {
    "answer_correctness": "Answer correctness",
    "technical_knowledge": "Technical knowledge",
    "problem_solving_and_reasoning": "Problem solving & reasoning",
    "communication_clarity": "Communication clarity",
    "communication": "Communication clarity",
    "skill_and_role_alignment": "Skill & role alignment",
}

DIMENSION_TIPS = {
    "answer_correctness": "Revise the core facts and definitions for your role, then check each answer against a trusted source before moving on.",
    "technical_knowledge": "Pick one core topic a week, build a small working example, and explain how and why it works.",
    "problem_solving_and_reasoning": "Practise thinking aloud: state the problem, list options, compare trade-offs, then justify your choice.",
    "communication_clarity": "Answer in three steps: the direct answer, a short reason, one concrete example. Practise out loud and keep it concise.",
    "communication": "Answer in three steps: the direct answer, a short reason, one concrete example. Practise out loud and keep it concise.",
    "skill_and_role_alignment": "Compare your skills with the job description, then build one project or example that proves each missing skill.",
}


def performance_level(score: float | int | None) -> tuple[str, str]:
    """Return (level name, one-line description) for an overall 0-100 score."""
    value = float(score or 0)
    for threshold, name, description in LEVELS:
        if value >= threshold:
            return name, description
    return LEVELS[-1][1], LEVELS[-1][2]


# --------------------------------------------------------------------------
# Text helpers (Helvetica is a Latin-1 font)
# --------------------------------------------------------------------------
_REPLACEMENTS = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2022": "-", "\u2026": "...", "\u00a0": " ",
}
_OMITTED = "(Non-Latin text omitted - see your online report.)"


def _safe(value: Any) -> str:
    text = str(value or "").strip()
    for old, new in _REPLACEMENTS.items():
        text = text.replace(old, new)
    cleaned = text.encode("cp1252", "ignore").decode("cp1252").strip()
    if text and not cleaned:
        return _OMITTED
    return cleaned


def _p(value: Any) -> str:
    """Escaped text that is safe inside a reportlab Paragraph."""
    return escape(_safe(value))


def _label(key: str) -> str:
    return DIMENSION_LABELS.get(key) or key.replace("_", " ").capitalize()


def _fmt_date(value: Any) -> str:
    try:
        return datetime.fromisoformat(str(value)).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return "Not available"


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _safe(value).lower()).strip("-") or "report"


def report_pdf_filename(snapshot: dict[str, Any]) -> str:
    try:
        stamp = datetime.fromisoformat(str(snapshot.get("interview_date"))).strftime("%Y%m%d")
    except (TypeError, ValueError):
        stamp = datetime.utcnow().strftime("%Y%m%d")
    return f"TALENSIQ-Report-{_slug(snapshot.get('job_role') or 'interview')}-{stamp}.pdf"


# --------------------------------------------------------------------------
# Logo drawn as vector art (same T-in-Q mark used in the web app)
# --------------------------------------------------------------------------
def draw_logo(canvas, x: float, y: float, size: float) -> None:
    """Draw the orange tile + white T-in-Q mark with its lower-left corner at x, y."""
    canvas.saveState()
    canvas.setFillColor(EMBER)
    canvas.roundRect(x, y, size, size, size * 0.28, stroke=0, fill=1)
    canvas.setFillColor(EMBER_LIGHT)
    canvas.roundRect(x, y + size * 0.5, size, size * 0.5, size * 0.28, stroke=0, fill=1)
    canvas.setFillColor(EMBER)
    canvas.roundRect(x, y, size, size * 0.62, size * 0.28, stroke=0, fill=1)

    pad = size * 0.14
    unit = (size - 2 * pad) / 32.0

    def px(svg_x: float) -> float:
        return x + pad + svg_x * unit

    def py(svg_y: float) -> float:
        return y + pad + (32.0 - svg_y) * unit

    canvas.setStrokeColor(colors.white)
    canvas.setFillColor(colors.white)
    canvas.setLineWidth(2.8 * unit)
    canvas.setLineCap(1)
    canvas.setLineJoin(1)
    # Q ring (gap at the lower right where the tail leaves)
    canvas.arc(px(4.5), py(25.5), px(25.5), py(4.5), -25, 320)
    canvas.line(px(22.4), py(22.4), px(28), py(28))
    # T
    canvas.line(px(10), py(11.6), px(20), py(11.6))
    canvas.line(px(15), py(11.6), px(15), py(20.2))
    # spark
    spark = canvas.beginPath()
    points = [(25.2, 5.4), (26, 7.6), (28.2, 8.4), (26, 9.2), (25.2, 11.4), (24.4, 9.2), (22.2, 8.4), (24.4, 7.6)]
    spark.moveTo(px(points[0][0]), py(points[0][1]))
    for sx, sy in points[1:]:
        spark.lineTo(px(sx), py(sy))
    spark.close()
    canvas.drawPath(spark, stroke=0, fill=1)
    canvas.restoreState()


# --------------------------------------------------------------------------
# Custom flowables
# --------------------------------------------------------------------------
class ScoreGauge(Flowable):
    """Circular score gauge: ring + big score + '/100'."""

    def __init__(self, score: float, size: float = 42 * mm):
        super().__init__()
        self.score = max(0.0, min(100.0, float(score or 0)))
        self.size = size
        self.width = size
        self.height = size

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c = self.canv
        s = self.size
        stroke = 4.2 * mm
        inset = stroke / 2 + 0.6 * mm
        c.saveState()
        c.setLineCap(1)
        c.setLineWidth(stroke)
        c.setStrokeColor(TRACK)
        c.circle(s / 2, s / 2, s / 2 - inset, stroke=1, fill=0)
        if self.score > 0:
            c.setStrokeColor(EMBER)
            c.arc(inset, inset, s - inset, s - inset, 90, -360 * self.score / 100.0)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 26)
        shown = f"{self.score:.0f}" if float(self.score).is_integer() else f"{self.score:.1f}"
        c.drawCentredString(s / 2, s / 2 - 2 * mm, shown)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 9)
        c.drawCentredString(s / 2, s / 2 - 8.5 * mm, "out of 100")
        c.restoreState()


class DimensionBar(Flowable):
    """One skill row: label, progress bar (0-5) and value."""

    def __init__(self, label: str, value: float, width: float):
        super().__init__()
        self.label = label
        self.value = max(0.0, min(5.0, float(value)))
        self.width = width
        self.height = 11 * mm

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c = self.canv
        label_w = 62 * mm
        value_w = 30 * mm
        bar_x = label_w
        bar_w = self.width - label_w - value_w
        bar_h = 3.2 * mm
        y = self.height / 2 - bar_h / 2
        tone = GREEN if self.value >= 4 else EMBER if self.value >= 3 else RED
        word = "Strong" if self.value >= 4 else "Good" if self.value >= 3 else "Needs focus"

        c.saveState()
        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(0, self.height / 2 - 1.2 * mm, self.label)
        c.setFillColor(TRACK)
        c.roundRect(bar_x, y, bar_w, bar_h, bar_h / 2, stroke=0, fill=1)
        fill_w = max(bar_h, bar_w * self.value / 5.0) if self.value > 0 else 0
        if fill_w:
            c.setFillColor(tone)
            c.roundRect(bar_x, y, fill_w, bar_h, bar_h / 2, stroke=0, fill=1)
        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawRightString(self.width, self.height / 2 + 0.6 * mm, f"{self.value:.1f} / 5")
        c.setFillColor(tone)
        c.setFont("Helvetica", 7.5)
        c.drawRightString(self.width, self.height / 2 - 3.6 * mm, word)
        c.restoreState()


# --------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------
def _styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=10, leading=14.5, textColor=TEXT)
    return {
        "base": base,
        "h1": ParagraphStyle("h1", parent=base, fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK),
        "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=4, spaceAfter=6),
        "eyebrow": ParagraphStyle("eyebrow", parent=base, fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=EMBER, spaceAfter=3),
        "meta_label": ParagraphStyle("meta_label", parent=base, fontSize=7.5, leading=10, textColor=MUTED),
        "meta_value": ParagraphStyle("meta_value", parent=base, fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=INK),
        "level": ParagraphStyle("level", parent=base, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=EMBER_DARK),
        "small": ParagraphStyle("small", parent=base, fontSize=8.5, leading=12, textColor=MUTED),
        "bullet": ParagraphStyle("bullet", parent=base, leftIndent=11, bulletIndent=0, spaceAfter=3.5),
    }


# --------------------------------------------------------------------------
# Page furniture
# --------------------------------------------------------------------------
def _page_furniture(report_ref: str):
    def draw(canvas, doc):
        canvas.saveState()
        # header band
        canvas.setFillColor(INK)
        canvas.rect(0, PAGE_H - HEADER_H, PAGE_W, HEADER_H, stroke=0, fill=1)
        canvas.setFillColor(EMBER)
        canvas.rect(0, PAGE_H - HEADER_H - 1.1 * mm, PAGE_W, 1.1 * mm, stroke=0, fill=1)
        draw_logo(canvas, MARGIN_X, PAGE_H - HEADER_H + 4.5 * mm, 15 * mm)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 15)
        canvas.drawString(MARGIN_X + 19 * mm, PAGE_H - HEADER_H + 11.6 * mm, "TALENS")
        offset = canvas.stringWidth("TALENS", "Helvetica-Bold", 15)
        canvas.setFillColor(EMBER_LIGHT)
        canvas.drawString(MARGIN_X + 19 * mm + offset, PAGE_H - HEADER_H + 11.6 * mm, "IQ")
        canvas.setFillColor(colors.HexColor("#9a9a95"))
        canvas.setFont("Helvetica", 6.6)
        canvas.drawString(MARGIN_X + 19 * mm, PAGE_H - HEADER_H + 6.4 * mm, BRAND_TAGLINE)
        canvas.setFillColor(colors.HexColor("#d4d4d0"))
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawRightString(PAGE_W - MARGIN_X, PAGE_H - HEADER_H + 10.6 * mm, "INTERVIEW PERFORMANCE REPORT")
        # footer
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN_X, FOOTER_H, PAGE_W - MARGIN_X, FOOTER_H)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(MARGIN_X, FOOTER_H - 5 * mm, f"TALENSIQ  |  Understand Talent. Evaluate Potential.  |  {report_ref}")
        canvas.drawRightString(PAGE_W - MARGIN_X, FOOTER_H - 5 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------
def build_report_pdf(
    snapshot: dict[str, Any],
    *,
    report_id: str | None = None,
    version: int | None = None,
) -> bytes:
    """Render the candidate-safe PDF for an approved report snapshot."""
    st = _styles()
    content_w = PAGE_W - 2 * MARGIN_X
    score = snapshot.get("overall_score")
    level_name, level_text = performance_level(score)

    ref_parts = []
    if report_id:
        ref_parts.append(f"Report {str(report_id)[:8].upper()}")
    if version:
        ref_parts.append(f"v{version}")
    report_ref = " ".join(ref_parts) or "Candidate report"

    story: list[Any] = []

    # ---- title + meta -----------------------------------------------------
    story.append(Paragraph("YOUR RESULTS", st["eyebrow"]))
    story.append(Paragraph("Interview Performance Report", st["h1"]))
    story.append(Spacer(1, 5 * mm))

    def meta_cell(label: str, value: str):
        return [Paragraph(label.upper(), st["meta_label"]), Paragraph(_p(value) or "-", st["meta_value"])]

    meta = Table(
        [[
            meta_cell("Candidate", snapshot.get("candidate_name") or "-"),
            meta_cell("Role", snapshot.get("job_role") or "-"),
            meta_cell("Interview date", _fmt_date(snapshot.get("interview_date"))),
        ]],
        colWidths=[content_w * 0.38, content_w * 0.37, content_w * 0.25],
    )
    meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f8f9")),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("LINEAFTER", (0, 0), (-2, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(meta)
    story.append(Spacer(1, 7 * mm))

    # ---- score card -------------------------------------------------------
    right = [
        Paragraph("YOUR LEVEL", st["eyebrow"]),
        Paragraph(escape(level_name), st["level"]),
        Spacer(1, 2 * mm),
        Paragraph(escape(level_text), st["base"]),
        Spacer(1, 2.5 * mm),
        Paragraph(
            "Level is based on your overall interview score: Expert 85+, Advanced 70-84, "
            "Proficient 55-69, Developing 40-54, Foundational below 40.",
            st["small"],
        ),
    ]
    card = Table([[ScoreGauge(score or 0), right]], colWidths=[52 * mm, content_w - 52 * mm])
    card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), EMBER_SOFT),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#ffd6bd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(card)
    story.append(Spacer(1, 7 * mm))

    # ---- summary ----------------------------------------------------------
    summary = _p(snapshot.get("evaluation_summary"))
    if summary:
        story.append(KeepTogether([Paragraph("Summary", st["h2"]), Paragraph(summary, st["base"])]))
        story.append(Spacer(1, 6 * mm))

    # ---- skill breakdown --------------------------------------------------
    skills = {k: v for k, v in (snapshot.get("skill_assessment") or {}).items() if isinstance(v, (int, float))}
    if skills:
        rows: list[Any] = [Paragraph("Skill breakdown", st["h2"])]
        for key, value in skills.items():
            rows.append(DimensionBar(_label(key), value, content_w))
        story.append(KeepTogether(rows))
        story.append(Spacer(1, 5 * mm))

    # ---- strengths --------------------------------------------------------
    strengths = [s for s in (snapshot.get("strengths") or []) if _safe(s)]
    if strengths:
        block: list[Any] = [Paragraph("Your strengths", st["h2"])]
        for item in strengths:
            block.append(Paragraph(_p(item), st["bullet"], bulletText="+"))
        story.append(KeepTogether(block))
        story.append(Spacer(1, 5 * mm))

    # ---- improvement areas ------------------------------------------------
    improvements = [s for s in (snapshot.get("improvement_areas") or []) if _safe(s)]
    if improvements:
        block = [Paragraph("Areas to improve", st["h2"])]
        for number, item in enumerate(improvements, start=1):
            block.append(Paragraph(_p(item), st["bullet"], bulletText=f"{number}."))
        story.append(KeepTogether(block))
        story.append(Spacer(1, 5 * mm))

    # ---- next steps (two lowest skills) -----------------------------------
    if skills:
        weakest = sorted(skills.items(), key=lambda pair: pair[1])[:2]
        steps: list[Any] = [Paragraph("How to level up next", st["h2"])]
        for key, value in weakest:
            if value >= 4.5:
                continue
            tip = DIMENSION_TIPS.get(key)
            if tip:
                steps.append(Paragraph(f"<b>{escape(_label(key))}:</b> {escape(tip)}", st["bullet"], bulletText="-"))
        if len(steps) > 1:
            story.append(KeepTogether(steps))
            story.append(Spacer(1, 5 * mm))

    # ---- disclaimer -------------------------------------------------------
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        "This report is an AI-assisted evaluation of your interview answers, reviewed and approved by the "
        "recruiting team before release. It reflects this interview only and is meant to help you understand "
        "your current level and where to improve. It is not a final hiring decision.",
        st["small"],
    ))

    buffer = io.BytesIO()
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=HEADER_H + 10 * mm,
        bottomMargin=FOOTER_H + 6 * mm,
        title="TALENSIQ Interview Performance Report",
        author="TALENSIQ",
        subject="Interview performance report",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=_page_furniture(report_ref))])
    doc.build(story)
    return buffer.getvalue()