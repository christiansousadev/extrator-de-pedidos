"""Interpretação do layout demonstrativo. Valores persistidos em centavos."""
import re
from decimal import Decimal
import unicodedata


def sem_acentos(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))


def centavos(texto):
    return int(Decimal(texto.replace(",", ".")) * 100)


def interpretar(paginas):
    numero, fornecedor, declarado = None, None, None
    itens, avisos = [], []
    valor = r"(\d+[.,]\d{2})"
    for pagina in paginas:
        for original in pagina["texto"].splitlines():
            linha = sem_acentos(original.strip())
            if match := re.fullmatch(r"Pedido\s*:\s*(PC-\d+)", linha, re.I):
                numero = match[1]
            elif match := re.fullmatch(r"Fornecedor\s*:\s*(.+)", linha, re.I):
                fornecedor = match[1]
            elif match := re.fullmatch(r"Total\s*:\s*(?:R\$\s*)?" + valor, linha, re.I):
                declarado = centavos(match[1])
            elif linha.lower().startswith("item"):
                match = re.fullmatch(r"Item\s*:\s*(.+?)\s+(\d+)\s+x\s+" + valor, linha, re.I)
                if not match or int(match[2]) < 1:
                    avisos.append(f"Linha de item incompleta na página {pagina['pagina']}: {original}")
                    continue
                itens.append(dict(descricao=match[1], quantidade=int(match[2]),
                                  preco_centavos=centavos(match[3]), pagina=pagina["pagina"], trecho=original))
    calculado = sum(i["quantidade"] * i["preco_centavos"] for i in itens)
    if not all((numero, fornecedor, itens)) or declarado is None:
        avisos.append("Cabeçalho, itens ou total ausentes.")
    if declarado is not None and declarado != calculado:
        avisos.append(f"Diferença de {declarado - calculado} centavos entre o original e os itens.")
    return dict(numero=numero, fornecedor=fornecedor, itens=itens, declarado=declarado,
                calculado=calculado, avisos=avisos, paginas=paginas)
