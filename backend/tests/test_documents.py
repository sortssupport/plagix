import io
import zipfile

import pytest

from app.documents import DocumentError, extract_document
from tests.fixtures import make_docx, make_pdf

MAX = 10 * 1024 * 1024


def test_pdf_extraction():
    data = make_pdf(["The quick brown fox jumps over the lazy dog.", "Second line of text here."])
    doc = extract_document("essay.pdf", data, MAX)
    assert doc.detected_type == "pdf"
    assert "quick brown fox" in doc.text
    assert doc.pages == 1
    assert not doc.needs_ocr


def test_scanned_pdf_flagged_for_ocr():
    doc = extract_document("scan.pdf", make_pdf(None, pages=2), MAX)
    assert doc.needs_ocr
    assert any("scanned" in w for w in doc.warnings)


def test_docx_extraction():
    doc = extract_document("paper.docx", make_docx(["First paragraph.", "Second paragraph."]), MAX)
    assert doc.detected_type == "docx"
    assert doc.text == "First paragraph.\n\nSecond paragraph."


def test_docx_macros_ignored_and_reported():
    data = make_docx(["Body text here."], {"word/vbaProject.bin": b"\x00evil"})
    doc = extract_document("m.docx", data, MAX)
    assert doc.text == "Body text here."
    assert any("macros" in w for w in doc.warnings)


def test_docx_with_doctype_rejected():
    with pytest.raises(DocumentError) as e:
        extract_document("x.docx", make_docx(["hi"], doctype=True), MAX)
    assert e.value.code == "corrupt_file"


def test_zip_that_is_not_docx_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("payload.exe", b"MZ")
    with pytest.raises(DocumentError) as e:
        extract_document("fake.docx", buf.getvalue(), MAX)
    assert e.value.code == "unsupported_type"


def test_txt_utf8_and_bom():
    assert extract_document("a.txt", "Héllo wörld".encode(), MAX).text == "Héllo wörld"
    assert extract_document("a.txt", "﻿BOM text".encode("utf-8"), MAX).text == "BOM text"
    assert extract_document("a.txt", "UTF16 text".encode("utf-16"), MAX).text == "UTF16 text"


def test_extension_is_not_trusted():
    # PDF content named .txt is detected as PDF.
    doc = extract_document("trick.txt", make_pdf(["Real PDF content in disguise here."]), MAX)
    assert doc.detected_type == "pdf"
    assert doc.warnings


def test_binary_rejected():
    with pytest.raises(DocumentError) as e:
        extract_document("bin.txt", b"MZ\x90\x00\x03\x00\x00\x00" * 100, MAX)
    assert e.value.code == "unsupported_type"


def test_legacy_doc_rejected():
    with pytest.raises(DocumentError) as e:
        extract_document("old.doc", b"\xd0\xcf\x11\xe0" + b"\x00" * 100, MAX)
    assert e.value.code == "unsupported_type"


def test_empty_and_oversized():
    with pytest.raises(DocumentError) as e:
        extract_document("e.txt", b"", MAX)
    assert e.value.code == "empty_file"
    with pytest.raises(DocumentError) as e:
        extract_document("big.txt", b"a" * 11, 10)
    assert e.value.code == "file_too_large"


def test_corrupt_pdf():
    with pytest.raises(DocumentError) as e:
        extract_document("bad.pdf", b"%PDF-1.7\n garbage garbage", MAX)
    assert e.value.code in {"corrupt_file", "no_text"}


def test_whitespace_only_txt():
    with pytest.raises(DocumentError) as e:
        extract_document("w.txt", b"   \n\n  ", MAX)
    assert e.value.code == "no_text"


def test_original_bytes_unchanged():
    data = make_docx(["Immutable content."])
    copy = bytes(data)
    extract_document("i.docx", data, MAX)
    assert data == copy
