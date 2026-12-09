"""PDF report generation. Renders only what the analysis actually produced."""

from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import AnalysisReport, State

LOGO = Path(__file__).parent / "assets" / "plagix-logo.png"  # 339x300 px
BRAND = colors.HexColor("#4338ca")
MUTED = colors.HexColor("#555b6e")

METHODOLOGY = [
    "External plagiarism (free search mode): distinctive sentences are searched on the web (Tavily) and in academic "
    "metadata (OpenAlex). The full text is then compared with each returned page or abstract (exact 8-word passages, "
    "near-duplicate sentences with TF-IDF cosine >= 0.80). Only sources the searches returned can be matched.",
    "External plagiarism (Copyleaks mode, when enabled): the percentage is the provider's aggregated score; overlapping "
    "matches are counted once.",
    "AI detection: the configured provider (GPTZero by default) returns class probabilities and a predicted class. "
    "PLAGIX shows these values as returned and maps the predicted class to a descriptive category.",
    "Local similarity: exact 8-word passages and near-duplicate sentences (TF-IDF cosine >= 0.80) against reference "
    "texts supplied by the user. Internal duplication: sentences repeating earlier sentences of the same document.",
    "Citations: basic APA/MLA/Chicago pattern checks; DOIs verified against Crossref metadata where consented.",
    "AI-assisted summary (optional): a Groq-hosted language model rephrases completed results only. Links, DOIs and "
    "percentages not present in the analysis are removed. It does not detect AI authorship.",
]
LIMITATIONS = [
    "A similarity score is not a finding of plagiarism. Quotations, citations and common phrases can match legitimately.",
    "Coverage is limited to the sources the searches or provider can access. Content that was not returned cannot be matched, "
    "so a low score is not proof of originality. Academic matches are against abstracts only, not full papers.",
    "AI detection is probabilistic and can be wrong in both directions. It is not proof of authorship.",
    "Modules marked as unavailable, failed, timed out or not consented produced no result and are not scored.",
]
DISCLAIMER = (
    "This report is an automated aid for review by a qualified person. PLAGIX makes no determination of academic "
    "misconduct. Decisions should consider the full context, the original sources and the author's explanation."
)


def _styles():
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=ss["Title"], textColor=BRAND, fontSize=20, spaceAfter=4),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], textColor=BRAND, spaceBefore=10, spaceAfter=4),
        "body": ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13),
        "small": ParagraphStyle("s", parent=ss["BodyText"], fontSize=8, leading=10.5, textColor=MUTED),
        "mark": ParagraphStyle("m", parent=ss["BodyText"], fontSize=9, leading=12, leftIndent=8,
                               borderPadding=4, backColor=colors.HexColor("#fff4d6")),
    }


def _table(rows, widths=None):
    t = Table(rows, colWidths=widths, hAlign="LEFT", repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0fb")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9cde0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return t


def _status_line(st, s) -> Paragraph:
    msg = f" — {escape(st.message)}" if st.message else ""
    return Paragraph(f"<b>Status:</b> {escape(st.state.value)} ({escape(st.provider)}){msg}", s["small"])


def _p(text: str, style) -> Paragraph:
    return Paragraph(escape(text), style)


def render_pdf(r: AnalysisReport) -> bytes:
    s = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="PLAGIX Analysis Report", author="PLAGIX Plagiarism & AI Detector")
    el = []
    if LOGO.exists():
        logo = Image(str(LOGO), width=22 * mm, height=22 * mm * 300 / 339)
        logo.hAlign = "LEFT"
        el.append(logo)
    el += [Paragraph("PLAGIX Plagiarism &amp; AI Detector", s["title"]), _p("Analysis report", s["small"]), Spacer(1, 6)]

    d = r.document
    el.append(_table([
        ["Document", "Analysed (UTC)", "Words", "Characters", "Sentences"],
        [Paragraph(escape(d.name), s["body"]), r.created_at.strftime("%Y-%m-%d %H:%M"), d.words, d.characters, d.sentences],
    ], [60 * mm, 35 * mm, 20 * mm, 25 * mm, 22 * mm]))
    if not r.completed:
        el.append(Spacer(1, 4))
        el.append(_p("Note: some modules were still in progress when this report was generated.", s["small"]))
    for w in r.warnings:
        el.append(_p("Warning: " + w, s["small"]))

    text = r.text or ""

    # --- AI-assisted summary (Groq) — only if the user generated one
    summ = r.assisted.get("report_summary")
    if summ and summ.state == "completed" and summ.text:
        el.append(_p("AI-assisted summary", s["h2"]))
        el.append(_p(f"{summ.label}. Model: {summ.model}.", s["small"]))
        for para in [x for x in summ.text.split(chr(10)) if x.strip()]:
            el.append(_p(para, s["body"]))
        for w in summ.warnings:
            el.append(_p("Note: " + w, s["small"]))

    # --- Plagiarism
    el.append(_p("External plagiarism check", s["h2"]))
    if r.plagiarism is None:
        el.append(_p("Not requested.", s["body"]))
    else:
        p = r.plagiarism
        el.append(_status_line(p.status, s))
        if p.status.state == State.COMPLETED:
            el.append(_p(f"External similarity: {p.external_similarity_percent:.1f}%", s["body"]))
            el.append(_p(p.external_similarity_note, s["small"]))
            if p.method == "search_compare":
                el.append(_p(
                    f"Identical (exact passage) words: {p.identical_words} · Near-duplicate sentence words: {p.minor_changed_words}",
                    s["body"]))
                if p.academic_similarity_percent is not None:
                    el.append(_p(f"Academic (OpenAlex abstracts) similarity: {p.academic_similarity_percent:.1f}%", s["body"]))
                if p.coverage:
                    c = p.coverage
                    el.append(_p(
                        f"Coverage: {c.sentences_queried} of {c.sentences_total} sentences searched · {c.web_searches} web "
                        f"searches · {c.academic_searches} academic searches · {c.candidates_compared} sources compared. "
                        + c.note, s["small"]))
            else:
                el.append(_p(
                    f"Identical words: {p.identical_words} · Minor changes: {p.minor_changed_words} · "
                    f"Related meaning: {p.related_meaning_words}", s["body"]))
            if p.sources:
                rows = [["Source", "Type", "Matched words"]]
                for src in p.sources[:40]:
                    extra = src.url or ""
                    if src.doi:
                        extra = f"DOI {src.doi}" + (f" · {src.year}" if src.year else "")
                    label = escape(src.title) + (f"<br/><font size=7 color='#555b6e'>{escape(extra)}</font>" if extra else "")
                    pct = f"{src.matched_words}" + (f" ({src.similarity_percent:.1f}%)" if src.similarity_percent is not None else "")
                    rows.append([Paragraph(label, s["body"]), src.category, pct])
                el.append(Spacer(1, 4))
                el.append(_table(rows, [115 * mm, 30 * mm, 25 * mm]))
            spans = sorted(p.highlights, key=lambda h: h.start)[:20]
            if spans and text:
                el.append(_p("Matching passages (first 20)", s["h2"]))
                for h in spans:
                    el.append(Paragraph(f"<i>{escape(h.kind)}</i>: {escape(text[h.start:h.end][:500])}", s["mark"]))
                    el.append(Spacer(1, 3))

    # --- AI
    el.append(_p("AI writing detection", s["h2"]))
    if r.ai_detection is None:
        el.append(_p("Not requested.", s["body"]))
    else:
        a = r.ai_detection
        el.append(_status_line(a.status, s))
        if a.status.state == State.COMPLETED:
            el.append(_p(f"Result: {a.category}", s["body"]))
            if a.class_probabilities:
                el.append(_p("Provider class probabilities: " + ", ".join(
                    f"{k} {v * 100:.1f}%" for k, v in a.class_probabilities.items()), s["body"]))
            if a.confidence_category:
                el.append(_p(f"Provider confidence: {a.confidence_category}", s["body"]))
            if a.provider_message:
                el.append(_p(f"Provider message: {a.provider_message}", s["small"]))
            flagged = [x for x in a.sentences if x.highlighted_as_ai]
            if flagged:
                el.append(_p(f"Sentences highlighted by the provider ({len(flagged)}):", s["body"]))
                for x in flagged[:20]:
                    el.append(Paragraph(escape(x.text[:500]), s["mark"]))
                    el.append(Spacer(1, 3))
        for lim in a.limitations:
            el.append(_p("• " + lim, s["small"]))

    # --- Local similarity & duplication
    el.append(_p("Local similarity and duplication", s["h2"]))
    if r.local_similarity and r.local_similarity.status.state == State.COMPLETED:
        ls = r.local_similarity
        el.append(_p(f"Similarity to supplied references: {ls.similarity_percent:.1f}% ({ls.matched_words} of {ls.total_words} words)", s["body"]))
        el.append(_p(ls.note, s["small"]))
        rows = [["Reference", "Matched words", "Cosine", "Fingerprint containment"]]
        for ref in ls.references:
            rows.append([Paragraph(escape(ref.title), s["body"]), ref.matched_words, f"{ref.document_cosine:.2f}", f"{ref.fingerprint_containment * 100:.0f}%"])
        el.append(_table(rows, [80 * mm, 28 * mm, 22 * mm, 40 * mm]))
    if r.duplication:
        el.append(_status_line(r.duplication.status, s))
        if r.duplication.status.state == State.COMPLETED:
            el.append(_p(f"Internal duplication: {r.duplication.duplication_percent:.1f}% "
                         f"({len(r.duplication.pairs)} repeated sentence(s))", s["body"]))
            el.append(_p(r.duplication.note, s["small"]))

    # --- Grammar
    if r.grammar:
        el.append(_p("Grammar and writing", s["h2"]))
        g = r.grammar
        el.append(_status_line(g.status, s))
        if g.readability:
            el.append(_p("Readability: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in g.readability.items()), s["body"]))
        if g.issues:
            rows = [["Category", "Text", "Message"]]
            for i in g.issues[:40]:
                rows.append([i.category, Paragraph(escape(text[i.start:i.end][:80]), s["body"]), Paragraph(escape(i.message), s["body"])])
            el.append(_table(rows, [30 * mm, 50 * mm, 90 * mm]))
        el.append(_p(g.local_checks_note, s["small"]))

    # --- Citations
    if r.citations:
        el.append(_p("Citations", s["h2"]))
        c = r.citations
        el.append(_status_line(c.status, s))
        el.append(_p(f"Detected style: {c.detected_style or 'not determined'} · In-text citations: {c.in_text_citations} · "
                     f"Reference entries: {len(c.entries)} · DOIs: {len(c.dois_found)}", s["body"]))
        for w in c.warnings:
            el.append(_p("Warning: " + w, s["body"]))
        if c.entries:
            rows = [["Entry", "DOI check"]]
            for e in c.entries[:40]:
                rows.append([Paragraph(escape(e.text[:300]), s["body"]), e.verification])
            el.append(_table(rows, [140 * mm, 30 * mm]))
        el.append(_p(c.note, s["small"]))

    # --- Provider status, methodology, limitations
    el.append(PageBreak())
    el.append(_p("Provider status", s["h2"]))
    rows = [["Module", "Provider", "State", "Message"]]
    for st in r.statuses:
        rows.append([st.module, st.provider, st.state.value, Paragraph(escape(st.message or "—"), s["body"])])
    el.append(_table(rows, [27 * mm, 38 * mm, 31 * mm, 74 * mm]))
    el.append(_p("Methodology", s["h2"]))
    el.extend(_p("• " + m, s["body"]) for m in METHODOLOGY)
    el.append(_p("Limitations", s["h2"]))
    el.extend(_p("• " + m, s["body"]) for m in LIMITATIONS)
    el.append(_p("Disclaimer", s["h2"]))
    el.append(_p(DISCLAIMER, s["body"]))
    el.append(Spacer(1, 6))
    el.append(_p(f"Report ID: {r.job_id}", s["small"]))

    def _footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 10 * mm, "PLAGIX Plagiarism & AI Detector — automated analysis, review required")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {_doc.page}")
        canvas.restoreState()

    doc.build(el, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
