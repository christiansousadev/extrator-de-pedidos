import hashlib
import json
from pathlib import Path
from io import BytesIO

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from .banco import banco
from .leitura import imagem_pagina, ler_paginas
from .pedidos import interpretar

app = FastAPI(title="Conferência de pedidos")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def obter(chave):
    with banco() as db:
        row = db.execute("SELECT id, extraido, estado FROM pedido WHERE id=?", (chave,)).fetchone()
        if row is None:
            raise HTTPException(404, "Pedido ausente.")
        hist = db.execute("SELECT anterior, novo, motivo, instante FROM revisao WHERE pedido_id=?", (chave,)).fetchall()
    return {"id": chave, "estado": row["estado"], **json.loads(row["extraido"]),
            "revisoes": [dict(item) for item in hist]}


@app.get("/saude")
def saude():
    return {"ok": True}


@app.get("/")
def inicio(request: Request):
    with banco() as db:
        pedidos = db.execute("SELECT id, json_extract(extraido,'$.numero') AS numero, estado FROM pedido ORDER BY rowid DESC").fetchall()
    return templates.TemplateResponse(request=request, name="tela.html", context={"pedidos": pedidos})


@app.post("/pedidos")
async def enviar(arquivo: UploadFile = File(...), interface: bool = False):
    dados = await arquivo.read(8_000_001)
    if len(dados) > 8_000_000:
        raise HTTPException(413, "O limite é 8 MB.")
    chave = hashlib.sha256(dados).hexdigest()
    with banco() as db:
        existe = db.execute("SELECT id FROM pedido WHERE id=?", (chave,)).fetchone()
    if not existe:
        try:
            paginas = await run_in_threadpool(ler_paginas, dados)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        resultado = interpretar(paginas)
        estado = "revisao" if resultado["avisos"] else "validado"
        with banco() as db:
            db.execute("INSERT OR IGNORE INTO pedido VALUES (?,?,?,?)",
                       (chave, dados, json.dumps(resultado, ensure_ascii=False), estado))
    return RedirectResponse(f"/ver/{chave}", 303) if interface else obter(chave)


@app.get("/pedidos/{chave}")
def pedido(chave: str):
    return obter(chave)


@app.get("/ver/{chave}")
def detalhe(request: Request, chave: str):
    return templates.TemplateResponse(request=request, name="tela.html", context={"p": obter(chave)})


@app.get("/originais/{chave}")
def original(chave: str):
    with banco() as db:
        row = db.execute("SELECT pdf FROM pedido WHERE id=?", (chave,)).fetchone()
    if row is None:
        raise HTTPException(404)
    return Response(row["pdf"], media_type="application/pdf", headers={"Content-Disposition": "inline"})


@app.get("/originais/{chave}/paginas/{numero}")
def pagina(chave: str, numero: int):
    with banco() as db:
        row = db.execute("SELECT pdf FROM pedido WHERE id=?", (chave,)).fetchone()
    if row is None:
        raise HTTPException(404)
    try:
        with imagem_pagina(row["pdf"], numero) as imagem:
            buffer = BytesIO()
            imagem.save(buffer, "PNG")
    except ValueError as exc:
        raise HTTPException(404, "Página ausente.") from exc
    return Response(buffer.getvalue(), media_type="image/png")


@app.post("/pedidos/{chave}/revisoes")
def revisar(chave: str, total_centavos: int = Form(ge=0), motivo: str = Form(min_length=3, max_length=500)):
    if len(motivo.strip()) < 3:
        raise HTTPException(422, "Descreva a decisão.")
    with banco() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT estado,extraido FROM pedido WHERE id=?", (chave,)).fetchone()
        if not row:
            raise HTTPException(404)
        if row["estado"] != "revisao":
            raise HTTPException(409, "O pedido já teve sua conferência concluída.")
        anterior = json.loads(row["extraido"])["declarado"]
        db.execute("INSERT INTO revisao(pedido_id,anterior,novo,motivo) VALUES(?,?,?,?)",
                   (chave, anterior, total_centavos, motivo.strip()))
        db.execute("UPDATE pedido SET estado='revisado' WHERE id=?", (chave,))
    return RedirectResponse(f"/ver/{chave}", 303)
