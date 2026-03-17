"""
services/docx_helpers.py
------------------------
Low-level python-docx helper functions shared by CertificateService and
ReportService.

Every function operates directly on python-docx objects (Document, Cell,
Paragraph) and has no dependency on domain models, keeping concerns separated.

Organisation
------------
  Styling      – set_default_styles, shade_cell, set_cell_text, add_paragraph
  Sections     – add_section_title
  Tables       – add_key_value_table
  Header/Footer– add_header_footer, add_page_fields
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
# Styling helpers
# ---------------------------------------------------------------------------

def set_default_styles(doc: Document) -> None:
    """
    Apply the BR-UTM house style to a freshly created Document.

    Sets page margins and configures the Normal, Heading 1/2/3 styles
    with Arial and the BR-UTM navy colour (#123B63) for headings.
    """
    section = doc.sections[0]
    section.top_margin    = Cm(1.6)
    section.bottom_margin = Cm(1.7)
    section.left_margin   = Cm(1.9)
    section.right_margin  = Cm(1.9)

    # Body text style
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.3)

    # Heading hierarchy
    heading_sizes = {"Heading 1": 13, "Heading 2": 11.5, "Heading 3": 10.8}
    for style_name, size in heading_sizes.items():
        if style_name in doc.styles:
            style = doc.styles[style_name]
            style.font.name  = "Arial"
            style.font.bold  = True
            style.font.size  = Pt(size)
            style.font.color.rgb = RGBColor.from_string("123B63")


def shade_cell(cell, fill: str) -> None:
    """
    Set the background colour of a table cell using a hex fill string.

    Parameters
    ----------
    cell : docx table cell
    fill : str
        Six-character hex colour without the leading '#', e.g. "123B63".
    """
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(
    cell,
    text: str,
    bold: bool = False,
    align: str = "left",
    size: float = 9.6,
    color: Optional[str] = None,
) -> None:
    """
    Write *text* into *cell*, replacing any existing content.

    Parameters
    ----------
    cell    : docx table cell
    text    : Plain string content.
    bold    : Whether the run should be bold.
    align   : "left" | "center" | "right"
    size    : Font size in points.
    color   : Optional six-char hex colour string for the text.
    """
    cell.text = ""
    p = cell.paragraphs[0]

    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Arial"
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)

    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_paragraph(
    container,
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    size: float = 10.3,
    color: Optional[str] = None,
    align: str = "left",
    after: float = 4,
) -> object:
    """
    Append a paragraph to *container* (Document or table cell) and return it.

    Parameters
    ----------
    container : Document or cell
    text      : Paragraph text content.
    bold      : Bold run formatting.
    italic    : Italic run formatting.
    size      : Font size in points.
    color     : Optional six-char hex colour.
    align     : "left" | "center" | "right"
    after     : Space-after in points.
    """
    p = container.add_paragraph()

    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    r.bold   = bold
    r.italic = italic
    r.font.name = "Arial"
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return p


# ---------------------------------------------------------------------------
# Section title
# ---------------------------------------------------------------------------

def add_section_title(doc: Document, title: str) -> None:
    """Append a bold Heading-1 styled section title paragraph."""
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(4)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(12.5)


# ---------------------------------------------------------------------------
# Key-value table
# ---------------------------------------------------------------------------

def add_key_value_table(
    doc: Document,
    items: List[tuple],
    label_fill: str = "F8FAFC",
) -> object:
    """
    Append a two-column label/value table to the document.

    The left column is shaded with *label_fill* and the text is bolded.
    Column widths: 5.1 cm (label) + 11.3 cm (value).

    Parameters
    ----------
    doc        : Target Document.
    items      : List of (label, value) tuples; both are plain strings.
    label_fill : Hex background colour for the label column.

    Returns
    -------
    The created table object.
    """
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False

    widths = [Cm(5.1), Cm(11.3)]

    for label, value in items:
        row = table.add_row().cells
        row[0].width = widths[0]
        row[1].width = widths[1]
        shade_cell(row[0], label_fill)
        set_cell_text(row[0], str(label), bold=True)
        set_cell_text(row[1], str(value))

    return table


# ---------------------------------------------------------------------------
# PAGE / NUMPAGES fields
# ---------------------------------------------------------------------------

def add_page_fields(paragraph) -> None:
    """
    Insert "Página {PAGE} de {NUMPAGES}" as Word field codes into *paragraph*.

    This is done using raw OpenXML because python-docx does not expose
    Word field codes through its high-level API.
    """

    def _add_field_run(p, instr: str) -> None:
        """Append a Word field (begin … instr … end) to paragraph *p*."""
        # fldChar BEGIN
        r_begin = p.add_run()
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        r_begin._r.append(fld_begin)

        # instrText
        r_instr = p.add_run()
        instr_el = OxmlElement("w:instrText")
        instr_el.set(qn("xml:space"), "preserve")
        instr_el.text = instr
        r_instr._r.append(instr_el)

        # fldChar SEPARATE
        r_sep = p.add_run()
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        r_sep._r.append(fld_sep)

        # Placeholder display value ("1") – Word replaces it on open/print.
        p.add_run("1")

        # fldChar END
        r_end = p.add_run()
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        r_end._r.append(fld_end)

    paragraph.add_run("Página ")
    _add_field_run(paragraph, " PAGE ")
    paragraph.add_run(" de ")
    _add_field_run(paragraph, " NUMPAGES ")


# ---------------------------------------------------------------------------
# Header and footer
# ---------------------------------------------------------------------------

def add_header_footer(
    doc: Document,
    cert_number: str,
    public_code: str,
    logo_path: Path,
) -> None:
    """
    Populate the document header (logo + title) and footer (cert number + page).

    Header layout:
      [logo image]  BR-UTM  •  Certificação de Conformidade USS

    Footer layout:
      Certidão {cert_number}  •  Código {public_code}  •  Página N de M
    """
    section = doc.sections[0]

    # ---- header ----
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # Inline logo (rendered at 2.1 cm width to fit the header area).
    if logo_path.exists():
        rr = hp.add_run()
        rr.add_picture(str(logo_path), width=Cm(2.1))
        hp.add_run("  ")  # small spacer between logo and text

    rt = hp.add_run("BR-UTM  •  Certificação de Conformidade USS")
    rt.bold = True
    rt.font.name = "Arial"
    rt.font.size = Pt(9.2)
    rt.font.color.rgb = RGBColor.from_string("123B63")

    # ---- footer ----
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT

    r = fp.add_run(f"Certidão {cert_number}  •  Código {public_code}  •  ")
    r.font.name = "Arial"
    r.font.size = Pt(8.2)
    r.font.color.rgb = RGBColor.from_string("666666")

    # Append the dynamic page-number field after the static prefix.
    add_page_fields(fp)


# ---------------------------------------------------------------------------
# Status seal
# ---------------------------------------------------------------------------

def add_status_seal(doc: Document, outcome_label: str, fill: str, text_color: str) -> None:
    """
    Append a prominent single-cell table that displays the compliance outcome.

    Parameters
    ----------
    doc          : Target Document.
    outcome_label: Human-readable outcome string (e.g. "APROVADO").
    fill         : Background hex colour.
    text_color   : Foreground hex colour.
    """
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade_cell(cell, fill)
    set_cell_text(
        cell,
        f"SELO DE RESULTADO: {outcome_label}",
        bold=True,
        align="center",
        size=14.5,
        color=text_color,
    )


def short(text: str, max_len: int = 110) -> str:
    """Truncate *text* to *max_len* characters, appending '...' if needed."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
