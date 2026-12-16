"""Paleta, fontes e caminhos de dados do app.

Cores em tupla são (modo claro, modo escuro), como o customtkinter espera.
"""

import os
import sys
from pathlib import Path

import customtkinter as ctk

APP_NAME = "JuntaSeguro"
APP_VERSION = "4.0.0"

ACCENT = "#3157F6"
ACCENT_HOVER = "#1E3FD0"
NEW_BADGE = "#FFB547"
OK = ("#13804B", "#3DDC97")
WARN = ("#A15C00", "#FFB547")
ERROR = ("#C42B1C", "#FF7A6B")

BG = ("#F6F6F3", "#111318")
CARD = ("#FFFFFF", "#1B1E25")
CARD_ALT = ("#EEEEE9", "#232730")
BORDER = ("#E2E2DC", "#2C313B")
INK = ("#16181D", "#E9EAEE")
MUTED = ("#565B68", "#9CA2AE")

SIDEBAR = ("#16181D", "#0C0E12")
SIDEBAR_ACTIVE = "#262A33"
SIDEBAR_TEXT = "#C9CCD4"
SIDEBAR_MUTED = "#8E94A1"
SIDEBAR_CARD = "#1F232B"

if sys.platform == "win32":
    FAMILY, FAMILY_BOLD = "Segoe UI", "Segoe UI Semibold"
elif sys.platform == "darwin":
    FAMILY, FAMILY_BOLD = "Helvetica Neue", "Helvetica Neue"
else:
    FAMILY, FAMILY_BOLD = "DejaVu Sans", "DejaVu Sans"


def font(size: int = 14, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FAMILY_BOLD if bold else FAMILY, size=size,
                       weight="bold" if bold else "normal")


def _data_root() -> Path:
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def data_dir() -> Path:
    """Pasta persistente do usuário (fora da pasta temporária do .exe).

    O app se chamava SecureDoc: se a pasta antiga existir, ela é renomeada
    para manter o histórico e as preferências.
    """
    root = _data_root()
    lower = sys.platform not in ("win32", "darwin")
    base = root / ("juntaseguro" if lower else "JuntaSeguro")
    old = root / ("securedoc" if lower else "SecureDoc")
    if not base.exists() and old.is_dir():
        try:
            old.rename(base)
        except OSError:
            pass
    base.mkdir(parents=True, exist_ok=True)
    return base
