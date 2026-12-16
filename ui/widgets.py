"""Componentes visuais reutilizáveis: fila de arquivos com miniaturas e cartões."""

import glob
import os
import re
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import theme as t

THUMB_W, THUMB_H = 92, 118
MAX_TILES = 24  # acima disso a fila vira lista, sem miniaturas
_thumb_cache: dict[tuple[str, float], tuple[object, int]] = {}


def card(master, **kw) -> ctk.CTkFrame:
    opts = dict(fg_color=t.CARD, corner_radius=16, border_width=1, border_color=t.BORDER)
    opts.update(kw)
    return ctk.CTkFrame(master, **opts)


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}".replace(".", ",")
        n /= 1024
    return f"{n} B"


def _thumbnail(path: str):
    """Miniatura da 1ª página (PDF) ou da própria imagem. Devolve (CTkImage|None, páginas)."""
    key = (path, os.path.getmtime(path))
    if key in _thumb_cache:
        return _thumb_cache[key]
    result = (None, 0)
    try:
        from PIL import Image
        ext = Path(path).suffix.lower()
        if ext == ".pdf":
            import pymupdf
            with pymupdf.open(path) as doc:
                pages = doc.page_count
                if doc.needs_pass:
                    result = (None, pages)
                else:
                    page = doc[0]
                    zoom = min(THUMB_W / page.rect.width, THUMB_H / page.rect.height) * 2
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    result = (_to_ctk(img), pages)
        elif ext in (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"):
            with Image.open(path) as img:
                result = (_to_ctk(img.convert("RGB")), 1)
    except Exception:
        pass
    _thumb_cache[key] = result
    return result


def _to_ctk(img):
    img.thumbnail((THUMB_W * 2, THUMB_H * 2))
    w, h = img.size
    scale = min(THUMB_W / w, THUMB_H / h)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(int(w * scale), int(h * scale)))


class FileQueue(ctk.CTkFrame):
    """Fila de arquivos: aceita arrastar e soltar, mostra miniaturas e permite reordenar."""

    def __init__(self, master, extensions: list[str], ordering: bool = False,
                 on_change=None, allow_folder: bool = True, folder_first: bool = False,
                 badges: list[str] | None = None, **kw):
        super().__init__(master, fg_color=t.CARD, corner_radius=16,
                         border_width=1, border_color=t.BORDER, **kw)
        self.extensions = [e.lower() for e in extensions]
        self.ordering = ordering
        self.allow_folder = allow_folder
        self.folder_first = folder_first
        self.badges = badges or []
        self.on_change = None
        self.files: list[str] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
        self.count_label = ctk.CTkLabel(bar, text="", font=t.font(13), text_color=t.MUTED)
        self.count_label.pack(side="left")
        self.clear_btn = ctk.CTkButton(
            bar, text="Limpar", width=72, height=32, corner_radius=10, font=t.font(13),
            fg_color="transparent", border_width=1, border_color=t.BORDER, text_color=t.INK,
            hover_color=t.CARD_ALT, command=self.clear)
        self.add_btn = ctk.CTkButton(
            bar, text="Adicionar", width=96, height=32, corner_radius=10, font=t.font(13),
            fg_color="transparent", border_width=1, border_color=t.BORDER, text_color=t.INK,
            hover_color=t.CARD_ALT, command=self.pick_files)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        self._refresh()
        self.on_change = on_change

    # ── entrada de arquivos ──
    def pick_files(self):
        patterns = " ".join(f"*{e}" for e in self.extensions)
        files = filedialog.askopenfilenames(
            title="Escolha os arquivos",
            filetypes=[("Arquivos aceitos", patterns), ("Todos os arquivos", "*.*")])
        if files:
            self.add(list(files))

    def pick_folder(self):
        folder = filedialog.askdirectory(title="Escolha a pasta")
        if not folder:
            return
        pattern = os.path.join(folder, "**", "*") if self.folder_first else os.path.join(folder, "*")
        found = sorted(f for f in glob.glob(pattern, recursive=self.folder_first)
                       if Path(f).suffix.lower() in self.extensions and not Path(f).name.startswith("~$"))
        if found:
            self.add(found)
        else:
            messagebox.showinfo("Nada encontrado", f"Nenhum arquivo {', '.join(self.extensions)} nessa pasta.")

    def add(self, paths: list[str]):
        added = False
        for p in paths:
            p = os.path.normpath(p)
            if os.path.isfile(p) and Path(p).suffix.lower() in self.extensions and p not in self.files:
                self.files.append(p)
                added = True
        if added:
            self._refresh()

    def handle_drop(self, data: str):
        paths = re.findall(r"\{(.+?)\}", data)
        rest = re.sub(r"\{.+?\}", "", data).split()
        self.add(paths + rest)

    def clear(self):
        self.files.clear()
        self._refresh()

    def _move(self, i: int, delta: int):
        j = i + delta
        if 0 <= j < len(self.files):
            self.files[i], self.files[j] = self.files[j], self.files[i]
            self._refresh()

    def _remove(self, i: int):
        self.files.pop(i)
        self._refresh()

    # ── desenho ──
    def _refresh(self):
        for w in self.body.winfo_children():
            w.destroy()
        if not self.files:
            self.count_label.configure(text="")
            self.clear_btn.pack_forget()
            self.add_btn.pack_forget()
            self._empty_state()
        else:
            self.clear_btn.pack(side="right")
            self.add_btn.pack(side="right", padx=(0, 8))
            self._tiles()
        if self.on_change:
            self.on_change(self.files)

    def _empty_state(self):
        box = ctk.CTkFrame(self.body, fg_color=t.BG, corner_radius=14, border_width=2, border_color=t.BORDER)
        box.grid(row=0, column=0, sticky="nsew", padx=8, pady=4)
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(inner, text="+", font=t.font(34, True), text_color=t.MUTED).pack()
        ctk.CTkLabel(inner, text="Arraste arquivos para cá", font=t.font(17, True), text_color=t.INK).pack()
        ctk.CTkLabel(inner, text="Aceita " + ", ".join(self.extensions), font=t.font(13),
                     text_color=t.MUTED).pack(pady=(2, 12))
        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack()
        primary = dict(height=40, corner_radius=10, font=t.font(14, True), fg_color=t.ACCENT,
                       hover_color=t.ACCENT_HOVER)
        ghost = dict(height=40, corner_radius=10, font=t.font(14), fg_color="transparent", border_width=1,
                     border_color=t.BORDER, text_color=t.INK, hover_color=t.CARD_ALT)
        if self.folder_first:
            ctk.CTkButton(row, text="Escolher pasta", command=self.pick_folder, **primary).pack(side="left")
            ctk.CTkButton(row, text="Escolher arquivos", command=self.pick_files, **ghost).pack(
                side="left", padx=(8, 0))
            return
        ctk.CTkButton(row, text="Escolher arquivos", command=self.pick_files, **primary).pack(side="left")
        if self.allow_folder:
            ctk.CTkButton(row, text="Escolher pasta", command=self.pick_folder, **ghost).pack(
                side="left", padx=(8, 0))

    def _tiles(self):
        compact = len(self.files) > MAX_TILES
        if compact:
            strip = ctk.CTkScrollableFrame(self.body, fg_color="transparent",
                                           scrollbar_button_color=t.BORDER, scrollbar_button_hover_color=t.MUTED)
        else:
            strip = ctk.CTkScrollableFrame(self.body, orientation="horizontal", fg_color="transparent", height=222,
                                           scrollbar_button_color=t.BORDER, scrollbar_button_hover_color=t.MUTED)
        strip.grid(row=0, column=0, sticky="nsew")
        total_pages, total_bytes = 0, 0
        for i, path in enumerate(self.files):
            size = os.path.getsize(path)
            total_bytes += size
            if compact:
                self._row(strip, i, path, size)
                continue
            img, pages = _thumbnail(path)
            total_pages += pages
            self._tile(strip, i, path, img, pages, size)
        noun = "arquivo" if len(self.files) == 1 else "arquivos"
        parts = [f"{len(self.files)} {noun}"]
        if total_pages:
            parts.append(f"{total_pages} páginas" if total_pages != 1 else "1 página")
        parts.append(human_size(total_bytes))
        if self.ordering and len(self.files) > 1 and not self.badges:
            parts.append("a ordem abaixo é a ordem final")
        self.count_label.configure(text="  ·  ".join(parts))

    def _row(self, master, i, path, size):
        """Linha simples (sem miniatura) para filas grandes, como uma pasta inteira."""
        row = ctk.CTkFrame(master, fg_color="transparent")
        row.pack(fill="x", padx=6)
        ctk.CTkLabel(row, text=Path(path).suffix.upper().lstrip("."), width=44, font=t.font(11, True),
                     text_color=t.MUTED).pack(side="left")
        ctk.CTkLabel(row, text=path, font=t.font(13), text_color=t.INK, anchor="w").pack(
            side="left", fill="x", expand=True)
        ctk.CTkLabel(row, text=human_size(size), font=t.font(12), text_color=t.MUTED).pack(side="left", padx=8)
        ctk.CTkButton(row, text="✕", width=30, height=26, corner_radius=8, font=t.font(13), fg_color="transparent",
                      text_color=t.MUTED, hover_color=t.CARD_ALT, command=lambda: self._remove(i)).pack(side="left")

    def _tile(self, master, i, path, img, pages, size):
        tile = ctk.CTkFrame(master, fg_color=t.CARD, corner_radius=14, border_width=1,
                            border_color=t.BORDER, width=168)
        tile.pack(side="left", padx=6, pady=4, anchor="n")

        thumb = ctk.CTkFrame(tile, fg_color=t.CARD_ALT, corner_radius=10, width=144, height=132)
        thumb.pack(padx=10, pady=(10, 6))
        thumb.pack_propagate(False)
        if img is not None:
            ctk.CTkLabel(thumb, text="", image=img).place(relx=0.5, rely=0.5, anchor="center")
        else:
            label = Path(path).suffix.upper().lstrip(".")
            ctk.CTkLabel(thumb, text=label, font=t.font(18, True), text_color=t.MUTED).place(
                relx=0.5, rely=0.5, anchor="center")
        if self.ordering:
            badge = self.badges[i] if i < len(self.badges) else str(i + 1)
            ctk.CTkLabel(thumb, text=badge, width=26, height=26, corner_radius=13,
                         fg_color=t.INK, text_color=t.CARD, font=t.font(12, True)).place(x=8, y=8)

        name = Path(path).name
        short = name if len(name) <= 20 else name[:17] + "…"
        ctk.CTkLabel(tile, text=short, font=t.font(13, True), text_color=t.INK, anchor="w").pack(
            fill="x", padx=12)
        meta = human_size(size) if not pages else f"{pages} pág. · {human_size(size)}"
        ctk.CTkLabel(tile, text=meta, font=t.font(12), text_color=t.MUTED, anchor="w").pack(fill="x", padx=12)

        actions = ctk.CTkFrame(tile, fg_color="transparent")
        actions.pack(fill="x", padx=8, pady=(2, 6))
        small = dict(width=32, height=28, corner_radius=8, font=t.font(13), fg_color="transparent",
                     text_color=t.MUTED, hover_color=t.CARD_ALT)
        if self.ordering:
            ctk.CTkButton(actions, text="◀", command=lambda: self._move(i, -1),
                          state="normal" if i > 0 else "disabled", **small).pack(side="left")
            ctk.CTkButton(actions, text="▶", command=lambda: self._move(i, 1),
                          state="normal" if i < len(self.files) - 1 else "disabled", **small).pack(side="left")
        ctk.CTkButton(actions, text="✕", command=lambda: self._remove(i), **small).pack(side="right")


class Segmented(ctk.CTkFrame):
    """Grupo de botões de escolha única; value() devolve a chave escolhida."""

    def __init__(self, master, options: dict[str, str], default: str, command=None, **kw):
        super().__init__(master, fg_color=t.CARD_ALT, corner_radius=12, **kw)
        self._value = default
        self._command = command
        self._buttons: dict[str, ctk.CTkButton] = {}
        for key, label in options.items():
            b = ctk.CTkButton(self, text=label, height=34, corner_radius=10, font=t.font(13),
                              width=max(64, 9 * len(label) + 28),
                              command=lambda k=key: self.set(k))
            b.pack(side="left", padx=3, pady=3)
            self._buttons[key] = b
        self.set(default, notify=False)

    def set(self, key: str, notify: bool = True):
        self._value = key
        for k, b in self._buttons.items():
            if k == key:
                b.configure(fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER, text_color="#FFFFFF")
            else:
                b.configure(fg_color="transparent", hover_color=t.BORDER, text_color=t.INK)
        if notify and self._command:
            self._command(key)

    def value(self) -> str:
        return self._value
