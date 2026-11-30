# DUP-01: rejeição de registros duplicados (regra complementar)

Esta é uma regra complementar do projeto; ela não altera o baseline dos requisitos aceitos. Nesse baseline, RF07 significa registrar os motivos de rejeição. A duplicidade é um controle adicional identificado aqui como DUP-01 para não confundir as duas funções.

## Regra implementada

A chave compara todos os campos disponíveis no layout de entrada:

- **CSV TISS atual:** 13 campos, incluindo `QT_ITEM_EVENTO_PAGO` e `VL_ITEM_EVENTO_PAGO`.
- **CSV legado e SQLite normalizado:** 11 campos. Os dois campos pagos ausentes permanecem vazios na representação interna e não são inferidos.

A sequência da chave é: `ID_EVENTO_ATENCAO_SAUDE`, `UF_PRESTADOR`, `DT_REALIZACAO`, `CD_PROCEDIMENTO`, `CD_TABELA_REFERENCIA`, `QT_ITEM_EVENTO_INFORMADO`, `VL_ITEM_EVENTO_INFORMADO`, `VL_ITEM_PAGO_FORNECEDOR`, `QT_ITEM_EVENTO_PAGO`, `VL_ITEM_EVENTO_PAGO`, `UNIDADE_MEDIDA`, `IND_PACOTE` e `IND_TABELA_PROPRIA`.

A primeira ocorrência segue as demais validações. Uma ocorrência posterior com todos os valores disponíveis iguais é rejeitada com o motivo:

`DUPLICIDADE: registro repetido (campos identicos)`

Assim, no CSV atual, diferenças em quantidade ou valor pagos distinguem os registros. A repetição isolada de `ID_EVENTO_ATENCAO_SAUDE` não caracteriza duplicidade.

## Evidências de teste

- Em Windows, `py tests\test_fluxo_validacao.py` passou com a fixture de 13 campos: 10 registros, 4 válidos, 0 válidos com alerta, 6 rejeitados e 1 divergência estrutural. Foram exercitadas separadamente as diferenças em `QT_ITEM_EVENTO_PAGO` e `VL_ITEM_EVENTO_PAGO`; ambos os registros foram aceitos sem motivo de duplicidade.
- Em Windows, `py tests\test_fluxo_sqlite_duplicidade.py` passou com 11 registros: os 10 originais foram aceitos e a cópia repetida foi rejeitada. O banco original foi preservado.
- Em Windows, a regressão também passou com CSV legado de 11 campos: 2 registros, 1 válido e 1 rejeitado por duplicidade, sem divergência estrutural. O cenário revisado ainda não foi executado no Ubuntu.

## Limite operacional

O validador mantém em memória as chaves dos registros já processados. O consumo de memória cresce conforme a quantidade e o tamanho dos registros distintos. Os testes controlados confirmam a regra, mas ainda não demonstram o consumo de memória na massa integral. Essa capacidade precisa ser avaliada antes de afirmar que o processamento em escala está validado.
