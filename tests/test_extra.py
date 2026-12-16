import datetime

import pymupdf
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from openpyxl import load_workbook
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

from core import compare_pdfs, convert_to_pdfa, extract_tables, find_ghostscript, find_tessdata, ocr_pdf, sign_pdf


def text_of(path):
    with pymupdf.open(path) as d:
        return "".join(p.get_text() for p in d)


@pytest.fixture
def pfx(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "MARIA SOUZA:12345678909")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=30))
            .add_extension(x509.KeyUsage(True, True, False, False, False, False, False, False, False), True)
            .sign(key, hashes.SHA256()))
    data = pkcs12.serialize_key_and_certificates(
        b"maria", key, cert, None, serialization.BestAvailableEncryption(b"1234"))
    path = tmp_path / "cert.pfx"
    path.write_bytes(data)
    return path, cert


def test_sign_pdf_valid_signature(pdf, pfx, tmp_path):
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko_certvalidator import ValidationContext
    from asn1crypto import x509 as asn1x509

    path, cert = pfx
    out = tmp_path / "assinado.pdf"
    sign_pdf(str(pdf), str(out), str(path), "1234", reason="Aprovação", location="São Paulo")
    root = asn1x509.Certificate.load(cert.public_bytes(serialization.Encoding.DER))
    with open(out, "rb") as f:
        sig = PdfFileReader(f).embedded_signatures[0]
        status = validate_pdf_signature(sig, ValidationContext(trust_roots=[root]))
    assert status.intact and status.valid
    assert sig.field_name == "Assinatura1"
    assert "MARIA SOUZA" in text_of(out)

    # Uma segunda assinatura no mesmo arquivo usa outro campo e mantém a primeira válida
    out2 = tmp_path / "assinado2.pdf"
    sign_pdf(str(out), str(out2), str(path), "1234")
    with open(out2, "rb") as f:
        sigs = PdfFileReader(f).embedded_signatures
        assert [s.field_name for s in sigs] == ["Assinatura1", "Assinatura2"]
        assert all(validate_pdf_signature(s, ValidationContext(trust_roots=[root])).intact for s in sigs)


def test_sign_wrong_password(pdf, pfx, tmp_path):
    with pytest.raises(ValueError, match="senha"):
        sign_pdf(str(pdf), str(tmp_path / "x.pdf"), str(pfx[0]), "errada")


def test_compare_pdfs(pdf_factory, tmp_path):
    old = pdf_factory("v1.pdf", pages=2, lines=["Prazo de entrega 30 dias", "Multa de 2 por cento"])
    new = pdf_factory("v2.pdf", pages=3, lines=["Prazo de entrega 45 dias", "Multa de 2 por cento"])
    out = tmp_path / "comp.pdf"
    result = compare_pdfs(str(old), str(new), str(out))
    assert result["removed"] >= 2 and result["added"] >= 3
    with pymupdf.open(out) as d:
        assert d.page_count == 3
        assert d[0].rect.width > 2 * 595
        assert "Nova versão: v2.pdf" in d[0].get_text()


def test_compare_identical(pdf, tmp_path):
    result = compare_pdfs(str(pdf), str(pdf), str(tmp_path / "c.pdf"))
    assert result == {"removed": 0, "added": 0}


def test_extract_tables(tmp_path):
    src = tmp_path / "tabela.pdf"
    data = [["Produto", "Qtd", "Valor"], ["Caneta", "10", "1.234,50"], ["Papel", "3", "12,00"]]
    t = Table(data)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, "black")]))
    SimpleDocTemplate(str(src), pagesize=A4).build([t])
    out = tmp_path / "t.xlsx"
    assert extract_tables(str(src), str(out)) == 1
    ws = load_workbook(out)["P1_T1"]
    assert [c.value for c in ws[1]] == ["Produto", "Qtd", "Valor"]
    assert ws["B2"].value == 10
    assert ws["C2"].value == 1234.5


def test_extract_tables_none(pdf, tmp_path):
    with pytest.raises(ValueError):
        extract_tables(str(pdf), str(tmp_path / "t.xlsx"))


@pytest.mark.skipif(not find_tessdata(), reason="Tesseract não instalado")
def test_ocr_makes_scan_searchable(tmp_path, pdf_factory):
    src = pdf_factory("texto.pdf", pages=1, lines=["CONTRATO DE LOCACAO RESIDENCIAL"])
    scan = tmp_path / "scan.pdf"
    with pymupdf.open(src) as d, pymupdf.open() as out:
        pix = d[0].get_pixmap(dpi=200)
        page = out.new_page(width=d[0].rect.width, height=d[0].rect.height)
        page.insert_image(page.rect, pixmap=pix)
        out.save(scan)
    assert "CONTRATO" not in text_of(scan)
    done = ocr_pdf(str(scan), str(tmp_path / "ocr.pdf"), language="por")
    assert done == 1
    assert "CONTRATO" in text_of(tmp_path / "ocr.pdf")


@pytest.mark.skipif(not find_ghostscript(), reason="Ghostscript não instalado")
def test_pdfa(pdf, tmp_path):
    out = tmp_path / "a.pdf"
    convert_to_pdfa(str(pdf), str(out))
    with pymupdf.open(out) as d:
        xml = d.get_xml_metadata()
        assert "pdfaid:part" in xml and d.page_count == 3
