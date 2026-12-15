"""Ocultação definitiva (redação) de dados sensíveis, pensando na LGPD.

Diferente de desenhar um retângulo preto por cima, a redação apaga o
texto do arquivo: ele não pode ser copiado nem recuperado depois.
"""

import re

import pymupdf

PATTERNS: dict[str, tuple[str, re.Pattern]] = {
    "cpf": ("CPF", re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")),
    "cnpj": ("CNPJ", re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)")),
    "email": ("E-mail", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    "phone": ("Telefone", re.compile(
        r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?!\d)")),
}


def find_sensitive_data(text: str, kinds: list[str], custom_terms: list[str] | None = None) -> list[str]:
    """Lista os trechos de `text` que batem com os tipos pedidos ou termos livres."""
    found: list[str] = []
    for kind in kinds:
        if kind not in PATTERNS:
            raise ValueError(f"Tipo de dado desconhecido: {kind}")
        found.extend(m.group(0) for m in PATTERNS[kind][1].finditer(text))
    for term in custom_terms or []:
        term = term.strip()
        if term and term.lower() in text.lower():
            found.append(term)
    # Mais longos primeiro evita que um trecho curto "coma" parte de um longo.
    return sorted(set(found), key=len, reverse=True)


def redact_pdf(
    input_path: str, output_path: str,
    kinds: list[str], custom_terms: list[str] | None = None,
) -> int:
    """Apaga os dados encontrados e cobre com tarja preta. Retorna quantos trechos ocultou."""
    if not kinds and not any(t.strip() for t in custom_terms or []):
        raise ValueError("Escolha ao menos um tipo de dado ou termo para ocultar.")
    total = 0
    doc = pymupdf.open(input_path)
    try:
        for page in doc:
            hits = find_sensitive_data(page.get_text(), kinds, custom_terms)
            for snippet in hits:
                for rect in page.search_for(snippet):
                    page.add_redact_annot(rect, fill=(0, 0, 0))
                    total += 1
            if hits:
                page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
        doc.set_metadata({})
        doc.save(output_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return total
