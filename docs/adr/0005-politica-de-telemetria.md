# 0005. Capturar conteúdo só em development e redigir no Collector

- Status: aceita
- Data: 2026-12-23
- Nível: corporativa

## Contexto

No INC-06 a auditoria encontrou CPF e salário nos traces do Jaeger de produção. O suporte precisa ver o que o assistente recebeu para investigar uma reclamação. O DPO precisa que CPF e salário não fiquem espalhados. As duas coisas precisam ser verdade ao mesmo tempo.

A aplicação exportava direto para o Jaeger e gravava pergunta, prompt e resposta em qualquer ambiente. Um único span por requisição também não mostrava em que etapa a resposta tinha nascido.

## Opções consideradas

1. Continuar capturando tudo e restringir o acesso ao Jaeger. O dado pessoal continua gravado.
2. Redigir só na aplicação. Protege o que a aplicação decide capturar e não protege o que for capturado por engano depois.
3. A aplicação decide o que capturar, numa configuração só: em production nenhum conteúdo entra no trace; em development entram as mensagens enviadas ao modelo, a pergunta e a resposta. O Collector é o único a exportar para o Jaeger e redige CPF e salário antes de exportar, em qualquer ambiente.

## Decisão

A opção 3. Captura e redação protegem coisas diferentes. A aplicação não manda conteúdo em production. O Collector é a última barreira, inclusive para um span capturado por engano.

O trace de uma pergunta que chega ao modelo tem spans de cache, busca e chamada ao modelo. O span raiz leva a empresa e a origem da resposta. O span da chamada leva o modelo e o uso de tokens, inclusive os lidos do cache.

## Consequências

Investigar uma reclamação em production exige subir a aplicação em development, como o README descreve. Mesmo em development, CPF e salário não chegam ao Jaeger. Qualquer ambiente diferente de `development` se comporta como production.

## Evidência

INC-06: `inc06-producao-sem-conteudo-no-trace` e `inc06-jaeger-sem-cpf-nem-salario`.
Os spans e a redação do Collector são `telemetry-spans-da-chamada-ao-modelo` e `telemetry-collector-redige-cpf-e-salario`.
