"""Conversão para PDF/A-2b (arquivamento de longo prazo), usando o Ghostscript local."""

import glob
import shutil
import subprocess
import sys


def find_ghostscript() -> str | None:
    for name in ("gswin64c", "gswin32c", "gs"):
        exe = shutil.which(name)
        if exe:
            return exe
    if sys.platform == "win32":
        found = sorted(glob.glob(r"C:\Program Files\gs\gs*\bin\gswin64c.exe")
                       + glob.glob(r"C:\Program Files (x86)\gs\gs*\bin\gswin32c.exe"))
        if found:
            return found[-1]
    return None


def convert_to_pdfa(input_path: str, output_path: str) -> str:
    gs = find_ghostscript()
    if not gs:
        raise RuntimeError("A conversão para PDF/A precisa do Ghostscript instalado (ghostscript.com). "
                           "Instale e abra o JuntaSeguro de novo.")
    cmd = [
        gs, "-dPDFA=2", "-dBATCH", "-dNOPAUSE", "-dNOSAFER", "-dQUIET",
        "-sDEVICE=pdfwrite", "-dPDFACompatibilityPolicy=1",
        "-sColorConversionStrategy=RGB", "-dEmbedAllFonts=true",
        f"-sOutputFile={output_path}", input_path,
    ]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600, creationflags=flags)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["erro desconhecido"]
        raise RuntimeError(f"O Ghostscript não conseguiu converter: {detail[0]}")
    return output_path
