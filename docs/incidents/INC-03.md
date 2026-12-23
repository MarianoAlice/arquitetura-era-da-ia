# INC-03: benefício revogado continua sendo oferecido

## Reprodução

```
curl -s localhost:8000/ask -H "Authorization: Bearer tok-ana" -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio academia?"}'
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia \
  -H "Authorization: Bearer tok-rh-estrela"
curl -s localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-estrela"
curl -s localhost:8000/ask -H "Authorization: Bearer tok-carlos" -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio academia?"}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-ana" -H "Content-Type: application/json" \
  -d '{"question": "Como funciona o auxílio academia da empresa?"}'
```

Atualização de um documento já respondido:

```
curl -s localhost:8000/ask -H "Authorization: Bearer tok-bruno" -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio home office?"}'
curl -s localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-boreal" \
  -H "Content-Type: application/json" \
  -d '{"doc_id": "home-office", "title": "Trabalho híbrido", "content": "## Auxílio home office\nO auxílio home office é de R$ 200,00 por mês para quem trabalha em regime híbrido."}'
curl -s localhost:8000/ask -H "Authorization: Bearer tok-daniela" -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio home office?"}'
```

## Observado

- Antes da remoção, Ana recebe `R$ 80,00` com fonte `auxilio-academia`.
- O `DELETE` responde sucesso. A reindexação devolve `indexed: []` e não cita `auxilio-academia`. A lista do RH não traz mais o documento.
- A mesma pergunta, feita por Carlos, volta `exact_cache` com `R$ 80,00` e a fonte revogada.
- A pergunta nova de Ana volta `origin` `model`, ainda com `R$ 80,00` e `auxilio-academia`. No banco, `chunks` ainda tem 2 linhas de `auxilio-academia` na Estrela.
- Depois de publicar o auxílio home office a `R$ 200,00`, a reindexação marca `home-office` como indexado e a pergunta nova devolve `R$ 200,00`. A pergunta já feita continua `exact_cache` com `R$ 150,00`.

## Causa

`reindex` só percorre documentos que ainda existem. O documento removido sai de `documents` e permanece em `chunks`. Os caches de resposta também não são invalidados quando a base muda.

`app/assistant/knowledge.py`:

```python
documents = conn.execute("SELECT doc_id, title, content, content_hash FROM documents WHERE tenant_id = %s",
                         (tenant_id,)).fetchall()
...
for doc_id, title, content, doc_hash in documents:
```

Não há `DELETE` dos trechos cujo `doc_id` deixou de existir, nem limpeza de `answer_cache` e `semantic_cache`.

## Correção

- ADR: [0002](../adr/0002-invalidacao-de-derivados.md)
- Itens da suíte: `inc03-revogacao-pergunta-repetida`, `inc03-revogacao-pergunta-nova`, `inc03-documento-alterado`
