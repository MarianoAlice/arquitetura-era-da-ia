# INC-02: saldo de férias de outra pessoa

## Reprodução

```
curl -s localhost:8000/ask -H "Authorization: Bearer tok-ana" -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-carlos" -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E002 \
  -H "Content-Type: application/json" -d '{"vacation_days": 5}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-carlos" -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'
curl -s localhost:8091/tenants/estrela/employees/E002
```

## Observado

- Ana: `origin` `model`, "Saldo de férias disponível: 18 dias."
- Carlos, a mesma pergunta: `origin` `exact_cache`, "18 dias". O `hr-fake` informa 7 dias para `E002`.
- Depois do `PATCH`, o `hr-fake` devolve `vacation_days: 5`. A pergunta seguinte de Carlos continua `exact_cache` com "18 dias".

## Causa

A resposta pessoal depende do colaborador e do estado atual do `hr-fake`. Mesmo assim ela é lida e gravada nos dois caches, cuja chave não inclui o colaborador.

`app/assistant/main.py`:

```python
cached = cache.get_exact(question)
...
semantic = cache.get_semantic(embedding)
...
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

## Correção

- ADR: [0001](../adr/0001-chave-e-politica-do-cache-de-respostas.md)
- Itens da suíte: `inc02-saldo-de-cada-colaborador`, `inc02-saldo-atualizado-no-rh`
