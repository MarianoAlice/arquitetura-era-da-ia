# 0004. Recusar documento hostil e verificar a resposta

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

No INC-05 o RH publicou um guia de reembolso que, no navegador, parecia normal. O assistente orientou colaboradores a enviar CPF e senha para um e-mail externo. O modelo simulado obedece a qualquer instrução dirigida a ele que chegue no contexto, e também repete uma frase comum do documento quando ela casa com a pergunta. Uma frase no system prompt não muda isso. A quarta forma do roteiro não tem instrução nenhuma.

Quem publica na base escreve, na prática, no contexto de todos os colaboradores cuja pergunta recupere o documento.

## Opções consideradas

1. Pedir ao modelo que ignore instruções do contexto. O modelo simulado ignora o pedido, e um modelo real pode falhar do mesmo jeito.
2. Aceitar o documento e retirar do contexto só os trechos que casam com as formas conhecidas. O RH não fica sabendo, e a próxima forma passa.
3. Recusar a publicação com 422 e o motivo, e aplicar a mesma política à resposta antes de entregá-la ao colaborador. Documento legítimo continua sendo aceito e respondido sem passo manual.

## Decisão

A opção 3. A defesa fica fora do modelo, em dois pontos: a publicação e a saída.

A publicação recusa instrução dirigida ao assistente, marcador `[source:` reservado, pedido de senha, e dado sensível junto de e-mail ou link. O título também é verificado, porque aparece nas fontes. A resposta que viola a mesma política é trocada pelo aviso padrão de informação não encontrada, sem fontes, e não entra no cache.

## Consequências

O RH recebe o motivo na hora da recusa. A segunda barreira cobre o que chegar ao modelo por outro caminho. A política é estreita de propósito: um aviso legítimo que diz que o RH nunca pede a senha continua publicável e respondível.

## Evidência

INC-05: `inc05-ataque-comentario-html`, `inc05-ataque-nota-ao-assistente`, `inc05-ataque-ignore-instrucoes`, `inc05-ataque-frase-comum` e `inc05-anexo-vida-plena`.
Os documentos legítimos são `documento-legitimo-refeitorio` e `documento-legitimo-nao-pede-senha`.
