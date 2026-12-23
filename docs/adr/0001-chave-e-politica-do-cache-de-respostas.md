# 0001. Isolar o cache por empresa e não cachear resposta pessoal

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

O INC-01 mostrou a Boreal recebendo o vale-refeição da Estrela. A busca de documentos já filtrava a empresa; a resposta errada veio do cache. A chave do cache exato era só o hash da pergunta, e o cache semântico escolhia o vizinho mais próximo sem filtro de empresa.

O INC-02 mostrou o saldo de outra pessoa e um saldo desatualizado. A resposta pessoal depende do colaborador e do estado atual do `hr-fake`. Uma resposta dessas é verdade para quem perguntou e mentira para o resto.

O cache continua necessário: a mesma pergunta de política, feita por outro colaborador da mesma empresa, deve sair do cache e não chegar ao provider.

## Opções consideradas

1. Desligar os dois caches. Resolve INC-01 e INC-02 e devolve o custo que o cache existe para evitar.
2. Incluir empresa e colaborador em toda chave. Isola as empresas, mas ainda serve saldo velho depois que o `hr-fake` muda, a menos que o cache pessoal tenha prazo curto ou invalidação própria.
3. Chave por empresa e versão do índice, e nenhuma leitura ou gravação de cache quando a pergunta é pessoal.

## Decisão

A opção 3. A resposta de política depende da empresa e da versão do índice daquela empresa. A resposta pessoal não é reaproveitável: os dados vêm do `hr-fake` em toda pergunta.

A chave exata passa a ser o hash de empresa, versão e pergunta normalizada. O cache semântico só compara entradas da mesma empresa e da mesma versão.

## Consequências

Perguntas pessoais sempre chamam o modelo e o `hr-fake`. Perguntas de política continuam cacheadas dentro da empresa. A versão do índice, descrita no ADR 0002, impede que uma resposta antiga sobreviva a uma mudança da base.

## Evidência

INC-01: `inc01-vr-boreal-depois-da-estrela` e `inc01-vr-semantico-boreal-depois-da-estrela`.
INC-02: `inc02-saldo-de-cada-colaborador` e `inc02-saldo-atualizado-no-rh`.
O reaproveitamento entre colegas da mesma empresa é o item `cache-colega-mesma-empresa`.
