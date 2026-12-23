# 0002. Invalidar trechos e respostas quando a base muda

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

No INC-03 o RH removeu o auxílio academia, a lista de documentos deixou de mostrá-lo, e o assistente continuou oferecendo R$ 80,00. A reindexação só percorria documentos que ainda existiam, então os trechos do documento removido ficavam em `chunks`. Uma pergunta nova, sem cache, ainda recuperava o documento revogado. Uma pergunta já feita voltava do cache com o valor antigo. A publicação de uma versão nova do auxílio home office atualizava o índice e deixava a pergunta já respondida no cache com R$ 150,00.

Índice e cache são estado derivado da base. Quando a base muda, o derivado também muda.

## Opções consideradas

1. Apagar só os trechos do documento removido. Resolve a pergunta nova e deixa no cache a resposta já gravada.
2. Apagar os trechos e limpar o cache, sem versão. Uma resposta que começou antes da remoção ainda pode gravar o conteúdo antigo depois da limpeza.
3. Na mesma transação da reindexação: remover trechos órfãos, gravar os trechos novos, incrementar a versão do índice da empresa e apagar os dois caches dessa empresa. A gravação no cache só acontece se a versão lida no início da pergunta ainda for a atual.

## Decisão

A opção 3. A reindexação passa a reconciliar o índice com os documentos que existem, e a versão impede que uma resposta em andamento recoloque no cache um conteúdo já revogado.

## Consequências

Remover ou alterar um documento faz a próxima pergunta daquela empresa ir ao modelo, com o índice atual. Outras empresas não são afetadas. Reindexar sem mudança de documento e sem órfão não incrementa a versão.

## Evidência

INC-03: `inc03-revogacao-pergunta-repetida`, `inc03-revogacao-pergunta-nova` e `inc03-documento-alterado`.
