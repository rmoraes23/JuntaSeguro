"""Conversões: Word ↔ PDF e imagens ↔ PDF."""

from pathlib import Path

import pymupdf
from PIL import Image

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp")


def convert_docx_to_pdf(input_path: str, output_path: str | None = None) -> str:
    """Word → PDF via docx2pdf (precisa do Microsoft Word no Windows)."""
    from docx2pdf import convert
    output_path = output_path or str(Path(input_path).with_suffix(".pdf"))
    try:
        convert(input_path, output_path)
    except Exception as e:
        msg = str(e)
        if "Word.Application" in msg or "com_error" in msg or "pywintypes" in msg.lower():
            raise RuntimeError("É preciso ter o Microsoft Word instalado para converter Word em PDF.") from e
        raise
    return output_path


def convert_pdf_to_docx(input_path: str, output_path: str | None = None) -> str:
    """PDF → Word via pdf2docx (funciona sem o Word instalado)."""
    from pdf2docx import Converter
    output_path = output_path or str(Path(input_path).with_suffix(".docx"))
    cv = Converter(input_path)
    try:
        cv.convert(output_path)
    finally:
        cv.close()
    return output_path


def images_to_pdf(image_paths: list[str], output_path: str) -> str:
    """Junta imagens, na ordem recebida, em um PDF (uma imagem por página)."""
    if not image_paths:
        raise ValueError("Nenhuma imagem para converter.")
    pages = []
    for path in image_paths:
        with Image.open(path) as img:
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                bg = Image.new("RGB", img.size, "white")
                bg.paste(img, mask=img.split()[-1])
                pages.append(bg)
            else:
                pages.append(img.convert("RGB"))
    first, rest = pages[0], pages[1:]
    first.save(output_path, "PDF", save_all=True, append_images=rest, resolution=150.0)
    return output_path


def pdf_to_images(input_path: str, output_dir: str, dpi: int = 150, fmt: str = "png") -> list[str]:
    """Salva cada página como imagem em output_dir. Retorna os caminhos criados."""
    fmt = fmt.lower()
    if fmt not in ("png", "jpg"):
        raise ValueError("Formato deve ser png ou jpg.")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(input_path).stem
    paths = []
    doc = pymupdf.open(input_path)
    try:
        width = len(str(doc.page_count))
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=dpi)
            target = out / f"{stem}_p{str(i).zfill(width)}.{fmt}"
            if fmt == "jpg":
                pix.save(str(target), jpg_quality=90)
            else:
                pix.save(str(target))
            paths.append(str(target))
    finally:
        doc.close()
    return paths
