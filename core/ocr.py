"""OCR: torna PDFs escaneados pesquisáveis, usando o Tesseract instalado no computador."""

import glob
import os
import shutil

import pymupdf

WINDOWS_TESSDATA = [
    r"C:\Program Files\Tesseract-OCR\tessdata",
    r"C:\Program Files (x86)\Tesseract-OCR\tessdata",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tessdata"),
]


def find_tessdata() -> str | None:
    """Procura a pasta de idiomas do Tesseract (variável TESSDATA_PREFIX, instalação padrão ou PATH)."""
    if os.environ.get("TESSDATA_PREFIX") and os.path.isdir(os.environ["TESSDATA_PREFIX"]):
        return os.environ["TESSDATA_PREFIX"]
    for path in WINDOWS_TESSDATA:
        if os.path.isdir(path):
            return path
    exe = shutil.which("tesseract")
    if exe:
        base = os.path.dirname(os.path.realpath(exe))
        candidates = [os.path.join(base, "tessdata"),
                      *glob.glob("/usr/share/tesseract-ocr/*/tessdata"),
                      "/usr/share/tessdata", "/usr/local/share/tessdata", "/opt/homebrew/share/tessdata"]
        for c in candidates:
            if os.path.isdir(c):
                return c
    return None


def available_languages(tessdata: str) -> set[str]:
    return {os.path.splitext(f)[0] for f in os.listdir(tessdata) if f.endswith(".traineddata")}


def ocr_pdf(input_path: str, output_path: str, language: str = "por", dpi: int = 300,
            skip_text_pages: bool = True) -> int:
    """Gera um PDF com camada de texto invisível sobre cada página escaneada.

    Páginas que já têm texto são mantidas como estão (skip_text_pages).
    Retorna quantas páginas passaram pelo OCR.
    """
    tessdata = find_tessdata()
    if not tessdata:
        raise RuntimeError(
            "O OCR precisa do Tesseract instalado. No Windows, instale o Tesseract (UB Mannheim) "
            "marcando o idioma Português e abra o JuntaSeguro de novo.")
    langs = available_languages(tessdata)
    missing = [lang for lang in language.split("+") if lang not in langs]
    if missing:
        raise RuntimeError(f"Idioma do OCR não instalado no Tesseract: {', '.join(missing)}.")

    src = pymupdf.open(input_path)
    out = pymupdf.open()
    done = 0
    try:
        for page in src:
            if skip_text_pages and page.get_text().strip():
                out.insert_pdf(src, from_page=page.number, to_page=page.number)
                continue
            pix = page.get_pixmap(dpi=dpi)
            ocr_bytes = pix.pdfocr_tobytes(compress=True, language=language, tessdata=tessdata)
            with pymupdf.open("pdf", ocr_bytes) as ocr_page:
                new = out.new_page(width=page.rect.width, height=page.rect.height)
                new.show_pdf_page(new.rect, ocr_page, 0)
            done += 1
        out.save(output_path, garbage=3, deflate=True)
    finally:
        out.close()
        src.close()
    return done
