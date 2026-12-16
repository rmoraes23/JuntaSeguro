"""Assinatura digital com certificado A1 (.pfx/.p12), como os da ICP-Brasil.

Usa o pyHanko e gera assinatura PAdES (SHA-256), feita toda no computador.
Sem internet não há carimbo de tempo: a data da assinatura é a do relógio local.
"""

from pyhanko import stamp
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign import fields, signers


def load_certificate(pfx_path: str, password: str) -> signers.SimpleSigner:
    """Abre o .pfx. Lança ValueError com mensagem clara se a senha ou o arquivo não servirem."""
    try:
        signer = signers.SimpleSigner.load_pkcs12(pfx_file=pfx_path, passphrase=password.encode() or None)
    except Exception as e:  # pyHanko/cryptography lançam tipos variados
        raise ValueError("Não foi possível abrir o certificado. Confira o arquivo e a senha.") from e
    if signer is None:
        raise ValueError("Não foi possível abrir o certificado. Confira o arquivo e a senha.")
    return signer


def certificate_owner(signer: signers.SimpleSigner) -> str:
    return signer.signing_cert.subject.native.get("common_name", "Titular do certificado")


def sign_pdf(
    input_path: str, output_path: str, pfx_path: str, password: str,
    reason: str = "", location: str = "", visible: bool = True,
) -> str:
    """Assina o PDF. Com visible=True desenha um selo no canto inferior da última página."""
    signer = load_certificate(pfx_path, password)
    with open(input_path, "rb") as inf:
        reader = PdfFileReader(inf)
        if reader.encrypted:
            raise ValueError("Remova a senha do PDF antes de assinar.")
        existing = {name for name, *_ in fields.enumerate_sig_fields(reader)}
        n = 1
        while f"Assinatura{n}" in existing:
            n += 1
        field_name = f"Assinatura{n}"

        writer = IncrementalPdfFileWriter(inf)
        spec = None
        if visible:
            last = int(reader.root["/Pages"]["/Count"]) - 1
            box_w, box_h, margin = 230, 58, 28
            offset = (n - 1) * (box_w + 10)
            spec = fields.SigFieldSpec(
                field_name, on_page=last,
                box=(margin + offset, margin, margin + offset + box_w, margin + box_h))
        meta = signers.PdfSignatureMetadata(
            field_name=field_name, md_algorithm="sha256",
            subfilter=fields.SigSeedSubFilter.PADES,
            reason=reason or None, location=location or None,
        )
        style = stamp.TextStampStyle(
            stamp_text="Assinado digitalmente por\n%(signer)s\n%(ts)s",
            timestamp_format="%d/%m/%Y %H:%M",
            border_width=1,
        )
        pdf_signer = signers.PdfSigner(meta, signer=signer, stamp_style=style, new_field_spec=spec)
        with open(output_path, "wb") as outf:
            pdf_signer.sign_pdf(writer, output=outf)
    return output_path
