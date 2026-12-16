"""Janela principal: barra lateral com busca, telas de ferramenta, histórico e sobre."""

import os
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import storage
from . import theme as t
from .tools import BY_ID, GROUPS, TOOLS, Skipped, Tool
from .widgets import FileQueue, card

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    _Base = (ctk.CTk, TkinterDnD.DnDWrapper)
except Exception:  # sem tkinterdnd2: o app funciona, só sem arrastar e soltar
    TkinterDnD = None
    DND_FILES = None
    _Base = (ctk.CTk,)


def open_folder(path: str):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as e:
        messagebox.showerror("Não foi possível abrir a pasta", str(e))


class ToolPage(ctk.CTkFrame):
    """Tela genérica de uma ferramenta: fila de arquivos, opções e barra de ação."""

    def __init__(self, master, app: "JuntaSeguroApp", tool: Tool):
        super().__init__(master, fg_color="transparent")
        self.app, self.tool = app, tool
        self.dest: str | None = None
        self.read_options = None
        self.cancel_flag = threading.Event()
        self.running = False
        self.last_dir: str | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(head, text=tool.label, font=t.font(30, True), text_color=t.INK, anchor="w").pack(anchor="w")
        sub = tool.subtitle + ("  " + " ".join(tool.notes) if tool.notes else "")
        ctk.CTkLabel(head, text=sub, font=t.font(14), text_color=t.MUTED, anchor="w").pack(anchor="w", pady=(2, 0))

        self.queue = FileQueue(self, tool.exts, ordering=tool.ordering, on_change=self._on_files,
                               folder_first=tool.folder_first, badges=tool.badges)
        self.queue.grid(row=1, column=0, sticky="nsew")

        row = 2
        if tool.options:
            opts = card(self)
            opts.grid(row=row, column=0, sticky="ew", pady=(14, 0))
            inner = ctk.CTkFrame(opts, fg_color="transparent")
            inner.pack(fill="x", padx=4, pady=8)
            self.read_options = tool.options(inner)
            row += 1

        bar = card(self)
        bar.grid(row=row, column=0, sticky="ew", pady=(14, 0))
        bar.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="ew", padx=16, pady=12)
        self.dest_label = ctk.CTkLabel(left, text="", font=t.font(13), text_color=t.MUTED, anchor="w")
        self.dest_label.pack(anchor="w")
        self.status = ctk.CTkLabel(left, text="", font=t.font(13, True), text_color=t.MUTED, anchor="w")
        self.progress = ctk.CTkProgressBar(left, height=6, corner_radius=3, progress_color=t.ACCENT,
                                           fg_color=t.CARD_ALT)

        btns = ctk.CTkFrame(bar, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e", padx=(0, 14), pady=12)
        ghost = dict(height=44, corner_radius=12, font=t.font(14), fg_color="transparent", border_width=1,
                     border_color=t.BORDER, text_color=t.INK, hover_color=t.CARD_ALT)
        self.open_btn = ctk.CTkButton(btns, text="Abrir pasta", width=110,
                                      command=lambda: self.last_dir and open_folder(self.last_dir), **ghost)
        self.dest_btn = ctk.CTkButton(btns, text="Alterar destino", width=130, command=self._choose_dest, **ghost)
        self.dest_btn.pack(side="left", padx=(0, 8))
        self.cancel_btn = ctk.CTkButton(btns, text="Parar", width=80, command=self.cancel_flag.set, **ghost)
        self.run_btn = ctk.CTkButton(btns, text="", width=200, height=44, corner_radius=12,
                                     font=t.font(15, True), fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER,
                                     text_color="#FFFFFF", text_color_disabled="#E4E8FF", command=self.start)
        self.run_btn.pack(side="left")

        self._update_dest_label()
        self._on_files([])

    # ── estado ──
    def _on_files(self, files):
        n = len(files)
        if self.tool.mode == "all":
            count = str(n) if n else ""
        else:
            count = (f"{n} arquivo" if n == 1 else f"{n} arquivos") if n else ""
        txt = " ".join(self.tool.action.format(n=count).split()) if n else "Adicione arquivos"
        enabled = bool(n) and not self.running
        self.run_btn.configure(text=txt, state="normal" if enabled else "disabled",
                               fg_color=t.ACCENT if enabled or self.running else t.CARD_ALT,
                               text_color_disabled="#E4E8FF" if self.running else t.MUTED)
        self._update_dest_label()
        self.after_idle(self.app._register_drop, self)

    def _choose_dest(self):
        if self.dest:
            self.dest = None
        else:
            folder = filedialog.askdirectory(title="Onde salvar os resultados?")
            if folder:
                self.dest = folder
        self._update_dest_label()

    def _update_dest_label(self):
        if self.dest:
            self.dest_label.configure(text=f"Salvar em  {self.dest}")
            self.dest_btn.configure(text="Usar pasta original")
        else:
            self.dest_label.configure(text="Salvar na mesma pasta dos arquivos originais")
            self.dest_btn.configure(text="Alterar destino")

    def _set_status(self, text, color=t.MUTED, progress=None):
        self.status.configure(text=text, text_color=color)
        self.status.pack(anchor="w", pady=(4, 0))
        if progress is not None:
            self.progress.pack(fill="x", pady=(6, 0))
            self.progress.set(progress)

    # ── execução ──
    def start(self):
        files = list(self.queue.files)
        if not files or self.running:
            return
        try:
            opts = self.read_options() if self.read_options else {}
        except ValueError as e:
            self._set_status(str(e), t.ERROR)
            return
        opts["_files"], opts["_dest"] = files, self.dest
        self.running = True
        self.cancel_flag.clear()
        self.open_btn.pack_forget()
        self.run_btn.configure(state="disabled", text="Processando…")
        self.cancel_btn.pack(side="left", padx=(0, 8), before=self.run_btn)
        self._set_status(opts.pop("_status", "Começando…"), progress=0)
        threading.Thread(target=self._work, args=(files, opts), daemon=True).start()

    def _work(self, files, opts):
        tool, ok, errors, notes, out_dir, skipped = self.tool, 0, [], [], None, 0
        jobs = [files] if tool.mode == "all" else files
        for i, job in enumerate(jobs):
            if self.cancel_flag.is_set():
                break
            first = job[0] if isinstance(job, list) else job
            out_dir = self.dest or str(Path(first).parent)
            name = f"{len(job)} arquivos" if isinstance(job, list) else Path(job).name
            self.after(0, self._set_status, f"{i + 1} de {len(jobs)}  ·  {name}", t.MUTED, i / len(jobs))
            try:
                outputs, note = tool.run(job, out_dir, opts)
                ok += 1
                detail = ", ".join(Path(o).name for o in outputs) + (f" ({note})" if note else "")
                if note:
                    notes.append(note)
                storage.add_history(tool.label, name, True, detail)
            except Skipped:
                skipped += 1
            except Exception as e:  # mostramos qualquer falha ao usuário, sem derrubar o app
                errors.append(f"{name}: {e}")
                storage.add_history(tool.label, name, False, str(e)[:300])
        self.after(0, self._finish, ok, errors, notes, out_dir, len(jobs), skipped)

    def _finish(self, ok, errors, notes, out_dir, total, skipped=0):
        self.running = False
        self.cancel_btn.pack_forget()
        self.progress.set(1)
        self._on_files(self.queue.files)
        cancelled = self.cancel_flag.is_set() and ok + len(errors) + skipped < total
        if cancelled:
            self._set_status(f"Parado. {ok} de {total} concluído(s).", t.WARN)
        elif errors:
            self._set_status(f"{ok} concluído(s), {len(errors)} com erro. {errors[0]}"[:160], t.ERROR)
        else:
            extra = f"  {notes[0]}" if len(notes) == 1 else ""
            if skipped:
                extra += f"  {ok} processado(s), {skipped} pulado(s) por não se aplicar."
            self._set_status(f"Pronto.{extra}", t.OK)
        if ok and out_dir and os.path.isdir(out_dir):
            self.last_dir = out_dir
            self.open_btn.pack(side="left", padx=(0, 8), before=self.dest_btn)
        self.app.refresh_history()


class JuntaSeguroApp(*_Base):
    def __init__(self):
        super().__init__()
        if TkinterDnD is not None:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception:
                self.TkdndVersion = None

        self.settings = storage.load_settings()
        ctk.set_appearance_mode(self.settings.get("theme", "light"))
        self.title(f"{t.APP_NAME} {t.APP_VERSION}")
        self.geometry("1200x780")
        self.minsize(1000, 680)
        self.configure(fg_color=t.BG)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.nav: dict[str, tuple[ctk.CTkFrame, ctk.CTkButton, ctk.CTkFrame, Tool | None]] = {}
        self.group_labels: dict[str, ctk.CTkLabel] = {}
        self.current = None

        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=28, pady=24)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.bind("<Control-k>", lambda e: self._focus_search())
        self.bind("<Control-K>", lambda e: self._focus_search())
        self.show(self.settings.get("last_tool") if self.settings.get("last_tool") in self.nav else "merge")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── barra lateral ──
    def _build_sidebar(self):
        side = ctk.CTkFrame(self, width=288, corner_radius=0, fg_color=t.SIDEBAR)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(2, weight=1)

        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=18, pady=(20, 14))
        ctk.CTkLabel(brand, text="J", width=34, height=34, corner_radius=10, fg_color=t.ACCENT,
                     text_color="#FFFFFF", font=t.font(17, True)).pack(side="left")
        ctk.CTkLabel(brand, text=t.APP_NAME, font=t.font(19, True), text_color="#FFFFFF").pack(side="left", padx=10)

        self.search = ctk.CTkEntry(side, placeholder_text="Buscar ferramenta   Ctrl+K", height=38,
                                   corner_radius=10, font=t.font(13), fg_color=t.SIDEBAR_CARD,
                                   border_color="#2C313B", text_color="#FFFFFF",
                                   placeholder_text_color=t.SIDEBAR_MUTED)
        self.search.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 6))
        self.search.bind("<KeyRelease>", lambda e: self._filter())
        self.search.bind("<Return>", lambda e: self._open_first_match())
        self.search.bind("<Escape>", lambda e: (self.search.delete(0, "end"), self._filter(), self.focus()))

        nav = ctk.CTkScrollableFrame(side, fg_color="transparent", scrollbar_button_color=t.SIDEBAR_CARD)
        nav.grid(row=2, column=0, sticky="nsew", padx=6)
        self.nav_frame = nav
        for group in GROUPS:
            lbl = ctk.CTkLabel(nav, text=group, font=t.font(12, True), text_color=t.SIDEBAR_MUTED, anchor="w")
            lbl.pack(fill="x", padx=12, pady=(12, 2))
            self.group_labels[group] = lbl
            for tool in (x for x in TOOLS if x.group == group):
                self._nav_item(nav, tool.id, tool.short or tool.label, tool, tool.is_new)
        lbl = ctk.CTkLabel(nav, text="App", font=t.font(12, True), text_color=t.SIDEBAR_MUTED, anchor="w")
        lbl.pack(fill="x", padx=12, pady=(12, 2))
        self.group_labels["App"] = lbl
        self._nav_item(nav, "history", "Histórico", None)
        self._nav_item(nav, "about", "Sobre", None)

        foot = ctk.CTkFrame(side, fg_color=t.SIDEBAR_CARD, corner_radius=12)
        foot.grid(row=3, column=0, sticky="ew", padx=14, pady=(8, 14))
        top = ctk.CTkFrame(foot, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 0))
        ctk.CTkFrame(top, width=8, height=8, corner_radius=4, fg_color="#3DDC97").pack(side="left")
        ctk.CTkLabel(top, text="Offline", font=t.font(13, True), text_color="#FFFFFF").pack(side="left", padx=8)
        self.theme_btn = ctk.CTkButton(top, text="", width=78, height=28, corner_radius=8, font=t.font(12),
                                       fg_color=t.SIDEBAR_ACTIVE, hover_color="#30353F", text_color=t.SIDEBAR_TEXT,
                                       command=self._toggle_theme)
        self.theme_btn.pack(side="right")
        ctk.CTkLabel(foot, text="Nada sai deste computador.", font=t.font(12), text_color=t.SIDEBAR_TEXT,
                     anchor="w").pack(fill="x", padx=12, pady=(2, 10))
        self._update_theme_btn()

    def _nav_item(self, parent, page_id, label, tool, is_new=False):
        row = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=10, height=38)
        row.pack(fill="x", padx=4, pady=1)
        dot = ctk.CTkFrame(row, width=8, height=8, corner_radius=4, fg_color="transparent",
                           border_width=1, border_color="#5B606C")
        dot.place(x=12, rely=0.5, anchor="w")
        if is_new:
            ctk.CTkLabel(row, text="novo", font=t.font(11, True), text_color="#16181D", fg_color=t.NEW_BADGE,
                         corner_radius=6, width=38, height=20).pack(side="right", padx=(4, 8))
        btn = ctk.CTkButton(row, text=label, anchor="w", height=36, corner_radius=10, font=t.font(14),
                            fg_color="transparent", hover_color=t.SIDEBAR_ACTIVE, text_color=t.SIDEBAR_TEXT,
                            command=lambda: self.show(page_id))
        btn.pack(side="left", fill="x", expand=True, padx=(26, 0))
        self.nav[page_id] = (row, btn, dot, tool)

    def _focus_search(self):
        self.search.focus_set()
        self.search.select_range(0, "end")
        return "break"

    def _matches(self, page_id, q):
        _, btn, _, tool = self.nav[page_id]
        extra = f" {tool.label} {tool.keywords} {tool.group}" if tool else ""
        hay = (btn.cget("text") + extra).lower()
        return all(word in hay for word in q.split())

    def _filter(self):
        q = self.search.get().strip().lower()
        for w in self.nav_frame.winfo_children():
            w.pack_forget()
        groups = GROUPS + ["App"]
        for group in groups:
            ids = [x.id for x in TOOLS if x.group == group] if group != "App" else ["history", "about"]
            visible = [i for i in ids if not q or self._matches(i, q)]
            if visible:
                self.group_labels[group].pack(fill="x", padx=12, pady=(12, 2))
                for i in visible:
                    self.nav[i][0].pack(fill="x", padx=4, pady=1)

    def _open_first_match(self):
        q = self.search.get().strip().lower()
        for page_id in [x.id for x in TOOLS] + ["history", "about"]:
            if q and self._matches(page_id, q):
                self.show(page_id)
                self.search.delete(0, "end")
                self._filter()
                return

    # ── navegação ──
    def show(self, page_id):
        if self.current == page_id:
            return
        self.current = page_id
        for pid, (row, btn, dot, _) in self.nav.items():
            active = pid == page_id
            row.configure(fg_color=t.SIDEBAR_ACTIVE if active else "transparent")
            btn.configure(text_color="#FFFFFF" if active else t.SIDEBAR_TEXT,
                          font=t.font(14, active), fg_color=t.SIDEBAR_ACTIVE if active else "transparent")
            dot.configure(fg_color=t.ACCENT if active else "transparent",
                          border_color=t.ACCENT if active else "#5B606C")
        for p in self.pages.values():
            p.grid_remove()
        if page_id not in self.pages:
            self.pages[page_id] = self._make_page(page_id)
        self.pages[page_id].grid(row=0, column=0, sticky="nsew")
        self._register_drop(self.pages[page_id])
        if page_id in BY_ID:
            storage.save_settings(last_tool=page_id)

    def _make_page(self, page_id):
        if page_id == "history":
            return self._history_page()
        if page_id == "about":
            return self._about_page()
        return ToolPage(self.content, self, BY_ID[page_id])

    def _register_drop(self, page):
        """Faz a tela inteira aceitar arquivos arrastados (o tkdnd é por widget)."""
        if not isinstance(page, ToolPage) or DND_FILES is None or not getattr(self, "TkdndVersion", None):
            return

        def bind(w):
            try:
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<Drop>>", lambda e: page.queue.handle_drop(e.data))
            except Exception:
                pass
            for c in w.winfo_children():
                bind(c)
        bind(page)

    # ── histórico ──
    def _history_page(self):
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(page, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        txt = ctk.CTkFrame(head, fg_color="transparent")
        txt.pack(side="left")
        ctk.CTkLabel(txt, text="Histórico", font=t.font(30, True), text_color=t.INK).pack(anchor="w")
        ctk.CTkLabel(txt, text="Registrado só neste computador.", font=t.font(14),
                     text_color=t.MUTED).pack(anchor="w", pady=(2, 0))
        ctk.CTkButton(head, text="Limpar histórico", height=40, corner_radius=12, font=t.font(14),
                      fg_color="transparent", border_width=1, border_color=t.BORDER, text_color=t.INK,
                      hover_color=t.CARD_ALT, command=self._clear_history).pack(side="right")
        self.history_list = ctk.CTkScrollableFrame(page, fg_color=t.CARD, corner_radius=16, border_width=1,
                                                   border_color=t.BORDER)
        self.history_list.grid(row=1, column=0, sticky="nsew")
        self.history_list.grid_columnconfigure(2, weight=1)
        self._fill_history()
        return page

    def _fill_history(self):
        box = self.history_list
        for w in box.winfo_children():
            w.destroy()
        entries = list(reversed(storage.load_history()))
        if not entries:
            ctk.CTkLabel(box, text="Nada por aqui ainda. O que você processar aparece nesta lista.",
                         font=t.font(14), text_color=t.MUTED).grid(row=0, column=0, columnspan=4, pady=40, padx=20)
            return
        for c, h in enumerate(["Quando", "Ferramenta", "Arquivo e resultado", "Situação"]):
            ctk.CTkLabel(box, text=h, font=t.font(12, True), text_color=t.MUTED, anchor="w").grid(
                row=0, column=c, sticky="w", padx=14, pady=(10, 6))
        for r, e in enumerate(entries[:300], start=1):
            ok = e.get("ok")
            vals = [e.get("when", ""), e.get("tool", ""),
                    f"{e.get('source', '')}  →  {e.get('detail', '')}" if ok else e.get("source", ""),
                    "Concluído" if ok else f"Erro: {e.get('detail', '')[:60]}"]
            for c, v in enumerate(vals):
                ctk.CTkLabel(box, text=v, font=t.font(13, c == 3), anchor="w", justify="left",
                             wraplength=420 if c == 2 else 0,
                             text_color=(t.OK if ok else t.ERROR) if c == 3 else t.INK).grid(
                    row=r, column=c, sticky="w", padx=14, pady=4)

    def refresh_history(self):
        if "history" in self.pages:
            self._fill_history()

    def _clear_history(self):
        if messagebox.askyesno("Limpar histórico", "Apagar todo o histórico deste computador?"):
            storage.clear_history()
            self._fill_history()

    # ── sobre ──
    def _about_page(self):
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(page, text=t.APP_NAME, font=t.font(30, True), text_color=t.INK).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(page, text=f"Versão {t.APP_VERSION}  ·  suíte de PDF e Word que funciona sem internet",
                     font=t.font(14), text_color=t.MUTED).grid(row=1, column=0, sticky="w", pady=(2, 16))
        box = card(page)
        box.grid(row=2, column=0, sticky="ew")
        for c in range(2):
            box.grid_columnconfigure(c, weight=1)
        for i, tool in enumerate(TOOLS):
            cell = ctk.CTkFrame(box, fg_color="transparent")
            cell.grid(row=i // 2, column=i % 2, sticky="w", padx=20, pady=8)
            ctk.CTkLabel(cell, text=tool.label, font=t.font(14, True), text_color=t.INK).pack(anchor="w")
            ctk.CTkLabel(cell, text=tool.subtitle, font=t.font(13), text_color=t.MUTED,
                         wraplength=380, justify="left").pack(anchor="w")
        ctk.CTkLabel(page, text=f"Por Raoni Moraes  ·  github.com/rmoraes23  ·  dados do app em {storage.HISTORY_FILE.parent}",
                     font=t.font(12), text_color=t.MUTED).grid(row=3, column=0, sticky="w", pady=16)
        return page

    # ── tema e saída ──
    def _toggle_theme(self):
        mode = "light" if ctk.get_appearance_mode() == "Dark" else "dark"
        ctk.set_appearance_mode(mode)
        storage.save_settings(theme=mode)
        self._update_theme_btn()

    def _update_theme_btn(self):
        self.theme_btn.configure(text="Claro" if ctk.get_appearance_mode() == "Dark" else "Escuro")

    def _on_close(self):
        busy = any(isinstance(p, ToolPage) and p.running for p in self.pages.values())
        if busy and not messagebox.askyesno("Ainda processando", "Uma operação está em andamento. Sair mesmo assim?"):
            return
        self.destroy()


def run():
    JuntaSeguroApp().mainloop()
