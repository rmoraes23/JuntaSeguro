import pymupdf
import pytest
from PIL import Image
from pypdf import PdfReader

from core import (
    add_page_numbers, add_watermark, compress_pdf, edit_pages, encrypt_pdf,
    find_sensitive_data, images_to_pdf, merge_pdfs, parse_page_ranges,
    pdf_to_images, redact_pdf, split_pdf, strip_metadata,
)


def text_of(path):
    with pymupdf.open(path) as d:
        return "".join(p.get_text() for p in d)


@pytest.mark.parametrize("spec,expected", [
    ("1-3, 5", [0, 1, 2, 4]),
    ("10-8", [7, 8, 9]),
    ("0, 99, 2", [1]),
    ("a, 2-x, 3", [2]),
    ("", []),
    ("8-50", [7, 8, 9]),
])
def test_parse_page_ranges(spec, expected):
    assert parse_page_ranges(spec, 10) == expected


def test_merge_keeps_order(pdf_factory, tmp_path):
    a = pdf_factory("a.pdf", pages=2, lines=["arquivo A"])
    b = pdf_factory("b.pdf", pages=1, lines=["arquivo B"])
    out = merge_pdfs([str(b), str(a)], str(tmp_path / "m.pdf"))
    reader = PdfReader(out)
    assert len(reader.pages) == 3
    assert "arquivo B" in reader.pages[0].extract_text()


def test_merge_requires_files(tmp_path):
    with pytest.raises(ValueError):
        merge_pdfs([], str(tmp_path / "x.pdf"))


@pytest.mark.parametrize("level", ["light", "medium", "extreme"])
def test_compress(pdf, tmp_path, level):
    out = compress_pdf(str(pdf), str(tmp_path / f"{level}.pdf"), level)
    assert len(PdfReader(out).pages) == 3


def test_compress_rejects_bad_level(pdf, tmp_path):
    with pytest.raises(ValueError):
        compress_pdf(str(pdf), str(tmp_path / "x.pdf"), "ultra")


def test_split(pdf, tmp_path):
    out = split_pdf(str(pdf), str(tmp_path / "s.pdf"), "1, 3")
    reader = PdfReader(out)
    assert [p.extract_text().strip() for p in reader.pages] == ["Pagina 1", "Pagina 3"]


def test_split_invalid_range(pdf, tmp_path):
    with pytest.raises(ValueError):
        split_pdf(str(pdf), str(tmp_path / "s.pdf"), "50")


def test_edit_pages_rotate_and_delete(pdf, tmp_path):
    out = edit_pages(str(pdf), str(tmp_path / "e.pdf"), rotate_ranges="1", angle=90, delete_ranges="2")
    reader = PdfReader(out)
    assert len(reader.pages) == 2
    assert reader.pages[0].rotation == 90
    assert reader.pages[1].rotation == 0
    assert "Pagina 3" in reader.pages[1].extract_text()


def test_edit_pages_cannot_delete_all(pdf, tmp_path):
    with pytest.raises(ValueError):
        edit_pages(str(pdf), str(tmp_path / "e.pdf"), delete_ranges="1-3")


def test_encrypt_uses_aes256(pdf, tmp_path):
    out = encrypt_pdf(str(pdf), str(tmp_path / "p.pdf"), "s3nha")
    reader = PdfReader(out)
    assert reader.is_encrypted
    assert reader.decrypt("errada") == 0
    assert reader.decrypt("s3nha") != 0
    assert reader.trailer["/Encrypt"]["/V"] == 5  # V5 = AES-256
    assert len(reader.pages) == 3


def test_encrypt_requires_password(pdf, tmp_path):
    with pytest.raises(ValueError):
        encrypt_pdf(str(pdf), str(tmp_path / "p.pdf"), "")


def test_strip_metadata(pdf, tmp_path):
    with pymupdf.open(pdf) as d:
        assert d.metadata["author"] == "Fulano de Tal"
    out = strip_metadata(str(pdf), str(tmp_path / "clean.pdf"))
    with pymupdf.open(out) as d:
        assert not d.metadata.get("author")
        assert not d.metadata.get("title")
        assert d.page_count == 3


def test_watermark_text(pdf, tmp_path):
    out = add_watermark(str(pdf), str(tmp_path / "w.pdf"), "text", text="CONFIDENCIAL")
    assert "CONFIDENCIAL" in text_of(out)


def test_watermark_image(pdf, tmp_path):
    img = tmp_path / "logo.png"
    Image.new("RGBA", (40, 40), (255, 0, 0, 128)).save(img)
    out = add_watermark(str(pdf), str(tmp_path / "w.pdf"), "image", img_path=str(img))
    assert len(PdfReader(out).pages) == 3


def test_watermark_needs_text(pdf, tmp_path):
    with pytest.raises(ValueError):
        add_watermark(str(pdf), str(tmp_path / "w.pdf"), "text", text="  ")


def test_page_numbers_roman_with_total(pdf, tmp_path):
    out = add_page_numbers(str(pdf), str(tmp_path / "n.pdf"), "header-right", with_total=True, roman=True)
    txt = text_of(out)
    assert "II de III" in txt


def test_images_to_pdf_order(tmp_path):
    paths = []
    for i, color in enumerate(["red", "blue"]):
        p = tmp_path / f"{i}.png"
        Image.new("RGBA", (100, 50 + i * 100), color).save(p)
        paths.append(str(p))
    out = images_to_pdf(paths, str(tmp_path / "imgs.pdf"))
    reader = PdfReader(out)
    assert len(reader.pages) == 2
    assert float(reader.pages[1].mediabox.height) > float(reader.pages[0].mediabox.height)


def test_pdf_to_images(pdf, tmp_path):
    files = pdf_to_images(str(pdf), str(tmp_path / "imgs"), dpi=50, fmt="jpg")
    assert len(files) == 3
    assert files[0].endswith("doc_p1.jpg")
    assert Image.open(files[0]).format == "JPEG"


def test_find_sensitive_data():
    text = "CPF 123.456.789-09, CNPJ 12.345.678/0001-95, mail ana@exemplo.com.br, tel (11) 98765-4321"
    found = find_sensitive_data(text, ["cpf", "cnpj", "email", "phone"])
    assert "123.456.789-09" in found
    assert "12.345.678/0001-95" in found
    assert "ana@exemplo.com.br" in found
    assert "(11) 98765-4321" in found


def test_redact_removes_text(pdf_factory, tmp_path):
    src = pdf_factory("lgpd.pdf", pages=2, lines=[
        "Cliente: Maria Souza", "CPF: 123.456.789-09", "Email: maria@empresa.com", "Valor: R$ 100",
    ])
    out = tmp_path / "red.pdf"
    count = redact_pdf(str(src), str(out), ["cpf", "email"], ["Maria Souza"])
    txt = text_of(out)
    assert count == 6
    assert "123.456.789-09" not in txt
    assert "maria@empresa.com" not in txt
    assert "Maria Souza" not in txt
    assert "Valor: R$ 100" in txt


def test_redact_needs_something(pdf, tmp_path):
    with pytest.raises(ValueError):
        redact_pdf(str(pdf), str(tmp_path / "r.pdf"), [], ["  "])


def test_pdf_to_docx(pdf, tmp_path):
    pytest.importorskip("pdf2docx")
    from core import convert_pdf_to_docx
    out = convert_pdf_to_docx(str(pdf), str(tmp_path / "doc.docx"))
    assert (tmp_path / "doc.docx").stat().st_size > 0
    assert out.endswith(".docx")
