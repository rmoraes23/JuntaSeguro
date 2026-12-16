"""Extração de tabelas de PDFs para planilhas Excel (.xlsx)."""

import re

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


NUMBER = re.compile(r"^-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?$")


def _clean(value):
    """Texto da célula; números no formato brasileiro (1.234,56) viram número de verdade."""
    text = "" if value is None else str(value).replace("\n", " ").strip()
    if NUMBER.match(text):
        number = text.replace(".", "").replace(",", ".")
        return float(number) if "." in number else int(number)
    return text


def extract_tables(input_path: str, output_path: str) -> int:
    """Cria uma aba por tabela encontrada (P1_T1, P1_T2…). Retorna quantas tabelas achou."""
    wb = Workbook()
    wb.remove(wb.active)
    count = 0
    with pymupdf.open(input_path) as doc:
        for page in doc:
            for i, table in enumerate(page.find_tables().tables, start=1):
                rows = table.extract()
                if not rows or not any(any(c for c in r) for r in rows):
                    continue
                count += 1
                ws = wb.create_sheet(f"P{page.number + 1}_T{i}")
                for r in rows:
                    ws.append([_clean(c) for c in r])
                for cell in ws[1]:
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill("solid", fgColor="E8ECFE")
                for col in range(1, ws.max_column + 1):
                    width = max(len(str(c.value or "")) for c in ws[get_column_letter(col)])
                    ws.column_dimensions[get_column_letter(col)].width = min(60, max(10, width + 2))
    if not count:
        raise ValueError("Nenhuma tabela encontrada. Em PDF escaneado, rode o OCR antes.")
    wb.save(output_path)
    return count
