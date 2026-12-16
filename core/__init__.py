"""Núcleo do JuntaSeguro: funções puras de PDF/Word, sem interface gráfica.

Tudo aqui roda 100% offline e pode ser testado sem abrir a janela.
"""

from .pages import parse_page_ranges, split_pdf, edit_pages
from .pdf_ops import (
    merge_pdfs,
    compress_pdf,
    encrypt_pdf,
    add_watermark,
    add_page_numbers,
    strip_metadata,
)
from .convert import (
    convert_docx_to_pdf,
    convert_pdf_to_docx,
    images_to_pdf,
    pdf_to_images,
)
from .redact import find_sensitive_data, redact_pdf, PATTERNS
from .sign import sign_pdf, load_certificate, certificate_owner
from .ocr import ocr_pdf, find_tessdata
from .compare import compare_pdfs
from .pdfa import convert_to_pdfa, find_ghostscript
from .tables import extract_tables

__all__ = [
    "parse_page_ranges", "split_pdf", "edit_pages",
    "merge_pdfs", "compress_pdf", "encrypt_pdf", "add_watermark",
    "add_page_numbers", "strip_metadata",
    "convert_docx_to_pdf", "convert_pdf_to_docx", "images_to_pdf", "pdf_to_images",
    "find_sensitive_data", "redact_pdf", "PATTERNS",
    "sign_pdf", "load_certificate", "certificate_owner",
    "ocr_pdf", "find_tessdata", "compare_pdfs", "convert_to_pdfa", "find_ghostscript",
    "extract_tables",
]
