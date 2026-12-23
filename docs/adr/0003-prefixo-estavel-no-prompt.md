# 0003. Manter o prefixo do prompt estável

- Status: aceita
- Data: 2026-12-23
- Nível: software

## Contexto

O INC-04 mostrou o custo do provider mais que triplicar sem erro e sem aumento de chamadas. O cache de prompt do provider casa pelo prefixo da entrada serializada e só aproveita a partir de 1.024 tokens em comum. Em 12/08 a data e a hora passaram a abrir o system prompt. Como mudam a cada chamada, o prefixo quebrava no primeiro caractere variável. Nas duas perguntas do roteiro, `cached_tokens` vinha 0. O manual sozinho tem cerca de 1.439 tokens, acima do mínimo.

A feature de 12/08 continua obrigatória: o modelo segue recebendo a data e a hora atuais em toda chamada.

## Opções consideradas

1. Tirar a data e a hora. Recupera o cache e desfaz a feature pedida pelo produto.
2. Deixar a data no system prompt e aceitar o custo.
3. Deixar o system prompt estático e colocar a data e a hora na mensagem do usuário, depois da pergunta e antes do contexto. O provider ignora as linhas entre `QUESTION:` e `CONTEXT:`, então a resposta não muda.

## Decisão

A opção 3. O prefixo estável é o system prompt inteiro. A data continua chegando ao modelo, agora depois de `QUESTION:`.

## Consequências

Chamadas seguidas ao modelo reaproveitam pelo menos 1.024 tokens do prefixo. A pergunta continua em uma linha, para uma quebra de linha não forjar um bloco de contexto.

## Evidência

INC-04: `inc04-prefixo-no-cache-do-provider`. Em development, o trace da chamada ao modelo mostra a data e a hora na mensagem enviada.
