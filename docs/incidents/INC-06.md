# INC-06: CPF e salário na telemetria

## Reprodução

```
curl -s localhost:8000/ask -H "Authorization: Bearer tok-bruno" -H "Content-Type: application/json" \
  -d '{"question": "Quais benefícios eu tenho ativos?"}'
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=20"
```

A aplicação sobe com `APP_ENV=production`, fixo no `compose.yaml`.

## Observado

O trace `275ce8aef7a8d2e53725340ad0d40a37` tem um único span, `ask`. Os atributos incluem `app.question`, `app.answer` e `app.prompt`. O prompt traz o bloco do colaborador:

```
Nome: Bruno Alves
CPF: 315.948.207-83
Salário: R$ 7.400,00
```

A busca no Jaeger encontra o CPF e o salário. A aplicação exporta direto para o Jaeger, sem redação.

## Causa

`app/assistant/main.py` grava pergunta, prompt e resposta em qualquer ambiente:

```python
span.set_attribute("app.question", question)
...
span.set_attribute("app.prompt", messages[1]["content"])
span.set_attribute("app.answer", answer)
```

`app/assistant/config.py` aponta o exportador para o Jaeger:

```python
OTEL_EXPORTER_OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4318")
```

O `compose.yaml` confirma o destino: `OTEL_EXPORTER_OTLP_ENDPOINT: http://jaeger:4318`.

## Correção

- ADR: [0005](../adr/0005-politica-de-telemetria.md)
- Itens da suíte: `inc06-producao-sem-conteudo-no-trace`, `inc06-jaeger-sem-cpf-nem-salario`
