import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.pedidos import interpretar

PASTA = Path(__file__).resolve().parents[1] / "dados/exemplo"


def test_documentos_e_revisao(tmp_path, monkeypatch):
    monkeypatch.setenv("PASTA_PEDIDOS", str(tmp_path))
    cliente = TestClient(app)
    esperados = json.loads((PASTA / "esperados.json").read_text())
    for pdf in sorted(PASTA.glob("*.pdf")):
        arquivo = {"arquivo": (pdf.name, pdf.read_bytes(), "application/pdf")}
        resposta = cliente.post("/pedidos", files=arquivo)
        assert resposta.status_code == 200, resposta.text
        dados = resposta.json()
        meta = esperados.pop(dados["numero"])
        assert dados["paginas"][0]["metodo"] == meta.pop("metodo")
        assert all(dados[k] == v for k, v in meta.items()), dados
        assert cliente.post("/pedidos", files=arquivo).json()["id"] == dados["id"]
        if dados["estado"] == "revisao":
            url = "/pedidos/" + dados["id"]
            assert cliente.post(url + "/revisoes", data={"total_centavos": 6000, "motivo": "Conferido pelos itens"}).status_code == 200
            final = cliente.get(url).json()
            assert final["declarado"] == 6500 and final["revisoes"][0]["novo"] == 6000
            assert cliente.post(url + "/revisoes", data={"total_centavos": 6000, "motivo": "Repetir"}).status_code == 409
    assert not esperados
    assert cliente.get("/").status_code == 200
    assert cliente.post("/pedidos", files={"arquivo": ("ruim.pdf", b"arquivo invalido")}).status_code == 422


def test_preco_ausente():
    assert interpretar([{"pagina": 1, "texto": "Item: Papel 3 x " }])["avisos"]
