# Extrator de pedidos de compra

Envie um pedido e compare os valores reconhecidos com o PDF, página a página. O leitor tenta extrair o texto primeiro. Uma página sem texto suficiente passa por OCR em português. A interface deixa a decisão de aceitar uma divergência com o revisor e conserva o valor do original.

## Executar localmente

Requer Docker com Compose v2. O primeiro build baixa dependências e o idioma do Tesseract. Na pasta do projeto:

~~~powershell
docker compose up -d --build --wait
docker compose exec -T app python -m pytest -q
~~~

Abra **http://localhost:8116** e envie um dos três PDFs em `dados/exemplo/`. Há uma API interativa em `/docs`. Para enviar o pedido divergente pelo terminal:

~~~powershell
curl.exe -sS -F "arquivo=@dados/exemplo/pedido-003-divergente.pdf" http://localhost:8116/pedidos
~~~

| Pedido | Método | Declarado | Soma dos itens | Estado inicial |
|---|---|---:|---:|---|
| PC-001 | Texto | 47,50 | 47,50 | Validado |
| PC-002 | OCR | 33,00 | 33,00 | Validado |
| PC-003 | Texto | 65,00 | 60,00 | Revisão |

Abra PC-003 na interface, informe **6000 centavos** e o motivo. O histórico conserva 6500 e a decisão de 6000. O hash do PDF identifica reenvios. A transação SQLite impede duas decisões finais concorrentes. Os PDFs, extrações e revisões ficam no volume local `pedidos`. Use `docker compose down` para encerrar.

![Conferência de PC-003 com a página original e os totais de R$ 65 e R$ 60](docs/revisao.png)

## Estrutura e limites

- `app/leitura.py` seleciona texto/OCR. `app/pedidos.py` valida campos, calcula em centavos e registra trechos por página.
- `app/main.py` disponibiliza envio, consulta, PDF e decisão de revisão. Os testes usam uma pasta temporária.
- `scripts/gerar_exemplos.py` recria os PDFs fictícios com Pillow e pypdf. Os três prontos e seu gabarito estão no repositório.
- O leitor reconhece o layout demonstrado de pedido, fornecedor, linhas de item e total. Os limites locais são dez páginas e 8 MB por documento. A aplicação de demonstração é individual, sem login, e escuta apenas no loopback do host por padrão.
