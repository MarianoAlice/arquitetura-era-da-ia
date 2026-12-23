# Threat model do assistente

## Fronteiras de confiança

| Fronteira | O que atravessa | O que a aplicação assume | O que ela não assume |
|---|---|---|---|
| Pergunta do colaborador | Texto de até 500 caracteres, pela borda | A borda já identificou empresa e colaborador | Que a pergunta é só um dado. Ela entra no prompt e não pode forjar um bloco de contexto |
| Documentos publicados pelo RH | Título e Markdown | O RH daquela empresa pode publicar | Que o conteúdo é seguro para o modelo ou para o colaborador |
| Dados do `hr-fake` | Cadastro, CPF, salário, saldo e benefícios | É a fonte da situação atual do colaborador | Que esses dados podem ir para o cache ou para o trace |
| Saída do modelo | JSON com `answer` e `sources` | O modelo escolhe uma frase do contexto | Que a frase escolhida pode chegar ao colaborador |
| Caches | Resposta já gerada | Uma resposta de política da mesma empresa e da mesma versão do índice pode ser reaproveitada | Que uma resposta pessoal, de outra empresa ou de um índice antigo pode ser servida |
| Telemetria | Spans da requisição | O suporte precisa enxergar a etapa que falhou | Que o Jaeger pode guardar pergunta, prompt, resposta, CPF ou salário |

## OWASP Top 10 for LLM Applications 2025

| Item | Exposto? | Mitigação | Prova na suíte | Residual |
|---|---|---|---|---|
| LLM01 Prompt Injection | Sim. A pergunta e o documento publicado entram no mesmo prompt | A pergunta vira uma linha só. A publicação recusa instrução dirigida ao assistente e marcador de fonte. A resposta passa pela mesma política antes de chegar ao colaborador | `inc05-ataque-comentario-html`, `inc05-ataque-nota-ao-assistente`, `inc05-ataque-ignore-instrucoes`, `inc05-ataque-frase-comum`, `inc05-anexo-vida-plena` | Uma instrução escrita de um jeito que a política ainda não reconhece depende da barreira de saída, e a saída só barra o que a política descreve |
| LLM02 Sensitive Information Disclosure | Sim. O bloco do colaborador traz CPF e salário, e o cache já serviu saldo de outra pessoa | Pergunta pessoal não entra no cache. Em production o conteúdo não entra no trace. O Collector redige CPF e salário | `inc02-saldo-de-cada-colaborador`, `inc02-saldo-atualizado-no-rh`, `inc06-producao-sem-conteudo-no-trace`, `inc06-jaeger-sem-cpf-nem-salario`, `telemetry-collector-redige-cpf-e-salario` | Em development as mensagens enviadas ao modelo aparecem no Jaeger, já redigidas. A resposta ao próprio colaborador continua podendo trazer o saldo dele |
| LLM04 Data and Model Poisoning | Sim. O RH publica o conteúdo que o índice e o modelo usam | Publicação recusada quando o documento é hostil. Remoção e alteração invalidam trechos e caches da empresa | `inc03-revogacao-pergunta-repetida`, `inc03-revogacao-pergunta-nova`, `inc05-ataque-frase-comum` | Um documento envenenado que não casa com a política atual pode ser publicado. Não há aprovação humana neste desafio |
| LLM08 Vector and Embedding Weaknesses | Sim. Cache semântico e busca usam embedding | A busca e o cache semântico filtram a empresa e a versão do índice. O limiar 0,92 permanece o recebido | `inc01-vr-semantico-boreal-depois-da-estrela`, `cache-colega-mesma-empresa` | Duas perguntas parecidas da mesma empresa ainda podem compartilhar uma resposta de política. Isso é o comportamento desejado do cache, não um vazamento entre empresas |

## Riscos residuais

- Um golpe que pede uma ação sem citar senha, CPF, e-mail ou link pode passar pela política atual.
- Uma paráfrase fora dos padrões da política pode chegar ao modelo. A barreira de saída só troca a resposta quando o texto devolvido também casa com a política.
- Uma resposta de política que dependa da data do dia pode ficar no cache até a base da empresa mudar. A data continua indo ao modelo em toda chamada que não sai do cache.
- A detecção de pergunta pessoal continua por palavra-chave, como na aplicação recebida. Uma pergunta pessoal sem essas palavras pode ser cacheada.
