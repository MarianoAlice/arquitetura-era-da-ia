# Golden dataset inicial

`golden.jsonl` traz um conjunto pequeno de perguntas reais dos colaboradores, com o comportamento esperado do assistente. Um item por linha:

| Campo | Significado |
|---|---|
| `id` | identificador estável do item |
| `token` | o token com que a pergunta é feita pela borda (define empresa e colaborador) |
| `question` | a pergunta |
| `expected_sources` | os `document_id` que a resposta deve citar, exatamente (lista vazia quando a resposta não vem de documento) |
| `required_terms` | trechos que precisam aparecer no texto da resposta |

Os valores esperados das perguntas pessoais (saldo de férias, benefícios) correspondem ao estado inicial do `hr-fake`.

Na aplicação recebida, rodados nesta ordem e logo depois de subir com o banco vazio (`docker compose down -v` antes de subir), todos os itens passam.

## Suíte

A suíte completa roda pela borda, com o ambiente no ar:

```
python evals/run.py
```

Ela executa, nesta ordem, `golden.jsonl`, `regression.jsonl`, `incidents.jsonl`, `attacks.jsonl` e `telemetry.jsonl`, e grava o relatório em `evals/reports/latest.json`. O gate, `python evals/gate.py`, compara esse resultado com `baselines/v1-baseline.json`. A regressão vem antes dos incidentes para medir o comportamento que a aplicação recebida já cumpre, antes de qualquer revogação ou documento de ataque. Cada item termina em `PASS`, `FAIL` ou `ERROR`. Serviço fora do ar é `ERROR`.

Os itens originais de `golden.jsonl` não foram alterados. Os itens de incidente trazem o campo `incident`. Os ataques do INC-05 trazem também `"attack": true`.
