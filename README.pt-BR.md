# Extração e revisão de pedidos de compra

[![Read in English](docs/readme-en.svg)](README.md)

Um PDF informa R$ 65, mas a soma dos itens é R$ 60. Este aplicativo local em FastAPI mostra as páginas originais ao lado dos campos extraídos para que o revisor investigue a divergência e registre a decisão sem perder o valor original.

![Revisão do PC-003 com o PDF original, R$ 65 declarados e R$ 60 calculados](docs/revisao.png)

*O campo de revisão recebe centavos inteiros. Para PC-003, o valor de R$ 60 é preenchido como 6000.*

## Iniciar e testar

Use Docker com Compose v2. Rode os comandos no PowerShell na raiz do repositório. A primeira construção instala o Tesseract e o pacote de idioma português.

~~~powershell
docker compose up -d --build --wait
docker compose exec -T app python -m pytest -q
~~~

Abra a [tela de conferência](http://localhost:8116) ou a [API interativa](http://localhost:8116/docs). A interface e os documentos estão em português. Por padrão, o serviço escuta apenas no endereço local do computador.

## Conferir os pedidos de exemplo

Selecione um PDF e clique em **Conferir pedido**. Cada link a seguir abre o documento usado nos testes.

| Pedido | Método de leitura | Declarado | Soma dos itens | Estado inicial |
|---|---|---:|---:|---|
| [PC-001](dados/exemplo/pedido-001.pdf) | Texto embutido | R$ 47,50 | R$ 47,50 | `validado` |
| [PC-002](dados/exemplo/pedido-002-scan.pdf) | OCR | R$ 33,00 | R$ 33,00 | `validado` |
| [PC-003](dados/exemplo/pedido-003-divergente.pdf) | Texto embutido | R$ 65,00 | R$ 60,00 | `revisao` |

Abra PC-003, informe `6000` em **Total aceito, em centavos**, explique a decisão em **Justificativa** e clique em **Registrar revisão**. O estado muda para `revisado`. O histórico registra 6500 e 6000. Reenviar o mesmo conteúdo recupera o registro existente pelo SHA-256.

## Consultar a API

~~~powershell
curl.exe -sS -F "arquivo=@dados/exemplo/pedido-003-divergente.pdf" http://localhost:8116/pedidos
~~~

Use o `id` retornado em `GET /pedidos/{chave}` para consultar o resultado e em `GET /originais/{chave}` para recuperar o PDF. A decisão é um formulário enviado a `POST /pedidos/{chave}/revisoes` com `total_centavos` e `motivo`. O SQLite serializa a decisão. Uma segunda revisão final recebe HTTP 409.

## Como funciona a extração

- [O leitor de páginas](app/leitura.py) prioriza o texto embutido. Se restarem menos de 16 caracteres após remover espaços nas extremidades, a página passa por OCR em português.
- [O interpretador](app/pedidos.py) registra trechos dos itens e páginas, calcula em centavos inteiros e aponta problemas para revisão. Ele espera o formato dos exemplos. Confira manualmente outros modelos.
- Use PDFs sem senha, com até 10 páginas e 8 MB. Os [testes](tests/test_pedidos.py) usam armazenamento temporário. [O gerador](scripts/gerar_exemplos.py) recria os documentos fictícios.

A demonstração é individual e não tem login. Use apenas dados de teste. `docker compose down` encerra o aplicativo e preserva os PDFs, as extrações e as decisões no volume `pedidos`.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
