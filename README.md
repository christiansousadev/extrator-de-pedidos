# Purchase order extraction and review

[![Ler em português (PT-BR)](docs/readme-pt-br.svg)](README.pt-BR.md)

A PDF says R$65, but its line items add up to R$60. This local FastAPI app displays the original pages next to the extracted fields so a reviewer can investigate the discrepancy and record a decision without losing the original amount.

![PC-003 review with the original PDF, R$65 declared and R$60 calculated](docs/revisao.png)

*The review form expects integer cents. For PC-003, R$60 is entered as 6000.*

## Launch and test

Use Docker with Compose v2. Run the commands in PowerShell at the repository root. The first build installs Tesseract and its Portuguese language data.

~~~powershell
docker compose up -d --build --wait
docker compose exec -T app python -m pytest -q
~~~

Open the [review screen](http://localhost:8116) or [interactive API](http://localhost:8116/docs). The UI and sample documents are in Portuguese. The service binds to the host loopback address by default.

## Review the sample orders

Choose a PDF and click **Conferir pedido**. Each link below opens the actual fixture.

| Order | Extraction method | Declared | Item sum | Initial state |
|---|---|---:|---:|---|
| [PC-001](dados/exemplo/pedido-001.pdf) | Embedded text | R$47.50 | R$47.50 | `validado` |
| [PC-002](dados/exemplo/pedido-002-scan.pdf) | OCR | R$33.00 | R$33.00 | `validado` |
| [PC-003](dados/exemplo/pedido-003-divergente.pdf) | Embedded text | R$65.00 | R$60.00 | `revisao` |

Open PC-003, enter `6000` in **Total aceito, em centavos**, add a reason under **Justificativa**, then click **Registrar revisão**. The state changes to `revisado`. The history records both 6500 and 6000. Uploading the same bytes again retrieves the existing record by SHA-256.

## Inspect the API

~~~powershell
curl.exe -sS -F "arquivo=@dados/exemplo/pedido-003-divergente.pdf" http://localhost:8116/pedidos
~~~

Use the returned `id` in `GET /pedidos/{chave}` to check the result and `GET /originais/{chave}` to retrieve the PDF. A decision is a form submission to `POST /pedidos/{chave}/revisoes` with `total_centavos` and `motivo`. SQLite serializes the decision. A second final review returns HTTP 409.

## How extraction works

- [The page reader](app/leitura.py) uses embedded text first. If fewer than 16 characters remain after trimming whitespace, the reader runs Portuguese OCR on that page.
- [The parser](app/pedidos.py) records item snippets and page numbers, calculates integer cents and flags issues for review. It expects the sample layout. Check unfamiliar templates manually.
- Use unencrypted PDFs up to 10 pages and 8 MB. The [tests](tests/test_pedidos.py) use temporary storage. [The generator](scripts/gerar_exemplos.py) rebuilds the fictional documents.

This single-user demo has no login. Use test data only. `docker compose down` stops the app and preserves PDFs, extracted fields and decisions in the `pedidos` volume.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
