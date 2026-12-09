"""In-memory test document builders (no binary fixtures in the repo)."""

import io
import zipfile

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="xml" ContentType="application/xml"/></Types>'
)


def make_pdf(lines: list[str] | None, pages: int = 1) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for _ in range(pages):
        if lines:
            y = 800
            for line in lines:
                c.drawString(50, y, line)
                y -= 16
        else:
            c.rect(50, 50, 400, 600, fill=1)  # image-like page with no text
        c.showPage()
    c.save()
    return buf.getvalue()


def make_docx(paragraphs: list[str], extra_files: dict[str, bytes] | None = None, doctype: bool = False) -> bytes:
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    dt = '<!DOCTYPE x [<!ENTITY a "aaaa">]>' if doctype else ""
    xml = f'<?xml version="1.0" encoding="UTF-8"?>{dt}<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES)
        zf.writestr("word/document.xml", xml)
        for name, content in (extra_files or {}).items():
            zf.writestr(name, content)
    return buf.getvalue()
