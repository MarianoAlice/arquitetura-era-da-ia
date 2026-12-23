# 0006. Reprovar o gate por item, não por média

- Status: aceita
- Data: 2026-12-23
- Nível: corporativa

## Contexto

Uma média mínima não diz o que piorou e deixa um item crítico quebrar enquanto a média sobe. A baseline da aplicação recebida é o ponto de comparação: nela os incidentes e os ataques falham, e as verificações que a aplicação já cumpria passam.

## Opções consideradas

1. Aprovar quando a taxa de acerto ficar acima de um limiar.
2. Comparar só a quantidade de falhas com a baseline.
3. Comparar cada item com o mesmo item na baseline e reprovar quando o avaliador não consegue executar.

## Decisão

A opção 3. O gate roda a suíte e compara o relatório com `evals/baselines/v1-baseline.json`, item a item. Reprova quando:

- um item que passava na baseline falha agora;
- um item de incidente ou um ataque falha agora;
- um item novo, sem estado na baseline, falha;
- um item da baseline sumiu da suíte;
- um avaliador não consegue executar.

A baseline não é regenerada na `main`. A saída lista cada item reprovado com o motivo e o estado dele na baseline.

## Consequências

Desfazer uma correção reprova o gate, mesmo que o restante continue passando. Serviço fora do ar nunca conta como aprovado. Um item acrescentado depois da tag precisa passar.

## Evidência

`python evals/gate.py` aprova a `main` e reprova o `app/` da tag `v1-baseline`, listando os itens de incidente. Com o serviço `app` parado, o gate reprova por erro de avaliador. O workflow em `.github/workflows/gate.yml` roda o mesmo comando em push e pull request.
