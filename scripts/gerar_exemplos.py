"""Gera documentos inteiramente fictícios sem ler arquivos de empresas."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

PASTA = Path(__file__).resolve().parents[1] / "dados" / "exemplo"
CASOS = [
    ("pedido-001.pdf", "PC-001", ["Item: Caixas 3 x 12,50", "Item: Pastas 2 x 5,00"], "47,50"),
    ("pedido-002-scan.pdf", "PC-002", ["Item: Cadernos 4 x 8,25"], "33,00"),
    ("pedido-003-divergente.pdf", "PC-003", ["Item: Cartuchos 2 x 30,00"], "65,00"),
]


def pdf_texto(destino, linhas):
    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(("BT /F1 17 Tf 50 760 Td 26 TL\n" + "\nT*\n".join(f"({s}) Tj" for s in linhas) + "\nET").encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(destino)


def gerar():
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome, numero, itens, total in CASOS:
        linhas = [f"Pedido: {numero}", "Fornecedor: Papelaria Exemplo", *itens, f"Total: {total}"]
        if "scan" in nome:
            imagem = Image.new("RGB", (1200, 740), "white")
            try:
                fonte = ImageFont.truetype("DejaVuSans.ttf", 39)
            except OSError:
                fonte = ImageFont.truetype("arial.ttf", 39)
            draw = ImageDraw.Draw(imagem)
            for index, linha in enumerate(linhas):
                draw.text((60, 55 + index * 85), linha, font=fonte, fill="black")
            imagem.save(PASTA / nome, "PDF", resolution=145.0)
        else:
            pdf_texto(PASTA / nome, linhas)


if __name__ == "__main__":
    gerar()
