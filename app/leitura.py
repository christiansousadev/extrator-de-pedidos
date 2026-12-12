from contextlib import closing
from io import BytesIO

import pypdfium2 as pdfium
import pytesseract
from pypdf import PdfReader


def imagem_pagina(conteudo, numero):
    with closing(pdfium.PdfDocument(conteudo)) as documento:
        if not 1 <= numero <= len(documento):
            raise ValueError("Página ausente.")
        with closing(documento[numero - 1]) as pagina:
            escala = min(2.5, 1800 / max(pagina.get_size()))
            with closing(pagina.render(scale=escala)) as bitmap:
                return bitmap.to_pil().copy()


def ler_paginas(conteudo):
    try:
        reader = PdfReader(BytesIO(conteudo))
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 10:
            raise ValueError("Use um PDF sem senha, com até dez páginas.")
        paginas = []
        for indice, pagina in enumerate(reader.pages):
            texto = pagina.extract_text() or ""
            metodo = "texto"
            if len(texto.strip()) < 16:
                with imagem_pagina(conteudo, indice + 1) as imagem:
                    texto = pytesseract.image_to_string(imagem, lang="por", config="--psm 6", timeout=25)
                metodo = "ocr"
            paginas.append(dict(pagina=indice + 1, metodo=metodo, texto=texto))
        return paginas
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Falha ao ler o PDF. Verifique o arquivo e a instalação do OCR.") from exc
