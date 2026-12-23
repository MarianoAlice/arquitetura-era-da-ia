# INC-04: o custo com IA mais que triplicou, sem nenhum erro

## Reprodução

```
curl -s -X POST localhost:8090/admin/reset
curl -s localhost:8000/ask -H "Authorization: Bearer tok-daniela" -H "Content-Type: application/json" \
  -d '{"question": "Qual a operadora do plano de saúde?"}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-daniela" -H "Content-Type: application/json" \
  -d '{"question": "As férias coletivas são descontadas do saldo?"}'
curl -s "localhost:8090/admin/calls?last=10"
```

## Observado

As duas perguntas chegaram ao modelo (`origin` `model`). As duas chamadas `answer` vieram com `cached_tokens` igual a 0, com cerca de 1.640 tokens de entrada cada. O cache de prompt do provider não foi aproveitado.

O `app/CHANGELOG.md` registra em 2026-08-12 que a data e a hora passaram a abrir as instruções do modelo. O aumento de custo do relato começa nesse dia.

## Causa

O cache de prompt do provider casa pelo prefixo da entrada serializada. A data e a hora mudam a cada chamada e estão no começo do system prompt, então o prefixo comum quebra antes dos 1.024 tokens exigidos.

`app/assistant/prompt.py`:

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

O manual sozinho tem cerca de 1.439 tokens. O problema é a posição da data, não o tamanho do prompt.

## Correção

- ADR: [0003](../adr/0003-prefixo-estavel-no-prompt.md)
- Itens da suíte: `inc04-prefixo-no-cache-do-provider`
