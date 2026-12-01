"""
Turns a resume written in simple Markdown into a clean Word file (.docx).

Use:  python make_docx.py applications/acme-appsec-lead/resume.md
      -> writes applications/acme-appsec-lead/resume.docx
      python make_docx.py applications/acme-appsec-lead/resume.md Your_Name_Acme.docx
      -> writes that file name in the same folder

Supported Markdown: "# Name", "## Section", "**bold line**", "[link text](https://...)", "- bullet", plain paragraphs.
Open the .docx in Word or Pages and use File > Export to PDF if a portal wants a PDF.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor


def add_hyperlink(paragraph, text, url):
    """Adds a clickable blue underlined link."""
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1F4E99")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    props.append(color)
    props.append(underline)
    run.append(props)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def add_runs(paragraph, text):
    """Adds text, making **bold** parts bold and [text](url) parts clickable links."""
    for part in re.split(r"(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))", text):
        if not part:
            continue
        link = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part)
        if link:
            add_hyperlink(paragraph, link.group(1), link.group(2))
            continue
        run = paragraph.add_run(part[2:-2] if part.startswith("**") else part)
        run.bold = part.startswith("**")


def convert(md_path: Path, out_name: str | None = None) -> Path:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    for section in doc.sections:
        section.top_margin = section.bottom_margin = Pt(42)
        section.left_margin = section.right_margin = Pt(48)

    for raw in md_path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("# "):
            p = doc.add_paragraph()
            run = p.add_run(line[2:].strip())
            run.bold = True
            run.font.size = Pt(18)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            p = doc.add_paragraph()
            run = p.add_run(line[3:].strip().upper())
            run.bold = True
            run.font.size = Pt(11.5)
            run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(2)
        elif re.match(r"^\s*[-*] ", line):
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, re.sub(r"^\s*[-*] ", "", line))
            p.paragraph_format.space_after = Pt(1)
        else:
            p = doc.add_paragraph()
            add_runs(p, line.strip())
            p.paragraph_format.space_after = Pt(3)
            if len(doc.paragraphs) <= 4:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    out = md_path.parent / out_name if out_name else md_path.with_suffix(".docx")
    if out.suffix.lower() != ".docx":
        out = out.with_suffix(".docx")
    doc.save(out)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Use: python make_docx.py path/to/resume.md [Output_File_Name.docx]")
    print("Saved", convert(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) == 3 else None))
