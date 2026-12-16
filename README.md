# 🔒 JuntaSeguro

*Antigo SecureDoc Converter.*

<div align="center">

# 🛡️ Secure Batch Document Converter (Offline)

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)

</div>

🇺🇸 [English Version](#english) | 🇧🇷 [Versão em Português](#português)

## 📌 The Business Problem
The use of free online PDF converters is one of the most common and overlooked **Shadow IT** risks in corporate environments. Employees often upload sensitive contracts, financial reports, and PII-laden documents to unknown third-party servers. This creates severe risks of data exfiltration and non-compliance with global data protection regulations (such as GDPR and LGPD).

## 💡 The Solution
This project provides a **100% local and offline desktop suite** built in Python. It converts and edits Word, PDF and image files directly on the user's machine, so sensitive corporate data never leaves the internal infrastructure.

## 🚀 Key Features & Security Benefits
* **Zero Data Exfiltration:** Operates entirely offline. No APIs, no cloud uploads, and no third-party servers involved.
* **Privacy by Design:** Ensures strict adherence to Data Loss Prevention (DLP) policies by keeping confidential data contained.
* **Batch Processing:** Processes whole folders at once, saving hours of manual work for Legal, HR, and Finance departments.
* **LGPD/GDPR redaction:** Permanently removes CPF, CNPJ, e-mails, phone numbers and custom terms from PDFs before they are shared.
* **Metadata scrubbing:** Strips author, software, dates, attachments and scripts hidden in PDFs.
* **AES-256 encryption:** Password-protects PDFs locally.
* **Full PDF toolkit:** Word ↔ PDF, images ↔ PDF, merge, extract, rotate/delete pages, compress, watermark and page numbers.

## 💼 GRC & Business Value
* **Mitigates Shadow IT:** Provides a safe, highly efficient internal alternative to risky web-based tools.
* **Data Sovereignty:** Maintains complete corporate control over intellectual property and sensitive stakeholder information.
* **Operational Agility:** Proves that security controls can accelerate business processes rather than slowing them down.

## 🛠️ Built With
* Python 3.10+ and CustomTkinter
* `pypdf`, `PyMuPDF`, `reportlab`, `Pillow`
* `pdf2docx`, `docx2pdf`

## ⚙️ How to Use

Download `JuntaSeguro.exe` from [Releases](https://github.com/rmoraes23/SecureDocConverter/releases) and double-click it. To run from source:
```bash
pip install -r requirements.txt
python main.py
```

---

### Versão em Português

**Conversor de documentos 100% offline e seguro.**
*Seus arquivos nunca saem do seu computador.*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)

</div>

---

## 🎯 O Problema

Conversores online de documentos exigem que você **faça upload dos seus arquivos** para servidores desconhecidos. Você nunca tem certeza de:
- **Quem tem acesso** aos seus documentos
- **Se eles são armazenados** ou compartilhados
- **O que acontece** com suas informações pessoais

## ✅ A Solução

**JuntaSeguro** é uma aplicação desktop que converte, organiza, protege e assina documentos PDF e Word de forma 100% local. Nenhum dado sai do seu computador.

---

## ⚡ Funcionalidades

| Grupo | Ferramenta | Descrição |
|---|---|---|
| Converter | **Word para PDF** | `.docx` → `.pdf` (precisa do Microsoft Word) |
| Converter | **PDF para Word** | `.pdf` → `.docx` editável |
| Converter | **Imagens para PDF** *(novo)* | Junte fotos e digitalizações em um PDF, na ordem que quiser |
| Converter | **PDF para imagens** *(novo)* | Cada página vira PNG ou JPG (72, 150 ou 300 dpi) |
| Converter | **Tabelas para Excel** *(novo)* | Copia as tabelas do PDF para um `.xlsx`, uma aba por tabela, com números de verdade |
| Converter | **PDF/A** *(novo)* | Converte para PDF/A-2b, formato de arquivamento de longo prazo (precisa do Ghostscript) |
| Converter | **OCR** *(novo)* | Torna PDFs escaneados pesquisáveis, em português e inglês (precisa do Tesseract) |
| Organizar | **Juntar PDFs** | Una vários PDFs, com miniaturas e reordenação |
| Organizar | **Extrair páginas** | Novo PDF só com as páginas escolhidas (`1-3, 5, 8-10`) |
| Organizar | **Girar e excluir páginas** *(novo)* | Corrija páginas de lado e remova as que sobram |
| Organizar | **Comprimir PDF** | Três níveis; o máximo também reduz a resolução das imagens |
| Organizar | **Comparar PDFs** *(novo)* | Relatório lado a lado com o que saiu (vermelho) e o que entrou (verde) |
| Organizar | **Processar pasta inteira** *(novo)* | Comprimir, limpar metadados, PDF/A, OCR ou converter Word/PDF em todos os arquivos de uma pasta e subpastas |
| Proteger | **Assinar digitalmente** *(novo)* | Assinatura PAdES com certificado A1 (`.pfx`) da ICP-Brasil, com selo visível opcional |
| Proteger | **Proteger com senha** | Criptografia **AES-256** com confirmação de senha |
| Proteger | **Ocultar dados (LGPD)** *(novo)* | Apaga de verdade CPF, CNPJ, e-mail, telefone e termos livres, com tarja preta |
| Proteger | **Limpar metadados** *(novo)* | Remove autor, programa, datas, anexos e scripts escondidos |
| Personalizar | **Marca d'água** | Texto ou imagem, com cor, opacidade e rotação |
| Personalizar | **Numerar páginas** | Cabeçalho ou rodapé, "1" ou "1 de 10", arábico ou romano |

Além disso: arrastar e soltar em qualquer tela, busca de ferramentas com **Ctrl+K**, histórico local, tema claro e escuro lembrados entre sessões, e nenhum arquivo é sobrescrito (o app cria `nome (2).pdf`).

---

## 🖥️ Visual da Aplicação

<div align="center">

| Tema Escuro | Tema Claro |
| :---: | :---: |
| <img src="assets/screenshot_dark.png" width="420" alt="Tema Escuro"> | <img src="assets/screenshot_light.png" width="420" alt="Tema Claro"> |

</div>

---

## 🚀 Como Usar

### 💻 Para Usuários (Download Direto no Windows)
Se você quer apenas usar o programa sem precisar instalar o Python ou configurar códigos:

1. Acesse a seção de [**Releases**](https://github.com/rmoraes23/SecureDocConverter/releases) do repositório.
2. Baixe o arquivo executável mais recente: `JuntaSeguro.exe` (versões até a 3.1 se chamam `SecureDocConverter.exe`).
3. Salve em qualquer pasta do seu computador e dê um **clique duplo** para abrir!

> [!NOTE]
> Três ferramentas usam programas gratuitos que precisam estar instalados no Windows (todos funcionam offline):
> - **Word para PDF:** Microsoft Word.
> - **OCR:** [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki), marcando o idioma Português na instalação.
> - **PDF/A:** [Ghostscript](https://ghostscript.com/releases/gsdnld.html).
>
> O resto funciona sozinho, inclusive PDF para Word e a assinatura com certificado A1.

---

### 🛠️ Para Desenvolvedores (Rodando pelo Código-Fonte)
Se você quer rodar o projeto localmente em ambiente de desenvolvimento:

#### Pré-requisitos
- Python 3.10+ instalado.
- Microsoft Word instalado (necessário para docx2pdf).

#### Passos
```bash
# 1. Clone o repositório
git clone https://github.com/rmoraes23/SecureDocConverter.git
cd SecureDocConverter

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Execute a aplicação
python main.py
```

#### 📦 Criando seu próprio Executável (.exe)
Para compilar o código fonte e gerar seu próprio executável do Windows:
```bash
python build.py
```
O arquivo `.exe` será gerado automaticamente dentro da pasta `dist/`.

---

## 📦 Dependências

| Pacote | Propósito |
|---|---|
| `customtkinter` | Interface moderna com temas |
| `docx2pdf` | Conversão WORD → PDF |
| `pdf2docx` | Conversão PDF → WORD |
| `pypdf` + `cryptography` | Juntar, extrair, girar e criptografar (AES-256) |
| `PyMuPDF` | Comprimir, miniaturas, ocultar dados, metadados e PDF → imagens |
| `reportlab` | Marca d'água e numeração |
| `pyHanko` | Assinatura digital PAdES |
| `openpyxl` | Planilhas Excel |
| `Pillow` | Imagens → PDF e miniaturas |
| `tkinterdnd2` | Arrastar e soltar arquivos |

---

## 🏗️ Arquitetura

```
SecureDocConverter/
├── main.py            # Ponto de entrada
├── core/              # Funções de PDF/Word puras, sem interface (testáveis)
│   ├── convert.py     # Word ↔ PDF, imagens ↔ PDF
│   ├── pages.py       # Intervalos, extrair, girar e excluir páginas
│   ├── pdf_ops.py     # Juntar, comprimir, senha, metadados, marca d'água, numeração
│   ├── redact.py      # Ocultação de dados sensíveis (LGPD)
│   ├── sign.py        # Assinatura digital com certificado A1 (pyHanko)
│   ├── ocr.py         # OCR com Tesseract
│   ├── compare.py     # Comparação de versões
│   ├── pdfa.py        # PDF/A com Ghostscript
│   └── tables.py      # Tabelas para Excel
├── ui/                # Interface customtkinter
│   ├── app.py         # Janela, barra lateral, telas de ferramenta, histórico
│   ├── tools.py       # Catálogo de ferramentas (textos, opções e execução)
│   ├── widgets.py     # Fila de arquivos com miniaturas, botões segmentados
│   ├── theme.py       # Cores, fontes e pasta de dados do usuário
│   └── storage.py     # Histórico (.jsonl) e preferências
├── tests/             # Testes do núcleo (pytest)
└── build.py           # Gera o .exe com PyInstaller
```

- Para criar uma ferramenta nova, escreva a função em `core/` e acrescente um `Tool` em `ui/tools.py`.
- O histórico e as preferências ficam em `%APPDATA%\JuntaSeguro` no Windows (antes ficavam na pasta temporária do `.exe` e se perdiam).
- Rodar os testes: `pip install -r requirements-dev.txt` e depois `pytest`.

---

## 🔐 Privacidade e Segurança

- ✅ **Zero upload** — Nenhum arquivo é enviado para servidores externos
- ✅ **Zero tracking** — Sem telemetria ou coleta de dados
- ✅ **Zero dependência de internet** — Funciona 100% offline
- ✅ **Código aberto** — Você pode auditar cada linha de código

---

## 🛠️ Tecnologias Utilizadas

- **Python 3.10+** — Linguagem principal
- **CustomTkinter** — Framework de UI moderna
- **docx2pdf** — Conversão WORD → PDF via COM automation
- **pdf2docx** — Conversão PDF → WORD com parsing local
- **pypdf / PyMuPDF / reportlab** — Manipulação de PDF
- **Threading** — Processamento assíncrono

---

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

**Raoni Moraes**

- GitHub: [@rmoraes23](https://github.com/rmoraes23)
- LinkedIn: [Raoni Moraes](https://www.linkedin.com/in/raonimoraes1/)

---

<div align="center">

*Desenvolvido com ❤️ por Raoni Moraes*

**⭐ Se este projeto te ajudou, considere dar uma estrela!**

</div>
