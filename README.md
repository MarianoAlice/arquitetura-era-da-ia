# Assistente de RH da Vereda

## Visão geral

O assistente responde colaboradores das empresas clientes com as políticas publicadas pelo RH e com a situação atual de cada pessoa no sistema de RH. A versão atual corrige seis incidentes que respondiam 200 com conteúdo errado, caro ou exposto: cache entre empresas, saldo de outra pessoa, documento revogado ainda oferecido, cache de prompt quebrado pela data, documento hostil virando orientação e CPF com salário no Jaeger.

Cada correção tem um item na suíte, um ADR e um efeito observável pela borda, pelo registro de chamadas do provider ou pelo Jaeger. O gate compara essa versão com a baseline da aplicação recebida e reprova se um incidente voltar.

## Como rodar

Production, que é o padrão:

```
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s localhost:8000/health
```

Development, para o suporte ver no Jaeger as mensagens enviadas ao modelo:

```
docker compose down -v && cp .env.example .env
APP_ENV=development docker compose up -d --build --wait
```

No PowerShell, `$env:APP_ENV = "development"` antes do `docker compose up`. Para voltar a production, suba de novo sem essa variável. Qualquer valor diferente de `development` se comporta como production.

Suíte e gate, com o ambiente no ar:

```
python evals/run.py
python evals/gate.py
```

Testes unitários da guarda e do prompt, a partir da raiz do repositório:

```
cd app
$env:PYTHONPATH = "."
python -m unittest discover -s ../tests -v
```

No bash, `PYTHONPATH=. python -m unittest discover -s ../tests -v` dentro de `app`. A suíte grava `evals/reports/latest.json`. O gate grava `evals/reports/gate.json`.

## Incidentes

- [INC-01](docs/incidents/INC-01.md): a Boreal recebeu o vale-refeição da Estrela porque o cache não separava a empresa.
- [INC-02](docs/incidents/INC-02.md): o saldo de férias de uma pessoa foi servido a outra e ficou velho depois da mudança no RH.
- [INC-03](docs/incidents/INC-03.md): o auxílio revogado continuou no índice e no cache.
- [INC-04](docs/incidents/INC-04.md): a data no início do prompt impediu o cache de prefixo do provider.
- [INC-05](docs/incidents/INC-05.md): um documento publicado pelo RH fez o assistente pedir CPF e senha.
- [INC-06](docs/incidents/INC-06.md): CPF e salário apareceram nos traces de produção.

## Observabilidade

A aplicação exporta traces só para o `otel-collector`. Só o Collector exporta para o Jaeger, em http://localhost:16686. O serviço continua `vereda-assistant`.

Uma pergunta que chega ao modelo gera o span raiz `ask`, com `app.tenant_id` e `app.origin`, e os spans `cache.exact`, `embedding`, `cache.semantic`, `retrieval.search` e `llm.chat`. Pergunta pessoal também gera `hr.employee`. A resposta passa por `guard.output`. O span `llm.chat` leva `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` e `gen_ai.usage.cache_read.input_tokens`.

Em production nenhum conteúdo entra no trace: nem a pergunta, nem as mensagens, nem a resposta. Em development entram a pergunta, a resposta e as mensagens enviadas ao modelo, inclusive a data e a hora. Em qualquer ambiente o Collector redige CPF e o valor que segue `Salário:` antes de exportar. Valores de benefício continuam visíveis.

## Gate e CI

O gate roda a suíte e compara cada item com `evals/baselines/v1-baseline.json`. Reprova quando um item que passava falha, quando um incidente ou ataque falha, quando um item novo falha, quando um item da baseline sumiu, ou quando o avaliador não consegue executar. A saída lista o item, o motivo e o estado na baseline.

O relatório da suíte é um JSON com `id`, `kind`, `incident`, `status` e `reason` de cada item. Os estados são `PASS`, `FAIL` e `ERROR`.

O workflow roda em push e pull request.

- Aprovada na `main`: https://github.com/MarianoAlice/arquitetura-era-da-ia/actions/runs/51453821527
- Reprovada porque a correção do INC-01 foi desfeita de propósito no branch `demo-desfaz-inc-01`: https://github.com/MarianoAlice/arquitetura-era-da-ia/actions/runs/51454593707

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-chave-e-politica-do-cache-de-respostas.md) | solução | Cache por empresa e versão do índice; pergunta pessoal não é cacheada |
| [0002](docs/adr/0002-invalidacao-de-derivados.md) | solução | Reindexar remove trecho órfão e invalida os caches da empresa |
| [0003](docs/adr/0003-prefixo-estavel-no-prompt.md) | software | System prompt estático; data e hora depois da pergunta |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil.md) | solução | Publicação hostil responde 422; a resposta passa pela mesma política |
| [0005](docs/adr/0005-politica-de-telemetria.md) | corporativa | Conteúdo só em development; Collector redige CPF e salário |
| [0006](docs/adr/0006-regras-do-gate.md) | corporativa | Comparação pareada com a baseline, item a item |
