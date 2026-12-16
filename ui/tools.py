"""Catálogo de ferramentas: textos, opções de cada tela e a função que executa.

Para criar uma ferramenta nova basta acrescentar um Tool a TOOLS.
"""

import datetime
import os
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog
from typing import Callable

import customtkinter as ctk

import core
from core.convert import IMAGE_EXTS
from . import theme as t
from .widgets import Segmented, human_size


class Skipped(Exception):
    """O arquivo não se aplica à operação (ex.: .docx num lote de PDFs). Não conta como erro."""


@dataclass
class Tool:
    id: str
    group: str
    label: str
    subtitle: str
    exts: list[str]
    action: str                        # texto do botão principal, ex.: "Juntar {n} arquivos"
    run: Callable                      # each: (arquivo, pasta, opts) / all: (arquivos, pasta, opts)
    mode: str = "each"                 # "each" = um resultado por arquivo; "all" = um só resultado
    ordering: bool = False
    is_new: bool = False
    keywords: str = ""
    options: Callable | None = None    # (frame) -> função que lê as opções (ou lança ValueError)
    short: str = ""                    # nome curto para a barra lateral (padrão: label)
    folder_first: bool = False         # tela pensada para escolher uma pasta inteira (com subpastas)
    badges: list[str] = field(default_factory=list)  # rótulos fixos por posição na fila
    notes: list[str] = field(default_factory=list)


def unique_path(folder: str, name: str) -> str:
    """Evita sobrescrever: 'x.pdf' vira 'x (2).pdf' se já existir."""
    target = Path(folder) / name
    n = 2
    while target.exists():
        target = Path(folder) / f"{Path(name).stem} ({n}){Path(name).suffix}"
        n += 1
    return str(target)


def _out(src: str, folder: str, suffix: str) -> str:
    return unique_path(folder, Path(src).stem + suffix)


def _stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


# ── pequenos construtores de formulário ──

def _label(parent, text, row, col=0):
    ctk.CTkLabel(parent, text=text, font=t.font(13, True), text_color=t.INK, anchor="w").grid(
        row=row, column=col, sticky="w", padx=(16, 12), pady=8)


def _hint(parent, text, row, col=1, span=3):
    ctk.CTkLabel(parent, text=text, font=t.font(12), text_color=t.MUTED, anchor="w", justify="left",
                 wraplength=620).grid(row=row, column=col, columnspan=span, sticky="w", padx=(0, 16), pady=(0, 8))


def _entry(parent, row, placeholder="", width=260, show=None, col=1, span=1):
    e = ctk.CTkEntry(parent, placeholder_text=placeholder, width=width, height=38, corner_radius=10,
                     font=t.font(14), border_color=t.BORDER, fg_color=t.BG, text_color=t.INK, show=show)
    e.grid(row=row, column=col, columnspan=span, sticky="w", padx=(0, 16), pady=8)
    return e


def _seg(parent, row, options, default, col=1, command=None):
    s = Segmented(parent, options, default, command=command)
    s.grid(row=row, column=col, columnspan=3, sticky="w", padx=(0, 16), pady=8)
    return s


def _name_option(default_stem):
    def build(f):
        e = _entry(f, 0, f"{default_stem}_{_stamp()[:8]}", width=320)
        _label(f, "Nome do arquivo", 0)
        return lambda: {"name": e.get().strip()}
    return build


def _final_name(opts, default_stem) -> str:
    name = (opts.get("name") or f"{default_stem}_{_stamp()}").strip()
    return name if name.lower().endswith(".pdf") else name + ".pdf"


# ── opções específicas ──

def _opts_pdf2img(f):
    _label(f, "Formato", 0)
    fmt = _seg(f, 0, {"png": "PNG", "jpg": "JPG"}, "png")
    _label(f, "Qualidade", 1)
    dpi = _seg(f, 1, {"72": "Tela (72 dpi)", "150": "Padrão (150 dpi)", "300": "Impressão (300 dpi)"}, "150")
    return lambda: {"fmt": fmt.value(), "dpi": int(dpi.value())}


def _opts_split(f):
    _label(f, "Páginas", 0)
    e = _entry(f, 0, "Ex.: 1-3, 5, 8-10")
    _hint(f, "Vírgula separa páginas soltas; hífen marca um intervalo.", 1)

    def read():
        if not e.get().strip():
            raise ValueError("Digite as páginas que quer extrair (ex.: 1-3, 5).")
        return {"ranges": e.get()}
    return read


def _opts_compress(f):
    _label(f, "Nível", 0)
    lvl = _seg(f, 0, {"light": "Leve", "medium": "Recomendado", "extreme": "Máximo"}, "medium")
    _hint(f, "Máximo também reduz a resolução das imagens (para ~110 dpi). Bom para e-mail.", 1)
    return lambda: {"level": lvl.value()}


def _opts_pages(f):
    _label(f, "Girar páginas", 0)
    rot = _entry(f, 0, "Ex.: 1, 4-6")
    angle = _seg(f, 0, {"90": "90° direita", "180": "180°", "270": "90° esquerda"}, "90", col=2)
    _label(f, "Excluir páginas", 1)
    dele = _entry(f, 1, "Ex.: 2, 10-12")
    _hint(f, "Use a numeração original do arquivo. Deixe em branco o que não quiser fazer.", 2)

    def read():
        if not rot.get().strip() and not dele.get().strip():
            raise ValueError("Informe páginas para girar ou excluir.")
        return {"rotate": rot.get(), "angle": int(angle.value()), "delete": dele.get()}
    return read


def _opts_protect(f):
    _label(f, "Senha", 0)
    p1 = _entry(f, 0, "Senha para abrir o PDF", show="•")
    _label(f, "Confirmar", 1)
    p2 = _entry(f, 1, "Repita a senha", show="•")
    show = ctk.BooleanVar(value=False)

    def toggle():
        for e in (p1, p2):
            e.configure(show="" if show.get() else "•")
    ctk.CTkCheckBox(f, text="Mostrar senha", variable=show, command=toggle, font=t.font(13),
                    text_color=t.INK, fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER).grid(
        row=0, column=2, sticky="w", pady=8)
    _hint(f, "Criptografia AES-256. Guarde a senha: sem ela não há como abrir o arquivo.", 2)

    def read():
        if not p1.get():
            raise ValueError("Digite a senha de abertura.")
        if p1.get() != p2.get():
            raise ValueError("As senhas não conferem.")
        return {"password": p1.get()}
    return read


def _opts_redact(f):
    _label(f, "O que ocultar", 0)
    row = ctk.CTkFrame(f, fg_color="transparent")
    row.grid(row=0, column=1, columnspan=3, sticky="w", pady=8)
    vars_ = {}
    for key, (label, _) in core.PATTERNS.items():
        v = ctk.BooleanVar(value=key in ("cpf", "email"))
        ctk.CTkCheckBox(row, text=label, variable=v, font=t.font(13), text_color=t.INK,
                        fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER).pack(side="left", padx=(0, 18))
        vars_[key] = v
    _label(f, "Outros termos", 1)
    terms = _entry(f, 1, "Nomes ou palavras, separados por vírgula", width=420, span=3)
    _hint(f, "O texto encontrado é apagado do arquivo e coberto por uma tarja preta. "
             "Confira o resultado antes de compartilhar: textos dentro de imagens não são detectados.", 2)

    def read():
        kinds = [k for k, v in vars_.items() if v.get()]
        custom = [x for x in terms.get().split(",") if x.strip()]
        if not kinds and not custom:
            raise ValueError("Marque ao menos um tipo de dado ou digite um termo.")
        return {"kinds": kinds, "terms": custom}
    return read


def _opts_watermark(f):
    _label(f, "Tipo", 0)
    state = {"img": ""}
    _label(f, "Texto", 1)
    text = _entry(f, 1, "CONFIDENCIAL", width=280)
    colors = {"#64748B": "Cinza", "#16181D": "Preto", "#C42B1C": "Vermelho", "#3157F6": "Azul"}
    color = _seg(f, 1, colors, "#64748B", col=2)
    _label(f, "Imagem", 2)
    img_row = ctk.CTkFrame(f, fg_color="transparent")
    img_row.grid(row=2, column=1, columnspan=3, sticky="w", pady=8)
    img_label = ctk.CTkLabel(img_row, text="Nenhuma imagem escolhida", font=t.font(13), text_color=t.MUTED)

    def pick():
        p = filedialog.askopenfilename(title="Imagem da marca d'água",
                                       filetypes=[("Imagens", "*.png *.jpg *.jpeg")])
        if p:
            state["img"] = p
            img_label.configure(text=os.path.basename(p), text_color=t.INK)
    img_btn = ctk.CTkButton(img_row, text="Escolher imagem", height=34, corner_radius=10, font=t.font(13),
                            fg_color="transparent", border_width=1, border_color=t.BORDER,
                            text_color=t.INK, hover_color=t.CARD_ALT, command=pick)
    img_btn.pack(side="left", padx=(0, 12))
    img_label.pack(side="left")

    def on_type(kind):
        is_text = kind == "text"
        text.configure(state="normal" if is_text else "disabled")
        img_btn.configure(state="disabled" if is_text else "normal")
    kind = _seg(f, 0, {"text": "Texto", "image": "Imagem"}, "text", command=on_type)
    on_type("text")

    _label(f, "Opacidade", 3)
    opacity = ctk.CTkSlider(f, from_=0.1, to=1.0, number_of_steps=9, width=240,
                            button_color=t.ACCENT, button_hover_color=t.ACCENT_HOVER, progress_color=t.ACCENT)
    opacity.set(0.3)
    opacity.grid(row=3, column=1, sticky="w", pady=8)
    rot_row = ctk.CTkFrame(f, fg_color="transparent")
    rot_row.grid(row=3, column=2, columnspan=2, sticky="w", pady=8)
    ctk.CTkLabel(rot_row, text="Rotação", font=t.font(13, True), text_color=t.INK).pack(side="left", padx=(0, 12))
    rotation = Segmented(rot_row, {"0": "0°", "30": "30°", "45": "45°", "90": "90°"}, "45")
    rotation.pack(side="left")

    def read():
        k = kind.value()
        if k == "text" and not text.get().strip():
            raise ValueError("Digite o texto da marca d'água.")
        if k == "image" and not state["img"]:
            raise ValueError("Escolha a imagem da marca d'água.")
        return {"wm_type": k, "text": text.get(), "img_path": state["img"], "color": color.value(),
                "opacity": float(opacity.get()), "rotation": float(rotation.value())}
    return read


def _opts_number(f):
    _label(f, "Posição", 0)
    vert = _seg(f, 0, {"footer": "Rodapé", "header": "Cabeçalho"}, "footer")
    horiz = _seg(f, 0, {"left": "Esquerda", "center": "Centro", "right": "Direita"}, "center", col=2)
    _label(f, "Formato", 1)
    fmt = _seg(f, 1, {"n": "1", "total": "1 de 10"}, "n")
    style = _seg(f, 1, {"arabic": "1, 2, 3", "roman": "I, II, III"}, "arabic", col=2)
    _label(f, "Fonte", 2)
    fnt = _seg(f, 2, {"Helvetica": "Helvetica", "Times-Roman": "Times", "Courier": "Courier"}, "Helvetica")
    return lambda: {"position": f"{vert.value()}-{horiz.value()}", "with_total": fmt.value() == "total",
                    "roman": style.value() == "roman", "font_name": fnt.value()}


def _file_picker(f, row, label, filetypes, empty_text):
    _label(f, label, row)
    box = ctk.CTkFrame(f, fg_color="transparent")
    box.grid(row=row, column=1, columnspan=3, sticky="w", pady=8)
    state = {"path": ""}
    name = ctk.CTkLabel(box, text=empty_text, font=t.font(13), text_color=t.MUTED)

    def pick():
        p = filedialog.askopenfilename(title=label, filetypes=filetypes)
        if p:
            state["path"] = p
            name.configure(text=os.path.basename(p), text_color=t.INK)
    ctk.CTkButton(box, text="Escolher", height=34, width=96, corner_radius=10, font=t.font(13),
                  fg_color="transparent", border_width=1, border_color=t.BORDER, text_color=t.INK,
                  hover_color=t.CARD_ALT, command=pick).pack(side="left", padx=(0, 12))
    name.pack(side="left")
    return state


def _opts_sign(f):
    cert = _file_picker(f, 0, "Certificado A1", [("Certificado A1", "*.pfx *.p12")], "Arquivo .pfx ou .p12")
    _label(f, "Senha", 1)
    pwd = _entry(f, 1, "Senha do certificado", show="•")
    visible = ctk.BooleanVar(value=True)
    ctk.CTkCheckBox(f, text="Selo visível na última página", variable=visible, font=t.font(13),
                    text_color=t.INK, fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER).grid(
        row=1, column=2, sticky="w", pady=8)
    _label(f, "Motivo e local", 2)
    reason = _entry(f, 2, "Motivo (opcional)", width=260)
    place = _entry(f, 2, "Cidade, UF (opcional)", width=200, col=2)
    _hint(f, "Assinatura PAdES com SHA-256, feita no computador. Sem internet não há carimbo de tempo: "
             "vale a data do relógio do Windows. A senha não é guardada.", 3)

    def read():
        if not cert["path"]:
            raise ValueError("Escolha o arquivo do certificado (.pfx).")
        signer = core.load_certificate(cert["path"], pwd.get())
        return {"pfx": cert["path"], "password": pwd.get(), "reason": reason.get().strip(),
                "location": place.get().strip(), "visible": visible.get(),
                "_status": f"Assinando como {core.certificate_owner(signer)}"}
    return read


def _opts_ocr(f):
    _label(f, "Idioma", 0)
    lang = _seg(f, 0, {"por": "Português", "por+eng": "Português e inglês", "eng": "Inglês"}, "por")
    skip = ctk.BooleanVar(value=True)
    _label(f, "Páginas", 1)
    ctk.CTkCheckBox(f, text="Pular páginas que já têm texto", variable=skip, font=t.font(13),
                    text_color=t.INK, fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER).grid(
        row=1, column=1, columnspan=3, sticky="w", pady=8)
    _hint(f, "Usa o Tesseract instalado no computador. As páginas escaneadas ganham uma camada de texto "
             "invisível: dá para buscar (Ctrl+F) e copiar.", 2)
    return lambda: {"language": lang.value(), "skip": skip.get()}


BATCH_OPS = {
    "compress": ("Comprimir", [".pdf"]),
    "metadata": ("Limpar metadados", [".pdf"]),
    "pdfa": ("PDF/A", [".pdf"]),
    "ocr": ("OCR", [".pdf"]),
    "pdf2word": ("PDF para Word", [".pdf"]),
    "word2pdf": ("Word para PDF", [".docx"]),
}


def _opts_batch(f):
    _label(f, "Operação", 0)
    op = _seg(f, 0, {k: v[0] for k, v in BATCH_OPS.items()}, "compress")
    _hint(f, "Escolha uma pasta: o app inclui as subpastas. Arquivos que não servem para a operação são "
             "pulados. Com outro destino, a estrutura de pastas é recriada lá.", 1)
    return lambda: {"op": op.value()}


def _run_sign(src, folder, o):
    out = core.sign_pdf(src, _out(src, folder, "_assinado.pdf"), o["pfx"], o["password"],
                        o["reason"], o["location"], o["visible"])
    return [out], None


def _run_ocr(src, folder, o):
    out = _out(src, folder, "_ocr.pdf")
    n = core.ocr_pdf(src, out, language=o["language"], skip_text_pages=o["skip"])
    return [out], f"{n} página(s) reconhecida(s)" if n else "já tinha texto em todas as páginas"


def _run_compare(files, folder, o):
    if len(files) != 2:
        raise ValueError("Coloque exatamente 2 PDFs: o original em 1º e a nova versão em 2º.")
    out = unique_path(folder, f"Comparacao_{Path(files[0]).stem}_x_{Path(files[1]).stem}.pdf")
    r = core.compare_pdfs(files[0], files[1], out)
    if not r["removed"] and not r["added"]:
        return [out], "nenhuma diferença no texto"
    return [out], f"{r['removed']} palavra(s) saíram, {r['added']} entraram"


def _run_tables(src, folder, o):
    out = _out(src, folder, "_tabelas.xlsx")
    n = core.extract_tables(src, out)
    return [out], f"{n} tabela(s)"


def _run_batch(src, folder, o):
    label, exts = BATCH_OPS[o["op"]]
    if Path(src).suffix.lower() not in exts:
        raise Skipped(f"{label} não se aplica a {Path(src).suffix}")
    files = o.get("_files") or [src]
    if o.get("_dest"):
        root = os.path.commonpath([str(Path(x).parent) for x in files])
        folder = str(Path(o["_dest"]) / Path(src).parent.relative_to(root))
        os.makedirs(folder, exist_ok=True)
    defaults = {"compress": {"level": "medium"}, "ocr": {"language": "por", "skip": True}}
    return BY_ID[o["op"]].run(src, folder, defaults.get(o["op"], {}))


# ── execução ──

def _run_compress(src, folder, o):
    out = core.compress_pdf(src, _out(src, folder, "_comprimido.pdf"), o["level"])
    before, after = os.path.getsize(src), os.path.getsize(out)
    pct = (1 - after / before) * 100 if before else 0
    return [out], f"{human_size(before)} → {human_size(after)} ({pct:.0f}% menor)" if pct > 0 else "já estava otimizado"


def _run_pdf2img(src, folder, o):
    target = unique_path(folder, Path(src).stem + "_imagens")
    files = core.pdf_to_images(src, target, dpi=o["dpi"], fmt=o["fmt"])
    return [target], f"{len(files)} imagens"


def _run_redact(src, folder, o):
    out = _out(src, folder, "_oculto.pdf")
    n = core.redact_pdf(src, out, o["kinds"], o["terms"])
    return [out], f"{n} trecho(s) ocultado(s)" if n else "nada encontrado; arquivo salvo sem tarjas"


TOOLS: list[Tool] = [
    Tool("word2pdf", "Converter", "Word para PDF", "Converta documentos .docx em PDF.", [".docx"],
         "Converter {n} para PDF",
         lambda s, d, o: ([core.convert_docx_to_pdf(s, _out(s, d, ".pdf"))], None),
         keywords="docx word converter", notes=["Precisa do Microsoft Word instalado."]),
    Tool("pdf2word", "Converter", "PDF para Word", "Transforme PDFs em documentos .docx editáveis.", [".pdf"],
         "Converter {n} para Word",
         lambda s, d, o: ([core.convert_pdf_to_docx(s, _out(s, d, ".docx"))], None),
         keywords="docx word editar"),
    Tool("img2pdf", "Converter", "Imagens para PDF", "Junte fotos e digitalizações em um único PDF.",
         list(IMAGE_EXTS), "Criar PDF com {n} imagens", short="Imagens para PDF",
         run=lambda fs, d, o: ([core.images_to_pdf(fs, unique_path(d, _final_name(o, "Imagens")))], None),
         mode="all", ordering=True, is_new=True, keywords="foto jpg png scan digitalizar",
         options=_name_option("Imagens")),
    Tool("pdf2img", "Converter", "PDF para imagens", "Salve cada página como PNG ou JPG.", [".pdf"],
         "Exportar {n} como imagens", _run_pdf2img, is_new=True, keywords="png jpg foto exportar",
         options=_opts_pdf2img),

    Tool("tables", "Converter", "Tabelas para Excel", "Copie as tabelas do PDF para uma planilha .xlsx.",
         [".pdf"], "Extrair tabelas de {n}", _run_tables, is_new=True, keywords="xlsx planilha excel tabela"),
    Tool("pdfa", "Converter", "PDF/A para arquivo", "Converta para PDF/A-2b, o formato de arquivamento de longo prazo.",
         [".pdf"], "Converter {n} para PDF/A",
         lambda s, d, o: ([core.convert_to_pdfa(s, _out(s, d, "_pdfa.pdf"))], None),
         short="PDF/A", is_new=True, keywords="arquivamento arquivo longo prazo iso",
         notes=["Precisa do Ghostscript instalado."]),
    Tool("ocr", "Converter", "OCR: texto pesquisável", "Reconheça o texto de PDFs escaneados.", [".pdf"],
         "Reconhecer texto em {n}", _run_ocr, short="OCR", is_new=True,
         keywords="escaneado scan reconhecer texto pesquisar", options=_opts_ocr,
         notes=["Precisa do Tesseract instalado."]),

    Tool("merge", "Organizar", "Juntar PDFs", "Una vários PDFs. A ordem da fila é a ordem do arquivo final.",
         [".pdf"], "Juntar {n} arquivos",
         lambda fs, d, o: ([core.merge_pdfs(fs, unique_path(d, _final_name(o, "Juntado")))], None),
         mode="all", ordering=True, keywords="mesclar unir combinar", options=_name_option("Juntado")),
    Tool("split", "Organizar", "Extrair páginas", "Crie um PDF só com as páginas que você escolher.", [".pdf"],
         "Extrair de {n}",
         lambda s, d, o: ([core.split_pdf(s, _out(s, d, "_paginas.pdf"), o["ranges"])], None),
         keywords="dividir separar cortar", options=_opts_split),
    Tool("pages", "Organizar", "Girar e excluir páginas", "Corrija páginas de lado ou remova as que sobram.",
         [".pdf"], "Aplicar em {n}", short="Girar e excluir",
         run=lambda s, d, o: ([core.edit_pages(s, _out(s, d, "_editado.pdf"), o["rotate"], o["angle"], o["delete"])], None),
         is_new=True, keywords="rotacionar virar remover apagar", options=_opts_pages),
    Tool("compress", "Organizar", "Comprimir PDF", "Diminua o tamanho mantendo a leitura confortável.", [".pdf"],
         "Comprimir {n}", _run_compress, keywords="reduzir tamanho email", options=_opts_compress),

    Tool("compare", "Organizar", "Comparar PDFs",
         "Veja o que mudou entre duas versões. Coloque o original em 1º e a nova versão em 2º.", [".pdf"],
         "Comparar", _run_compare, mode="all", ordering=True, is_new=True, badges=["Original", "Nova versão"],
         keywords="diferença versão mudanças contrato revisão"),
    Tool("batch", "Organizar", "Processar pasta inteira", "Aplique uma operação a todos os arquivos de uma pasta.",
         [".pdf", ".docx"], "Processar {n}", _run_batch, short="Processar pasta", is_new=True,
         folder_first=True, keywords="lote pasta vários todos em massa", options=_opts_batch),

    Tool("sign", "Proteger", "Assinar digitalmente",
         "Assine com seu certificado A1 (ICP-Brasil), sem sair do computador.", [".pdf"],
         "Assinar {n}", _run_sign, short="Assinar (A1)", is_new=True,
         keywords="assinatura certificado icp brasil pfx a1 digital", options=_opts_sign),
    Tool("protect", "Proteger", "Proteger com senha", "Exija senha para abrir o PDF.", [".pdf"],
         "Proteger {n}",
         lambda s, d, o: ([core.encrypt_pdf(s, _out(s, d, "_protegido.pdf"), o["password"])], None),
         keywords="senha criptografar aes", options=_opts_protect),
    Tool("redact", "Proteger", "Ocultar dados (LGPD)",
         "Apague CPF, CNPJ, e-mails, telefones e nomes antes de compartilhar.", [".pdf"],
         "Ocultar dados em {n}", _run_redact, short="Ocultar dados", is_new=True, keywords="lgpd tarja cpf anonimizar redigir",
         options=_opts_redact),
    Tool("metadata", "Proteger", "Limpar metadados",
         "Remova autor, programa, datas, anexos e scripts escondidos no arquivo.", [".pdf"],
         "Limpar {n}", short="Limpar metadados",
         run=lambda s, d, o: ([core.strip_metadata(s, _out(s, d, "_limpo.pdf"))], None),
         is_new=True, keywords="privacidade autor propriedades"),

    Tool("watermark", "Personalizar", "Marca d'água", "Carimbe texto ou logotipo em todas as páginas.", [".pdf"],
         "Aplicar em {n}",
         lambda s, d, o: ([core.add_watermark(s, _out(s, d, "_marca.pdf"), **o)], None),
         keywords="carimbo logo confidencial", options=_opts_watermark),
    Tool("number", "Personalizar", "Numerar páginas", "Adicione números no cabeçalho ou rodapé.", [".pdf"],
         "Numerar {n}",
         lambda s, d, o: ([core.add_page_numbers(s, _out(s, d, "_numerado.pdf"), **o)], None),
         keywords="paginação números rodapé", options=_opts_number),
]

GROUPS = ["Converter", "Organizar", "Proteger", "Personalizar"]
BY_ID = {x.id: x for x in TOOLS}
