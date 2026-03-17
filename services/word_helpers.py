"""
services/word_helpers.py
------------------------
Low-level python-docx helpers shared by both CertificateService and
ReportService.

Design principles
-----------------
- Every helper is a pure function that receives all state it needs;
  no global document reference is kept.
- All functions return the created element so callers can chain operations.
- Colours are expressed as hex strings WITHOUT a leading '#' because that
  is what python-docx RGBColor.from_string() expects.
- Sizes are expressed in Points (Pt) for type clarity.

Word-XML helpers (shade_cell, add_page_fields)
----------------------------------------------
Some Word features (shading, page-number fields) are not directly exposed
by the python-docx high-level API and require injecting raw OOXML elements
via the lxml/OxmlElement API.  Each such block is commented in detail.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


# ---------------------------------------------------------------------------
# Document-level defaults
# ---------------------------------------------------------------------------

def set_default_styles(doc: Document) -> None:
    """
    Configure page margins and default font for a newly created Document.

    Margins follow the BR-UTM document standard:
      top 1.6 cm, bottom 1.7 cm, left/right 1.9 cm.
    Font: Arial 10.3 pt (closest match to the institutional template).
    Headings are styled in dark navy (#123B63) to match the cover palette.
    """
    section = doc.sections[0]
    section.top_margin    = Cm(1.6)
    section.bottom_margin = Cm(1.7)
    section.left_margin   = Cm(1.9)
    section.right_margin  = Cm(1.9)

    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.3)

    # Apply consistent heading styles so the document outline is usable.
    heading_sizes = {"Heading 1": 13, "Heading 2": 11.5, "Heading 3": 10.8}
    for style_name, size in heading_sizes.items():
        if style_name in doc.styles:
            style = doc.styles[style_name]
            style.font.name  = "Arial"
            style.font.bold  = True
            style.font.size  = Pt(size)
            style.font.color.rgb = RGBColor.from_string("123B63")


# ---------------------------------------------------------------------------
# Cell helpers
# ---------------------------------------------------------------------------

def shade_cell(cell, fill: str) -> None:
    """
    Apply a solid background fill to a table cell using raw OOXML.

    python-docx does not expose cell shading in its high-level API, so we
    must inject a <w:shd> element into the cell's <w:tcPr> properties block.

    Parameters
    ----------
    cell
        A python-docx _Cell object.
    fill : str
        Six-character hex colour WITHOUT '#' (e.g. "123B63").
    """
    tc_pr = cell._tc.get_or_add_tcPr()
    shd   = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")   # solid fill
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  fill)
    tc_pr.append(shd)


def set_cell_text(
    cell,
    text: str,
    bold:  bool = False,
    align: str  = "left",
    size:  float = 9.6,
    color: Optional[str] = None,
) -> None:
    """
    Clear a cell and write a single run of formatted text into it.

    Parameters
    ----------
    cell    : python-docx _Cell
    text    : str   – text content to write
    bold    : bool  – whether to apply bold
    align   : str   – "left" | "center" | "right"
    size    : float – font size in points
    color   : str   – optional 6-char hex colour; None leaves the default
    """
    cell.text = ""   # clear any existing content
    p = cell.paragraphs[0]

    alignment_map = {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right":  WD_ALIGN_PARAGRAPH.RIGHT,
        "left":   WD_ALIGN_PARAGRAPH.LEFT,
    }
    p.alignment = alignment_map.get(align, WD_ALIGN_PARAGRAPH.LEFT)

    run = p.add_run(text)
    run.bold          = bold
    run.font.name     = "Arial"
    run.font.size     = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)

    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


# ---------------------------------------------------------------------------
# Paragraph helpers
# ---------------------------------------------------------------------------

def add_paragraph(
    container,
    text: str,
    *,
    bold:   bool = False,
    italic: bool = False,
    size:   float = 10.3,
    color:  Optional[str] = None,
    align:  str = "left",
    after:  float = 4,
):
    """
    Append a paragraph with a single run to *container* (doc or table cell).

    Parameters
    ----------
    container   : Document or _Cell – target for add_paragraph()
    text        : str
    bold/italic : bool
    size        : float  – font size in points
    color       : str    – 6-char hex; None = default
    align       : str    – "left" | "center" | "right"
    after       : float  – spacing after paragraph in points

    Returns
    -------
    The created Paragraph object.
    """
    p = container.add_paragraph()
    alignment_map = {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right":  WD_ALIGN_PARAGRAPH.RIGHT,
    }
    p.alignment = alignment_map.get(align, WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.space_after = Pt(after)

    run = p.add_run(text)
    run.bold        = bold
    run.italic      = italic
    run.font.name   = "Arial"
    run.font.size   = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)

    return p


def add_section_title(doc: Document, title: str) -> None:
    """
    Append a Heading 1 paragraph styled in the BR-UTM dark navy colour.

    Used to separate major sections within the certificate and report.
    """
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(title)
    run.bold          = True
    run.font.name     = "Arial"
    run.font.size     = Pt(12.5)
    # Ensure colour is set even if the Heading 1 style was overridden.
    run.font.color.rgb = RGBColor.from_string("123B63")


def add_key_value_table(
    doc: Document,
    items: List[tuple],
    label_fill: str = "F8FAFC",
):
    """
    Append a two-column metadata table (Label | Value) to the document.

    The left column is shaded with *label_fill* and rendered in bold.
    Column widths follow the standard layout:  5.1 cm label | 11.3 cm value.

    Parameters
    ----------
    doc        : Document
    items      : list of (label, value) string tuples
    label_fill : str – 6-char hex fill for the label column

    Returns
    -------
    The created Table object.
    """
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style     = "Table Grid"
    table.autofit   = False

    col_widths = [Cm(5.1), Cm(11.3)]

    for label, value in items:
        row = table.add_row().cells
        row[0].width = col_widths[0]
        row[1].width = col_widths[1]
        shade_cell(row[0], label_fill)
        set_cell_text(row[0], label, bold=True)
        set_cell_text(row[1], str(value))

    return table


def truncate(text: str, n: int = 110) -> str:
    """Return *text* truncated to *n* characters with ellipsis if needed."""
    return text if len(text) <= n else text[: n - 3] + "..."


# ---------------------------------------------------------------------------
# Page number fields (raw OOXML)
# ---------------------------------------------------------------------------

def add_page_fields(paragraph) -> None:
    """
    Insert "Página { PAGE } de { NUMPAGES }" into *paragraph* using
    Word field codes.

    Word field codes are inserted as raw OOXML because python-docx has no
    native support for dynamic fields.  The sequence is:
      <w:fldChar type="begin"/> <w:instrText> PAGE </w:instrText>
      <w:fldChar type="separate"/> "1" <w:fldChar type="end"/>

    The literal "1" between separate/end is a display cache that Word
    replaces with the real page number when the document is opened.
    """

    def _inject_field(para, instr: str) -> None:
        """Append a single Word field run to *para*."""
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")

        instr_text = OxmlElement("w:instrText")
        instr_text.set(qn("xml:space"), "preserve")
        instr_text.text = instr

        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")

        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")

        # First run carries begin + instrText + separate.
        r1 = para.add_run()
        r1._r.append(fld_begin)
        r1._r.append(instr_text)
        r1._r.append(fld_sep)

        # Second run holds the cached value + end marker.
        r2 = para.add_run("1")
        r2._r.append(fld_end)

    paragraph.add_run("Página ")
    _inject_field(paragraph, " PAGE ")
    paragraph.add_run(" de ")
    _inject_field(paragraph, " NUMPAGES ")


# ---------------------------------------------------------------------------
# Header / footer
# ---------------------------------------------------------------------------

def add_header_footer(
    doc: Document,
    cert_number: str,
    public_code: str,
    logo_path: Path,
) -> None:
    """
    Attach a header (logo + title) and footer (cert info + page numbers)
    to the first section of *doc*.

    Header layout
    -------------
    [logo image]  BR-UTM  •  Certificação de Conformidade USS

    Footer layout
    -------------
    Certidão <cert_number>  •  Código <public_code>  •  Página X de Y
    """
    section = doc.sections[0]

    # ---- header ----
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # Embed the logo if available; if not, skip silently (graceful degradation).
    if logo_path.exists():
        logo_run = hp.add_run()
        logo_run.add_picture(str(logo_path), width=Cm(2.1))
        hp.add_run("  ")   # spacer

    title_run = hp.add_run("BR-UTM  •  Certificação de Conformidade USS")
    title_run.bold             = True
    title_run.font.name        = "Arial"
    title_run.font.size        = Pt(9.2)
    title_run.font.color.rgb   = RGBColor.from_string("123B63")

    # ---- footer ----
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT

    info_run = fp.add_run(
        f"Certidão {cert_number}  •  Código {public_code}  •  "
    )
    info_run.font.name      = "Arial"
    info_run.font.size      = Pt(8.2)
    info_run.font.color.rgb = RGBColor.from_string("666666")

    add_page_fields(fp)
