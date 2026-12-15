"""Comparação de duas versões de um PDF, palavra por palavra."""

import difflib
from pathlib import Path

import pymupdf

REMOVED = (0.94, 0.33, 0.29)   # vermelho: saiu do original
ADDED = (0.18, 0.75, 0.45)     # verde: entrou na nova versão
GAP, HEADER = 24, 46


def _words(doc):
    out = []
    for page in doc:
        for w in page.get_text("words", sort=True):
            out.append((page.number, pymupdf.Rect(w[:4]), w[4]))
    return out


def compare_pdfs(old_path: str, new_path: str, output_path: str) -> dict:
    """Gera um relatório lado a lado (original | nova versão) com as diferenças destacadas.

    Retorna {"removed": n, "added": n} em número de palavras.
    """
    old, new = pymupdf.open(old_path), pymupdf.open(new_path)
    report = pymupdf.open()
    try:
        ow, nw = _words(old), _words(new)
        matcher = difflib.SequenceMatcher(a=[w[2] for w in ow], b=[w[2] for w in nw], autojunk=False)
        marks_old, marks_new = [], []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag in ("replace", "delete"):
                marks_old.extend(ow[i1:i2])
            if tag in ("replace", "insert"):
                marks_new.extend(nw[j1:j2])

        pages = max(old.page_count, new.page_count)
        for n in range(pages):
            lw = old[n].rect.width if n < old.page_count else new[n].rect.width
            lh = old[n].rect.height if n < old.page_count else 0
            rw = new[n].rect.width if n < new.page_count else lw
            rh = new[n].rect.height if n < new.page_count else 0
            page = report.new_page(width=lw + GAP + rw, height=max(lh, rh) + HEADER)
            page.draw_rect(page.rect, color=None, fill=(0.95, 0.95, 0.94))
            left = pymupdf.Rect(0, HEADER, lw, HEADER + lh)
            right = pymupdf.Rect(lw + GAP, HEADER, lw + GAP + rw, HEADER + rh)
            page.insert_text((12, 20), f"Original: {Path(old_path).name}", fontsize=10)
            page.insert_text((lw + GAP + 12, 20), f"Nova versão: {Path(new_path).name}", fontsize=10)
            page.insert_text((12, 36), f"Página {n + 1} de {pages}", fontsize=8, color=(0.35, 0.36, 0.4))
            if n < old.page_count:
                page.draw_rect(left, color=None, fill=(1, 1, 1))
                page.show_pdf_page(left, old, n)
            else:
                page.insert_text((12, HEADER + 24), "(página não existe no original)", fontsize=10)
            if n < new.page_count:
                page.draw_rect(right, color=None, fill=(1, 1, 1))
                page.show_pdf_page(right, new, n)
            else:
                page.insert_text((lw + GAP + 12, HEADER + 24), "(página removida na nova versão)", fontsize=10)
            for pno, rect, _ in marks_old:
                if pno == n:
                    page.draw_rect(rect + (0, HEADER, 0, HEADER), color=None, fill=REMOVED, fill_opacity=0.35)
            for pno, rect, _ in marks_new:
                if pno == n:
                    page.draw_rect(rect + (lw + GAP, HEADER, lw + GAP, HEADER), color=None,
                                   fill=ADDED, fill_opacity=0.35)
        report.save(output_path, garbage=3, deflate=True)
        return {"removed": len(marks_old), "added": len(marks_new)}
    finally:
        report.close()
        old.close()
        new.close()
