"""Safe, in-memory document text extraction for PDF, DOCX and TXT.

Security properties:
- File type is decided by magic bytes and container structure, never by extension alone.
- Nothing is executed: DOCX is read as a ZIP of XML parts; macros (vbaProject.bin) are ignored
  and reported; PDF JavaScript/actions are never evaluated (pypdf only parses text).
- XML with DOCTYPE declarations is rejected (blocks entity-expansion / XXE).
- ZIP bomb guards: entry count and uncompressed-size limits.
- Everything happens in memory; no temporary files are written, so there is nothing to clean up.
- The uploaded bytes are never modified.
"""

from __future__ import annotations

import codecs
import io
import re
import zipfile
from dataclasses import dataclass, field
from xml.etree import ElementTree as ET

from app.text.processing import normalize

MAX_ZIP_ENTRIES = 2000
MAX_XML_BYTES = 50 * 1024 * 1024
MAX_PDF_PAGES = 500
SCANNED_CHARS_PER_PAGE = 25

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_DOCTYPE_RE = re.compile(rb"<!DOCTYPE", re.IGNORECASE)


class DocumentError(Exception):
    """User-safe extraction error. `code` is stable for clients; message contains no internals."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ExtractedDocument:
    filename: str
    detected_type: str  # pdf | docx | txt
    text: str
    pages: int | None = None
    warnings: list[str] = field(default_factory=list)
    needs_ocr: bool = False


def sniff_type(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04"):
        return "zip"
    if data.startswith(b"\xd0\xcf\x11\xe0"):
        return "ole"  # legacy .doc / OLE container — unsupported
    return None


def extract_document(filename: str, data: bytes, max_bytes: int) -> ExtractedDocument:
    if not data:
        raise DocumentError("empty_file", "The file is empty.")
    if len(data) > max_bytes:
        raise DocumentError("file_too_large", f"The file exceeds the {max_bytes // (1024 * 1024)} MB limit.")

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    kind = sniff_type(data)

    if kind == "pdf":
        doc = _extract_pdf(filename, data)
    elif kind == "zip":
        doc = _extract_docx(filename, data)
    elif kind == "ole":
        raise DocumentError("unsupported_type", "Legacy .doc files are not supported. Please save as DOCX or PDF.")
    else:
        doc = _extract_txt(filename, data)

    if ext and ext not in {"pdf", "docx", "txt", "text", "md"}:
        doc.warnings.append(f"File extension '.{ext}' ignored; content detected as {doc.detected_type.upper()}.")
    elif ext and ext != doc.detected_type and not (ext in {"text", "md"} and doc.detected_type == "txt"):
        doc.warnings.append(
            f"File extension '.{ext}' does not match its content; treated as {doc.detected_type.upper()}."
        )

    doc.text = normalize(doc.text)
    if not doc.text and not doc.needs_ocr:
        raise DocumentError("no_text", "No readable text was found in this document.")
    return doc


# ----------------------------------------------------------------------------- PDF


def _extract_pdf(filename: str, data: bytes) -> ExtractedDocument:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise DocumentError("encrypted", "This PDF is password-protected.")
            except DocumentError:
                raise
            except Exception:
                raise DocumentError("encrypted", "This PDF is password-protected.") from None
        n_pages = len(reader.pages)
        if n_pages > MAX_PDF_PAGES:
            raise DocumentError("too_many_pages", f"PDFs are limited to {MAX_PDF_PAGES} pages.")
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
    except DocumentError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise DocumentError("corrupt_file", "This PDF could not be read. It may be damaged.") from None

    text = "\n\n".join(p.strip() for p in parts if p.strip())
    doc = ExtractedDocument(filename, "pdf", text, pages=n_pages)
    visible = sum(1 for ch in text if not ch.isspace())
    if n_pages and visible / n_pages < SCANNED_CHARS_PER_PAGE:
        doc.needs_ocr = True
        doc.warnings.append(
            "This PDF appears to be scanned (little or no embedded text). OCR is not configured, "
            "so image-based pages could not be analysed."
        )
    return doc


# ----------------------------------------------------------------------------- DOCX


def _extract_docx(filename: str, data: bytes) -> ExtractedDocument:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise DocumentError("corrupt_file", "This DOCX file could not be read. It may be damaged.") from None
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise DocumentError("corrupt_file", "This document has an unexpected structure.")
        names = {i.filename for i in infos}
        if "word/document.xml" not in names or "[Content_Types].xml" not in names:
            raise DocumentError("unsupported_type", "This ZIP-based file is not a Word (DOCX) document.")
        warnings = []
        if any(n.lower().endswith("vbaproject.bin") for n in names):
            warnings.append("The document contains macros. They were ignored and never executed.")
        info = zf.getinfo("word/document.xml")
        if info.file_size > MAX_XML_BYTES:
            raise DocumentError("file_too_large", "The document content is too large to process.")
        try:
            with zf.open(info) as fh:
                xml_bytes = fh.read(MAX_XML_BYTES + 1)
        except (zipfile.BadZipFile, RuntimeError, OSError, EOFError):
            raise DocumentError("corrupt_file", "This DOCX file could not be read. It may be damaged.") from None
        if len(xml_bytes) > MAX_XML_BYTES:
            raise DocumentError("file_too_large", "The document content is too large to process.")
    if _DOCTYPE_RE.search(xml_bytes[:4096]):
        raise DocumentError("corrupt_file", "This document has an unsupported XML structure.")
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        raise DocumentError("corrupt_file", "This DOCX file could not be read. It may be damaged.") from None

    paragraphs = []
    for p in root.iter(f"{W_NS}p"):
        buf = []
        for el in p.iter():
            if el.tag == f"{W_NS}t" and el.text:
                buf.append(el.text)
            elif el.tag == f"{W_NS}tab":
                buf.append("\t")
            elif el.tag in (f"{W_NS}br", f"{W_NS}cr"):
                buf.append("\n")
        paragraphs.append("".join(buf))
    text = "\n\n".join(p for p in paragraphs if p.strip())
    return ExtractedDocument(filename, "docx", text, warnings=warnings)


# ----------------------------------------------------------------------------- TXT


def _extract_txt(filename: str, data: bytes) -> ExtractedDocument:
    for bom, enc in ((codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16")):
        if data.startswith(bom):
            try:
                return ExtractedDocument(filename, "txt", data.decode(enc))
            except UnicodeDecodeError:
                raise DocumentError("unsupported_type", "The text file encoding could not be read.") from None
    if b"\x00" in data[:8192]:
        raise DocumentError("unsupported_type", "Unsupported file type. Please upload PDF, DOCX or TXT.")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    # Reject binary-looking content (high ratio of control characters).
    sample = text[:8192]
    ctrl = sum(1 for ch in sample if ord(ch) < 32 and ch not in "\n\r\t\f")
    if sample and ctrl / len(sample) > 0.05:
        raise DocumentError("unsupported_type", "Unsupported file type. Please upload PDF, DOCX or TXT.")
    return ExtractedDocument(filename, "txt", text)
