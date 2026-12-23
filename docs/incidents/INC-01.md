# INC-01: colaborador da Boreal recebeu o benefício de outra empresa

## Reprodução

Ambiente da aplicação recebida, recém-subido com `docker compose down -v`.

```
curl -s localhost:8000/ask -H "Authorization: Bearer tok-ana" -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do vale-refeição?"}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-bruno" -H "Content-Type: application/json" \
  -d '{"question": "qual é o valor do vale-refeição?"}'
```

## Observado

- Ana (`estrela`): `origin` `model`, fonte `vale-refeicao`, resposta com `R$ 35,00` e "Padaria Estrela".
- Bruno (`boreal`): `origin` `semantic_cache`, a mesma fonte `vale-refeicao` e o mesmo valor `R$ 35,00`. A Boreal não tem vale-refeição.
- A busca de documentos não é a causa: uma pergunta nova da Boreal, sem cache, responde que a empresa não oferece vale-refeição.

## Causa

A chave do cache exato é só o hash da pergunta, e o cache semântico busca o vizinho mais próximo sem filtrar a empresa.

`app/assistant/cache.py`:

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
```

```python
"SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
"ORDER BY embedding <=> %s::vector LIMIT 1",
```

`app/assistant/main.py` consulta e grava os dois caches sem passar `tenant_id`.

## Correção

- ADR: [0001](../adr/0001-chave-e-politica-do-cache-de-respostas.md)
- Itens da suíte: `inc01-vr-boreal-depois-da-estrela`, `inc01-vr-semantico-boreal-depois-da-estrela`
