"""
Report Tools — python-docx implementation (no Node.js)
"""
from __future__ import annotations
import re
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from .. import shared_state

BRAND_DARK        = "1F3864"
BRAND_MID         = "2E75B6"
BRAND_LIGHT       = "D6E4F0"
CRITICAL_BG       = "FFE0E0"
CRITICAL_BORDER   = "C00000"
WARNING_BG        = "FFF2CC"
WARNING_BORDER    = "ED7D31"
SUGGESTION_BG     = "E2EFDA"
SUGGESTION_BORDER = "70AD47"
TABLE_HEADER      = "1F3864"
TABLE_ALT         = "EBF3FB"
BORDER_LIGHT      = "CCCCCC"
TEXT_PRIMARY      = "1A1A1A"
TEXT_MUTED        = "595959"
WHITE             = "FFFFFF"


def set_report_author(name: str, title: str, email: str) -> str:
    """
    Stores the report author details used on the cover page and footer.

    Args:
        name:  Full name of the report author.
        title: Professional title, e.g. 'Senior Analytics Consultant'.
        email: Contact email address.

    Returns:
        Confirmation string with the saved details.
    """
    try:
        shared_state.set_author(name, title, email)
        return (
            f"Author details saved:\n"
            f"  Name  : {name}\n"
            f"  Title : {title}\n"
            f"  Email : {email}\n\n"
            "Ready to generate the report — just say the word."
        )
    except Exception as exc:
        return f"Failed to save author details: {exc}"


def generate_audit_report(output_filename: str = "gtm_audit_report.docx") -> str:
    """
    Generates a professional GTM audit report (.docx) from the stored analysis.

    The report follows the consultancy visual schema defined in the
    gtm-audit-report skill: cover block, executive summary dashboard,
    container structure, consent configuration, severity-coded audit findings,
    remediation plan, cleanup inventory, and verification checklist.

    Call set_report_author() first so the cover page shows the correct author.
    The file_reader must have loaded a GTM file and the gtm_analyzer must have
    run the full audit before calling this tool.

    Args:
        output_filename: Path for the output .docx file.

    Returns:
        Success message with the file path and finding counts, or an error.
    """
    try:
        return _generate(output_filename)
    except Exception as exc:
        import traceback
        return f"Report generation failed: {exc}\n\n{traceback.format_exc()}"


def _hex_to_rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def _font_color(font, hex_color: str) -> None:
    font.color.rgb = _hex_to_rgb(hex_color)

def _cell_shading(cell, fill: str) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def _para_shading(para, fill: str) -> None:
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)

def _cell_borders(cell, color: str = BORDER_LIGHT, left_thick: str | None = None) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side in ["top","left","bottom","right"]:
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "24" if side=="left" and left_thick else "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), left_thick if side=="left" and left_thick else color)
        tcBorders.append(b)
    tcPr.append(tcBorders)

def _col_width(cell, twips: int) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(twips))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)

def _top_border(para, color: str) -> None:
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), "4")
    top.set(qn("w:space"), "1")
    top.set(qn("w:color"), color)
    pBdr.append(top)
    pPr.append(pBdr)

def _spacing(para, before: int = 0, after: int = 120) -> None:
    pPr = para._p.get_or_add_pPr()
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(before))
    sp.set(qn("w:after"), str(after))
    pPr.append(sp)

def _h1(doc, text: str) -> None:
    p = doc.add_paragraph()
    _top_border(p, BRAND_MID)
    _spacing(p, 320, 160)
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(14); r.font.bold = True
    _font_color(r.font, BRAND_DARK)

def _h2(doc, text: str) -> None:
    p = doc.add_paragraph()
    _spacing(p, 240, 120)
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(11); r.font.bold = True
    _font_color(r.font, BRAND_MID)

def _body(doc, text: str) -> None:
    p = doc.add_paragraph()
    _spacing(p, 0, 100)
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(10)
    _font_color(r.font, TEXT_PRIMARY)

def _spacer(doc) -> None:
    p = doc.add_paragraph()
    _spacing(p, 0, 60)

def _header_cell(cell, text: str, width: int) -> None:
    _col_width(cell, width)
    _cell_shading(cell, TABLE_HEADER)
    _cell_borders(cell, TABLE_HEADER)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.font.name="Calibri"; r.font.size=Pt(9); r.font.bold=True
    _font_color(r.font, WHITE)

def _data_cell(cell, text: str, width: int, fill: str, bold: bool = False) -> None:
    _col_width(cell, width)
    _cell_shading(cell, fill)
    _cell_borders(cell)
    p = cell.paragraphs[0]
    r = p.add_run(str(text)[:200])
    r.font.name="Calibri"; r.font.size=Pt(9); r.font.bold=bold
    _font_color(r.font, TEXT_PRIMARY)

def _parse_findings(text: str) -> tuple[list, list, list]:
    critical, warnings, suggestions = [], [], []
    current = None
    for line in text.splitlines():
        s = line.strip()
        if "CRITICAL" in s.upper() and not s.startswith("•"): current = critical
        elif "WARNING" in s.upper() and not s.startswith("•"): current = warnings
        elif "SUGGESTION" in s.upper() and not s.startswith("•"): current = suggestions
        elif s.startswith("•") and current is not None:
            body = s.lstrip("•").strip()
            m = re.search(r"'([^']+)'", body)
            area = (m.group(1)[:20] if m else " ".join(body.split()[:3])[:20])
            current.append((area, body))
    return critical, warnings, suggestions

def _health_icon(count: int) -> str:
    return "✅" if count == 0 else ("⚠️" if count <= 2 else "🔴")


def _generate(output_filename: str) -> str:
    gtm_raw  = shared_state.get_gtm_data()
    analysis = shared_state.get_analysis()
    author   = shared_state.get_author()

    if gtm_raw is None:
        return "No GTM file loaded. Ask the file_reader to load a GTM JSON export first."
    if analysis is None:
        return "No analysis found. Ask the gtm_analyzer to run the full audit first."

    cv         = gtm_raw.get("containerVersion", {})
    container  = cv.get("container", {})
    c_name     = container.get("name", "Unknown Container")
    c_id       = container.get("publicId", "GTM-UNKNOWN")
    account_id = container.get("accountId", "—")
    export_ts  = gtm_raw.get("exportTime", "—")
    contexts   = ", ".join(container.get("usageContext", ["WEB"]))

    tags      = cv.get("tag", [])
    triggers  = cv.get("trigger", [])
    variables = cv.get("variable", [])
    folders   = cv.get("folder", [])

    paused = [t for t in tags if t.get("paused", False)]
    used_ids: set[str] = set()
    for t in tags:
        used_ids.update(t.get("firingTriggerId", []))
        used_ids.update(t.get("blockingTriggerId", []))
    orphans = [tr for tr in triggers
               if tr.get("triggerId") not in used_ids and tr.get("type") != "ALWAYS"]

    audit_date = datetime.now().strftime("%Y-%m-%d")
    month_year = datetime.now().strftime("%B %Y")
    author_name  = author.get("name")  or "GTM Audit Specialist"
    author_title = author.get("title") or "Analytics Consultant"
    author_email = author.get("email") or ""

    critical, warnings, suggestions = _parse_findings(analysis.get("summary", ""))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21); sec.page_height = Cm(29.7)
    for attr in ("left_margin","right_margin","top_margin","bottom_margin"):
        setattr(sec, attr, Cm(1.9))
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10)

    # ── COVER ────────────────────────────────────────────────────────────────
    p = doc.add_paragraph()
    _para_shading(p, BRAND_DARK)
    _spacing(p, 0, 0)
    r1 = p.add_run("GOOGLE TAG MANAGER")
    r1.font.name="Calibri"; r1.font.size=Pt(32); r1.font.bold=True
    _font_color(r1.font, WHITE)
    r1.add_break()
    r2 = p.add_run("Container Audit Report")
    r2.font.name="Calibri"; r2.font.size=Pt(16)
    _font_color(r2.font, BRAND_LIGHT)

    p2 = doc.add_paragraph()
    _para_shading(p2, BRAND_MID)
    r3 = p2.add_run(f"{c_id}  |  {contexts}  |  {c_name}")
    r3.font.name="Calibri"; r3.font.size=Pt(11)
    _font_color(r3.font, WHITE)

    _spacer(doc)

    cover_rows = [
        ("Audit Date", audit_date), ("Container ID", c_id),
        ("Container Name", c_name), ("Usage Context", contexts),
        ("Export Time", export_ts), ("Account ID", account_id),
        ("Audited by", f"{author_name} — {author_title}"),
        ("Contact", author_email),
    ]
    tbl = doc.add_table(rows=0, cols=2)
    tbl.style = "Table Grid"
    for label, value in cover_rows:
        row = tbl.add_row()
        lc = row.cells[0]; _col_width(lc,3000); _cell_shading(lc,BRAND_LIGHT); _cell_borders(lc)
        lr = lc.paragraphs[0].add_run(label)
        lr.font.name="Calibri"; lr.font.size=Pt(10); lr.font.bold=True; _font_color(lr.font,TEXT_PRIMARY)
        vc = row.cells[1]; _col_width(vc,6360); _cell_shading(vc,WHITE); _cell_borders(vc)
        vr = vc.paragraphs[0].add_run(value)
        vr.font.name="Calibri"; vr.font.size=Pt(10); _font_color(vr.font,TEXT_PRIMARY)

    _spacer(doc)

    # ── 1. EXECUTIVE SUMMARY ─────────────────────────────────────────────────
    _h1(doc, "1. Executive Summary")
    _body(doc, (
        f"This report presents the findings of a comprehensive Google Tag Manager "
        f"container audit conducted on {audit_date}. The analysis covers tag "
        f"configuration, trigger integrity, variable hygiene, and Google Consent "
        f"Mode v2 compliance."
    ))
    _spacer(doc)
    _h2(doc, "1.1 Key Statistics Dashboard")

    stats_tbl = doc.add_table(rows=1, cols=6)
    stats_tbl.style = "Table Grid"
    stat_data = [
        (str(len(tags)),"Tags"), (str(len(triggers)),"Triggers"),
        (str(len(variables)),"Variables"), (str(len(folders)),"Folders"),
        (str(len(paused)),"Paused Tags"), (str(len(orphans)),"Orphan Triggers"),
    ]
    fills6 = [WHITE, TABLE_ALT, WHITE, TABLE_ALT, WHITE, TABLE_ALT]
    for i,(count,label) in enumerate(stat_data):
        c = stats_tbl.rows[0].cells[i]
        _col_width(c,1560); _cell_shading(c,fills6[i]); _cell_borders(c)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p1 = c.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p1.add_run(count)
        r1.font.name="Calibri"; r1.font.size=Pt(22); r1.font.bold=True; _font_color(r1.font,BRAND_DARK)
        p2 = c.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(label)
        r2.font.name="Calibri"; r2.font.size=Pt(8); _font_color(r2.font,TEXT_MUTED)

    _spacer(doc)
    _h2(doc, "1.2 Overall Health Assessment")
    _body(doc, f"Critical issues requiring immediate attention : {len(critical)}")
    _body(doc, f"Warnings to address in next sprint            : {len(warnings)}")
    _body(doc, f"Suggestions for best-practice improvements   : {len(suggestions)}")
    _spacer(doc)

    # ── 4. AUDIT FINDINGS ────────────────────────────────────────────────────
    _h1(doc, "4. Audit Findings")

    for label, bg, border, items, prefix in [
        ("🔴  CRITICAL — Immediate Action Required",   CRITICAL_BG,   CRITICAL_BORDER,   critical,    "C"),
        ("⚠️  WARNINGS — Address in Next Sprint",       WARNING_BG,    WARNING_BORDER,    warnings,    "W"),
        ("💡  SUGGESTIONS — Backlog / Best Practice",  SUGGESTION_BG, SUGGESTION_BORDER, suggestions, "S"),
    ]:
        # Banner
        bt = doc.add_table(rows=1, cols=1); bt.style="Table Grid"
        bc = bt.rows[0].cells[0]
        _col_width(bc,9360); _cell_shading(bc,bg); _cell_borders(bc,color=WHITE,left_thick=border)
        br = bc.paragraphs[0].add_run(label)
        br.font.name="Calibri"; br.font.size=Pt(11); br.font.bold=True; _font_color(br.font,border)

        # Findings table
        ft = doc.add_table(rows=0, cols=4); ft.style="Table Grid"
        hrow = ft.add_row()
        for j,(hdr,w) in enumerate(zip(["ID","Area","Finding","Impact"],[720,1440,5040,2160])):
            _header_cell(hrow.cells[j], hdr, w)

        if not items:
            dr = ft.add_row()
            for j,(v,w) in enumerate(zip(["—","—","No findings in this category.","—"],[720,1440,5040,2160])):
                _data_cell(dr.cells[j], v, w, WHITE)
        else:
            for i,(area,body_text) in enumerate(items):
                dr = ft.add_row()
                for j,(v,w,bold) in enumerate(zip(
                    [f"{prefix}-{i+1:02d}", area, body_text, "See remediation plan"],
                    [720,1440,5040,2160],
                    [True,False,False,False]
                )):
                    _data_cell(dr.cells[j], v, w, bg, bold=bold)

        _spacer(doc)

    # ── 5. REMEDIATION PLAN ──────────────────────────────────────────────────
    _h1(doc, "5. Remediation Plan & Priority Matrix")
    SPRINT_FILLS = {"Sprint 1": CRITICAL_BG, "Sprint 2": WARNING_BG, "Backlog": SUGGESTION_BG}
    remed_data = (
        [("🔴", f"C-{i+1:02d}", b[:80], "Sprint 1", "High") for i,(a,b) in enumerate(critical)] +
        [("⚠️", f"W-{i+1:02d}", b[:80], "Sprint 2", "Med")  for i,(a,b) in enumerate(warnings)] +
        [("💡", f"S-{i+1:02d}", b[:80], "Backlog",  "Low")  for i,(a,b) in enumerate(suggestions)]
    )
    if remed_data:
        rt = doc.add_table(rows=0, cols=5); rt.style="Table Grid"
        rh = rt.add_row()
        for j,(hdr,w) in enumerate(zip(["Pri","ID","Action","Sprint","Effort"],[360,720,5760,1440,1080])):
            _header_cell(rh.cells[j], hdr, w)
        for idx,row_vals in enumerate(remed_data):
            rr = rt.add_row()
            fill = WHITE if idx%2==0 else TABLE_ALT
            for j,(v,w) in enumerate(zip(row_vals,[360,720,5760,1440,1080])):
                cell_fill = SPRINT_FILLS.get(str(v), fill) if j==3 else fill
                _data_cell(rr.cells[j], v, w, cell_fill)
    _spacer(doc)

    # ── 7. VERIFICATION CHECKLIST ────────────────────────────────────────────
    _h1(doc, "7. Post-Cleanup Verification Plan")
    _h2(doc, "7.1 Consent Mode Verification")
    for s in [
        "Open GTM Preview mode and navigate to the site.",
        "Inspect the dataLayer — confirm consent defaults fire before analytics tags.",
        "Accept cookies via CMP and verify analytics_storage transitions to 'granted'.",
    ]: _body(doc, f"• {s}")

    _h2(doc, "7.2 GA4 Data Quality Verification")
    for s in [
        "Open GA4 DebugView and verify page_view arrives once per page.",
        "Complete a test purchase — confirm the purchase event fires exactly once.",
        "Compare session counts against pre-audit baseline (±5% tolerance).",
    ]: _body(doc, f"• {s}")

    _h2(doc, "7.3 Performance Check")
    for s in [
        "Chrome DevTools Network tab — confirm no duplicate /collect requests.",
        "Verify all orphan triggers identified have been removed.",
    ]: _body(doc, f"• {s}")

    _h2(doc, "7.4 Version Publishing")
    for s in [
        f"Create GTM version with note: 'Post-audit cleanup — {audit_date}'.",
        "Publish and monitor GA4 Realtime for 24 hours.",
    ]: _body(doc, f"• {s}")

    # ── Footer ────────────────────────────────────────────────────────────────
    fp = sec.footer.paragraphs[0]
    fp.clear()
    _top_border(fp, BRAND_MID)
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run(f'{c_id}  "{c_name}"  |  Audit by {author_name}  |  {month_year}')
    fr.font.name="Calibri"; fr.font.size=Pt(8); _font_color(fr.font, TEXT_MUTED)

    out = Path(output_filename)
    doc.save(out)

    return (
        f"Audit report generated!\n\n"
        f"File    : {out.resolve()}\n"
        f"Author  : {author_name} ({author_title})\n"
        f"Client  : {c_name} — {c_id}\n"
        f"Date    : {audit_date}\n\n"
        f"Findings:\n"
        f"  Critical   : {len(critical)}\n"
        f"  Warnings   : {len(warnings)}\n"
        f"  Suggestions: {len(suggestions)}\n\n"
        f"Open in Microsoft Word or Google Docs."
    )
