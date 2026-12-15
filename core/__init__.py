"""Núcleo do SecureDoc: funções puras de PDF/Word, sem interface gráfica.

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

__all__ = [
    "parse_page_ranges", "split_pdf", "edit_pages",
    "merge_pdfs", "compress_pdf", "encrypt_pdf", "add_watermark",
    "add_page_numbers", "strip_metadata",
    "convert_docx_to_pdf", "convert_pdf_to_docx", "images_to_pdf", "pdf_to_images",
    "find_sensitive_data", "redact_pdf", "PATTERNS",
]
