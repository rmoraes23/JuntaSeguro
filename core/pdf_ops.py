"""Operações sobre PDFs: juntar, comprimir, proteger, marcar e numerar."""

import io

import pymupdf
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

COMPRESS_LEVELS = ("light", "medium", "extreme")
NUMBER_POSITIONS = (
    "footer-center", "footer-right", "footer-left",
    "header-center", "header-right", "header-left",
)


def merge_pdfs(input_paths: list[str], output_path: str) -> str:
    """Junta vários PDFs, na ordem recebida, em um único arquivo."""
    if not input_paths:
        raise ValueError("Nenhum PDF para juntar.")
    writer = PdfWriter()
    for path in input_paths:
        writer.append(path)
    with open(output_path, "wb") as f:
        writer.write(f)
    writer.close()
    return output_path


def compress_pdf(input_path: str, output_path: str, level: str = "medium") -> str:
    """Reduz o tamanho do PDF.

    light: limpa objetos não usados.  medium: também comprime fluxos.
    extreme: também reduz imagens acima de 150 dpi para ~110 dpi (JPEG 70).
    """
    if level not in COMPRESS_LEVELS:
        raise ValueError(f"Nível de compressão inválido: {level}")
    doc = pymupdf.open(input_path)
    try:
        if level == "extreme":
            doc.rewrite_images(dpi_threshold=150, dpi_target=110, quality=70)
            doc.save(output_path, garbage=4, deflate=True, deflate_images=True,
                     deflate_fonts=True, clean=True, use_objstms=1)
        elif level == "medium":
            doc.save(output_path, garbage=3, deflate=True, deflate_images=True,
                     deflate_fonts=True, use_objstms=1)
        else:
            doc.save(output_path, garbage=1, deflate=True)
    finally:
        doc.close()
    return output_path


def encrypt_pdf(input_path: str, output_path: str, password: str) -> str:
    """Protege o PDF com senha de abertura usando AES-256."""
    if not password:
        raise ValueError("Informe a senha de abertura.")
    reader = PdfReader(input_path)
    writer = PdfWriter(clone_from=reader)
    writer.encrypt(user_password=password, owner_password=None, algorithm="AES-256")
    with open(output_path, "wb") as f:
        writer.write(f)
    return output_path


def strip_metadata(input_path: str, output_path: str) -> str:
    """Remove autor, software, datas, XMP, miniaturas, anexos e JavaScript."""
    doc = pymupdf.open(input_path)
    try:
        doc.scrub(
            attached_files=True, embedded_files=True, javascript=True,
            metadata=True, xml_metadata=True, thumbnails=True,
            clean_pages=False, hidden_text=False, redactions=False,
            remove_links=False, reset_fields=False, reset_responses=False,
        )
        doc.set_metadata({})
        doc.save(output_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return output_path


def _stamp_pages(reader: PdfReader, draw) -> PdfWriter:
    """Desenha uma camada por página (com reportlab) e mescla sobre o original."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    total = len(reader.pages)
    for i, page in enumerate(reader.pages):
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        c.setPageSize((w, h))
        draw(c, i + 1, total, w, h)
        c.showPage()
    c.save()
    buf.seek(0)
    overlay = PdfReader(buf)
    writer = PdfWriter(clone_from=reader)
    for page, layer in zip(writer.pages, overlay.pages):
        page.merge_page(layer)
    return writer


def add_watermark(
    input_path: str, output_path: str,
    wm_type: str = "text", text: str = "", img_path: str = "",
    opacity: float = 0.3, rotation: float = 45.0, color: str = "#64748B",
) -> str:
    """Aplica marca d'água de texto ou imagem, com opacidade e rotação."""
    if wm_type == "text" and not text.strip():
        raise ValueError("Digite o texto da marca d'água.")
    if wm_type == "image" and not img_path:
        raise ValueError("Escolha a imagem da marca d'água.")

    def draw(c, _n, _total, w, h):
        c.saveState()
        c.setFillAlpha(opacity)
        c.setStrokeAlpha(opacity)
        c.translate(w / 2, h / 2)
        c.rotate(rotation)
        if wm_type == "text":
            c.setFillColor(HexColor(color))
            c.setFont("Helvetica-Bold", min(w, h) * 0.08)
            c.drawCentredString(0, 0, text)
        else:
            size = w * 0.5
            c.drawImage(img_path, -size / 2, -size / 2, width=size, height=size,
                        mask="auto", preserveAspectRatio=True, anchor="c")
        c.restoreState()

    writer = _stamp_pages(PdfReader(input_path), draw)
    with open(output_path, "wb") as f:
        writer.write(f)
    return output_path


def to_roman(n: int) -> str:
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
            (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def add_page_numbers(
    input_path: str, output_path: str,
    position: str = "footer-center", with_total: bool = False,
    roman: bool = False, font_name: str = "Helvetica",
) -> str:
    """Numera as páginas no cabeçalho ou rodapé (arábico ou romano)."""
    if position not in NUMBER_POSITIONS:
        raise ValueError(f"Posição inválida: {position}")
    fmt = to_roman if roman else str
    vertical, horizontal = position.split("-")

    def draw(c, n, total, w, h):
        c.setFont(font_name, 10)
        label = f"{fmt(n)} de {fmt(total)}" if with_total else fmt(n)
        y = h - 36 if vertical == "header" else 36
        if horizontal == "left":
            c.drawString(36, y, label)
        elif horizontal == "right":
            c.drawRightString(w - 36, y, label)
        else:
            c.drawCentredString(w / 2, y, label)

    writer = _stamp_pages(PdfReader(input_path), draw)
    with open(output_path, "wb") as f:
        writer.write(f)
    return output_path
