"""Seleção, extração, rotação e exclusão de páginas."""

from pypdf import PdfReader, PdfWriter


def parse_page_ranges(ranges_str: str, max_pages: int) -> list[int]:
    """Converte '1-3, 5' em índices zero-based ordenados: [0, 1, 2, 4].

    Páginas fora do documento são ignoradas e intervalos invertidos
    ('10-5') são tratados como '5-10'.
    """
    pages: set[int] = set()
    for part in (ranges_str or "").replace(" ", "").split(","):
        if not part:
            continue
        try:
            if "-" in part:
                start_s, end_s = part.split("-", 1)
                start, end = sorted((int(start_s), int(end_s)))
                start, end = max(1, start), min(max_pages, end)
                pages.update(range(start - 1, end))
            else:
                p = int(part)
                if 1 <= p <= max_pages:
                    pages.add(p - 1)
        except ValueError:
            continue
    return sorted(pages)


def split_pdf(input_path: str, output_path: str, page_ranges_str: str) -> str:
    """Gera um PDF só com as páginas do intervalo informado."""
    reader = PdfReader(input_path)
    indices = parse_page_ranges(page_ranges_str, len(reader.pages))
    if not indices:
        raise ValueError("Nenhuma página válida no intervalo informado.")
    writer = PdfWriter()
    for idx in indices:
        writer.add_page(reader.pages[idx])
    with open(output_path, "wb") as f:
        writer.write(f)
    return output_path


def edit_pages(
    input_path: str,
    output_path: str,
    rotate_ranges: str = "",
    angle: int = 90,
    delete_ranges: str = "",
) -> str:
    """Gira e/ou exclui páginas. Intervalos usam a numeração original."""
    if angle % 90:
        raise ValueError("A rotação precisa ser múltipla de 90 graus.")
    reader = PdfReader(input_path)
    total = len(reader.pages)
    to_rotate = set(parse_page_ranges(rotate_ranges, total))
    to_delete = set(parse_page_ranges(delete_ranges, total))
    if not to_rotate and not to_delete:
        raise ValueError("Informe páginas para girar ou excluir.")
    if len(to_delete) >= total:
        raise ValueError("Não é possível excluir todas as páginas.")

    writer = PdfWriter()
    for i, page in enumerate(reader.pages):
        if i in to_delete:
            continue
        added = writer.add_page(page)
        if i in to_rotate:
            added.rotate(angle)
    with open(output_path, "wb") as f:
        writer.write(f)
    return output_path
