import sys
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_pdf(path: Path, pages: int = 3, lines: list[str] | None = None) -> Path:
    c = canvas.Canvas(str(path))
    c.setAuthor("Fulano de Tal")
    c.setTitle("Documento de teste")
    for i in range(pages):
        c.setFont("Helvetica", 12)
        c.drawString(72, 750, f"Pagina {i + 1}")
        for j, line in enumerate(lines or []):
            c.drawString(72, 700 - 20 * j, line)
        c.showPage()
    c.save()
    return path


@pytest.fixture
def pdf(tmp_path):
    return make_pdf(tmp_path / "doc.pdf")


@pytest.fixture
def pdf_factory(tmp_path):
    def factory(name="doc.pdf", **kw):
        return make_pdf(tmp_path / name, **kw)
    return factory
