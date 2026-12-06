"""Convert METHODOLOGY.md to a formatted Word document (headings, lists, tables, code, bold/italic/code spans).

    python scripts/md_to_docx.py ../METHODOLOGY.md ../docs/METHODOLOGY.docx
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

ACCENT = RGBColor(0x0F, 0x5E, 0x57)
INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def add_runs(par, text: str) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        elif part.startswith("[") and "](" in part:
            label, url = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part).groups()
            r = par.add_run(label if url.startswith(("#", "data/", "docs/", "backend/")) else f"{label} ({url})")
            r.font.color.rgb = ACCENT
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)


def shade(cell, hex_fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def flush_table(doc, rows: list[list[str]]) -> None:
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in r)]
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(rows):
        for j in range(ncols):
            cell = t.cell(i, j)
            cell.paragraphs[0].text = ""
            add_runs(cell.paragraphs[0], r[j].strip() if j < len(r) else "")
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(9)
                if i == 0:
                    run.bold = True
            if i == 0:
                shade(cell, "E3F0EE")
    doc.add_paragraph()


BLOCK_START = re.compile(r"^(\s*[-*]\s|\s*\d+\.\s|#|\||>|```|---)")


def _join_wrapped(lines: list[str]) -> list[str]:
    """Join hard-wrapped continuation lines onto the previous paragraph or list item."""
    out: list[str] = []
    in_code = False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        cont = (not in_code and line.strip() and not BLOCK_START.match(line) and out and out[-1].strip()
                and not out[-1].startswith(("#", "|", "```")) and not out[-1].strip() == "---")
        if cont:
            out[-1] = out[-1].rstrip() + " " + line.strip()
        else:
            out.append(line)
    return out


def convert(src: Path, dst: Path) -> None:
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    for lvl, size in ((1, 20), (2, 14), (3, 12)):
        hs = doc.styles[f"Heading {lvl}"]
        hs.font.color.rgb = ACCENT if lvl > 1 else RGBColor(0x1C, 0x1B, 0x19)
        hs.font.size = Pt(size)

    lines = _join_wrapped(src.read_text(encoding="utf-8").splitlines())
    table: list[list[str]] = []
    code: list[str] | None = None
    for line in lines:
        if line.startswith("```"):
            if code is None:
                code = []
            else:
                p = doc.add_paragraph()
                r = p.add_run("\n".join(code))
                r.font.name = "Consolas"
                r.font.size = Pt(8)
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        if line.strip().startswith("|"):
            table.append(line.strip().strip("|").split("|"))
            continue
        if table:
            flush_table(doc, table)
            table = []
        s = line.rstrip()
        if not s or s == "---":
            continue
        if m := re.match(r"^(#{1,4})\s+(.*)", s):
            doc.add_heading(m.group(2), level=len(m.group(1)))
        elif s.startswith("> "):
            p = doc.add_paragraph()
            add_runs(p, s[2:])
            for r in p.runs:
                r.italic = True
                r.font.color.rgb = RGBColor(0x4A, 0x48, 0x43)
        elif m := re.match(r"^(\s*)[-*]\s+(.*)", s):
            p = doc.add_paragraph(style="List Bullet 2" if len(m.group(1)) >= 2 else "List Bullet")
            add_runs(p, m.group(2))
        elif m := re.match(r"^\s*(\d+)\.\s+(.*)", s):
            # Keep the Markdown number as text: Word's single "List Number" sequence would continue counting across
            # separate lists (1-3, then 4-7, ...), and Google Docs keeps that numbering when it imports the file.
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.first_line_indent = Pt(-18)
            p.add_run(f"{m.group(1)}.\t")
            add_runs(p, m.group(2))
        else:
            add_runs(doc.add_paragraph(), s)
    if table:
        flush_table(doc, table)
    dst.parent.mkdir(parents=True, exist_ok=True)
    doc.save(dst)


if __name__ == "__main__":
    convert(Path(sys.argv[1]), Path(sys.argv[2]))
    print("wrote", sys.argv[2])
