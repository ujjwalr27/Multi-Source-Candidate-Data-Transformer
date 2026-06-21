"""Render the Stage 1 design doc to a single-page PDF.

Reproducible build of the deliverable from the same content as docs/DESIGN.md.
Single full-width column, tuned to fit exactly one Letter page. Run:

    uv run --with reportlab python docs/build_design_pdf.py

ASCII-only body text is used on purpose: ReportLab's built-in fonts lack many
Unicode glyphs (math symbols / arrows), which would render as black boxes.
"""

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

OUT = Path(__file__).resolve().parents[1] / "Ujjwal_Rai_ujjwal3654@gmail.com_Eightfold.pdf"

PAGE_W, PAGE_H = letter
LEFT = RIGHT = 42
TOP = 64          # leaves room for the drawn header band
BOTTOM = 38

NAVY = colors.HexColor("#163a66")
GREY = colors.HexColor("#555555")
INK = colors.HexColor("#1a1a1a")

body = ParagraphStyle("body", fontName="Helvetica", fontSize=8.4, leading=10.4,
                      spaceAfter=3, alignment=0, textColor=INK)  # left-aligned: avoids
                      # justification gaps on lines full of long code tokens
h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10, leading=12,
                   spaceBefore=7, spaceAfter=2.5, textColor=NAVY)
code = ParagraphStyle("code", fontName="Courier-Bold", fontSize=8, leading=10,
                      spaceAfter=4, textColor=colors.HexColor("#222222"))
bullet = ParagraphStyle("bullet", parent=body, spaceAfter=2)


def draw_header(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica-Bold", 15)
    canvas.setFillColor(NAVY)
    canvas.drawString(LEFT, PAGE_H - 34,
                      "Multi-Source Candidate Data Transformer  -  Stage 1 Design")
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(GREY)
    canvas.drawString(LEFT, PAGE_H - 48, "Ujjwal Rai    |    ujjwal3654@gmail.com")
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.2)
    canvas.line(LEFT, PAGE_H - 55, PAGE_W - RIGHT, PAGE_H - 55)
    canvas.restoreState()


def blist(items):
    return ListFlowable(
        [ListItem(Paragraph(t, bullet), leftIndent=10, value="•") for t in items],
        bulletType="bullet", leftIndent=10, bulletFontSize=7, spaceBefore=1, spaceAfter=3,
    )


def build(out_path=OUT):
    doc = SimpleDocTemplate(
        str(out_path), pagesize=letter, leftMargin=LEFT, rightMargin=RIGHT,
        topMargin=TOP, bottomMargin=BOTTOM, title="Stage 1 Design", author="Ujjwal Rai",
    )

    s = []
    s.append(Paragraph("Problem", h))
    s.append(Paragraph(
        "Ingest candidate data from many heterogeneous sources and emit one canonical "
        "profile per candidate: fixed fields, normalized formats, deduplicated across "
        "sources, with provenance and confidence per value. Guiding rule: "
        "<b>wrong-but-confident is worse than honestly-empty</b> - never invent, prefer "
        "null, make every choice deterministic and explainable.", body))

    s.append(Paragraph("Pipeline", h))
    s.append(Paragraph("load -&gt; extract -&gt; normalize -&gt; merge -&gt; score -&gt; "
                       "project -&gt; validate", code))
    s.append(blist([
        "<b>load / extract</b> - one adapter per source discovers its files and emits "
        "(path, value, source, method) candidates; adapters never raise (a bad source is "
        "logged and skipped). The ATS adapter holds the source-&gt;canonical remap table.",
        "<b>normalize</b> - phones-&gt;E.164, dates-&gt;YYYY-MM, country-&gt;ISO-3166 "
        "alpha-2, skills-&gt;canonical names; unparseable input -&gt; null.",
        "<b>merge</b> - entity resolution + conflict resolution (below). &nbsp; "
        "<b>score</b> - confidence per value/skill + overall.",
        "<b>project</b> - config-driven reshaping into the requested output. &nbsp; "
        "<b>validate</b> - projected output checked against the requested schema.",
    ]))

    s.append(Paragraph("Canonical schema &amp; normalized formats", h))
    s.append(Paragraph(
        "Canonical record = candidate_id, full_name, emails[], phones[], "
        "location{city,region,country}, links{linkedin,github,portfolio,other[]}, "
        "headline, years_experience, skills[{name,confidence,sources[]}], "
        "experience[{company,title,start,end,summary}], "
        "education[{institution,degree,field,end_year}], "
        "provenance[{field,source,method}], overall_confidence.", body))
    s.append(Paragraph(
        "<b>Formats:</b> phones E.164 (+14155550132); dates YYYY-MM (year-only kept as "
        "YYYY); country ISO-3166 alpha-2; skills a canonical dictionary + synonym map "
        "(js-&gt;JavaScript), unknown skills retained.", body))

    s.append(Paragraph("Merge / conflict resolution", h))
    s.append(blist([
        "<b>Match keys</b> (union-find): normalized email; normalized profile URL "
        "(GitHub/LinkedIn); fallback name+company. Simple and explainable - no fuzzy ML.",
        "<b>Scalar winner</b>: fixed source priority ats_json &gt; recruiter_csv &gt; "
        "resume &gt; github; ties break toward more agreeing sources, then lexically -&gt; "
        "fully deterministic.",
        "<b>Multi-valued</b> (emails, phones, links, skills): union + dedupe after "
        "normalization; primary = highest-priority source.",
    ]))

    s.append(Paragraph("Confidence", h))
    s.append(Paragraph(
        "Source base weights (ATS .90, CSV .85, resume .70, GitHub .60). Agreeing sources "
        "combine by <b>noisy-OR</b>: conf = 1 - product of (1 - w_i) over agreeing sources, "
        "capped at 0.99 - agreement raises confidence, certainty is never reached. "
        "overall_confidence = mean of populated core fields.", body))

    s.append(Paragraph("Configurable output (the twist)", h))
    s.append(Paragraph(
        "A runtime config (<b>data, not code</b>) drives a projection layer fully separate "
        "from the canonical record. It can select a subset of fields, remap from a "
        "canonical path (from: emails[0], skills[].name), set per-field normalization, "
        "toggle provenance/confidence, and choose on_missing = null | omit | error. A path "
        "resolver handles nesting, indexing and wildcard projection; the projected object "
        "is validated against the schema implied by the config. Same engine serves default "
        "and custom schemas.", body))

    s.append(Paragraph("Edge cases", h))
    s.append(blist([
        "<b>Garbage/empty source</b> -&gt; skip + warn, run succeeds.",
        "<b>Format-divergent duplicate phone</b> ((415) 555-0132 vs +1 415 555 0132) -&gt; "
        "one E.164 value, deduped, confidence boosted by agreement.",
        "<b>Unparseable phone</b> -&gt; null, never invented.",
        "<b>Partial date</b> (2021, Jan 2017) -&gt; YYYY / YYYY-MM, no fabricated month.",
        "<b>Skill synonyms/casing</b> -&gt; canonicalized; unknown skills kept.",
        "<b>on_missing: error</b> on an absent required field -&gt; explicit validation error.",
    ]))

    s.append(Paragraph("Deliberately left out (time pressure)", h))
    s.append(Paragraph(
        "LinkedIn source; ML/NLP resume parsing (high-precision heuristics; no free-form "
        "job-history parsing); live GitHub (fixture-cached for determinism); fuzzy-name "
        "matching; any UI beyond a CLI.", body))

    doc.build(s, onFirstPage=draw_header)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    build(target)
