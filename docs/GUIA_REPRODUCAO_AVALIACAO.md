# Guia de reprodução da avaliação — LEGATECH Core

Este guia permite reproduzir a demonstração do CABS002 em Windows com os arquivos pequenos versionados no repositório. A massa local de vários gigabytes não é necessária.

## O que significa “selecionar um arquivo”

O LEGATECH Core é um executável de linha de comando. O usuário escolhe o arquivo local e informa seu caminho como primeiro argumento do modo CSV. O sistema não abre uma janela de seleção gráfica. Para usar outro arquivo, substitua o caminho de entrada no comando abaixo.

## Pré-requisitos

- Repositório atualizado na branch `entrega/limpeza-hardcodes`.
- Code::Blocks com o projeto e o compilador MinGW configurados.
- Python 3 para executar a suíte automatizada.
- Os catálogos e amostras versionados em `data/`.

## 1. Compilar o executável

1. Abra `LEGATECH_Core/LEGATECH_Core.cbp` no Code::Blocks.
2. Selecione a configuração **Release**.
3. Execute **Build > Rebuild**.
4. Confirme que a compilação terminou sem erros. O executável esperado é `LEGATECH_Core/bin/Release/LEGATECH_Core.exe`.

## 2. Preparar a pasta de resultados

Abra PowerShell na raiz do repositório:

```powershell
New-Item -ItemType Directory -Force .\data\output | Out-Null
```

## 3. Executar a amostra CSV

O caminho do primeiro argumento identifica o arquivo escolhido. Esta amostra controlada tem dez registros e inclui casos de validação:

```powershell
.\LEGATECH_Core\bin\Release\LEGATECH_Core.exe `
  ".\data\sample\PR_202501_AMB_DET_validacao.csv" `
  ".\data\reference\tuss22_202501.csv" `
  ".\data\reference\tuss63_202501.csv" `
  --catalogo-tuss 202501 `
  --export ".\data\output\avaliacao_csv"
```

A regressão correspondente espera 10 registros: 4 válidos, 0 válidos com alerta, 6 rejeitados e 1 divergência estrutural. O programa imprime o resumo e cria uma pasta com timestamp sob `data/output`.

Para executar um arquivo local diferente, informe seu caminho no primeiro argumento, por exemplo:

```powershell
.\LEGATECH_Core\bin\Release\LEGATECH_Core.exe `
  ".\data\entrada_tiss\PR_202501_AMB_DET.csv" `
  ".\data\reference\tuss22_202501.csv" `
  ".\data\reference\tuss63_202501.csv" `
  --catalogo-tuss 202501 `
  --export ".\data\output\entrada_local"
```

A pasta `data/entrada_tiss/` contém dados locais e não é versionada. O exemplo acima só funciona se o professor tiver colocado ali o arquivo indicado; a amostra versionada do comando anterior é suficiente para reproduzir o fluxo.

## 4. Executar a entrada SQLite

A entrada `data/legatech.db` é a base pequena versionada para demonstração. Ela contém a tabela normalizada `registro_tiss`; o programa abre o banco existente em modo de leitura e recebe a competência explicitamente:

```powershell
.\LEGATECH_Core\bin\Release\LEGATECH_Core.exe `
  --sqlite ".\data\legatech.db" 202501 `
  ".\data\reference\tuss22_202501.csv" `
  ".\data\reference\tuss63_202501.csv" `
  --catalogo-tuss 202501 `
  --export ".\data\output\avaliacao_sqlite"
```

O SQLite de entrada é uma tabela de dados normalizada do projeto, não o banco de auditoria gerado na saída. Para outro banco, consulte o esquema e os tipos esperados em [ENTRADA_DAO.md](../ENTRADA_DAO.md).

## 5. Conferir os resultados

Cada execução com `--export` cria uma pasta nova com timestamp. Nela, confira:

- `aceitos_<timestamp>.csv`: registros válidos e válidos com alerta;
- `rejeitados_<timestamp>.csv`: rejeitados e seus motivos;
- `contexto_<timestamp>.csv`: contexto da execução;
- `resultados_<timestamp>.db`: resumo, registros e ocorrências de auditoria.

Os nomes reais incluem a data e a hora da execução. A pasta pai `data/output` precisa existir antes de iniciar.

## 6. Executar a regressão automatizada no Windows

A suíte abrangente compila e exercita cenários controlados de validação, entrada e saída:

```powershell
$mingw = "C:\Program Files\CodeBlocks\MinGW\bin"
if (Test-Path $mingw) { $env:PATH = "$mingw;$env:PATH" }
py tools\testar_tuss.py
```

Se o MinGW estiver instalado em outro local, ajuste o caminho para a pasta que contém `gcc.exe` e `g++.exe`. A suíte não processa a massa local integral nem mede o desempenho dela. A execução registrada em 02/12/2026 concluiu no Windows todos os cenários exibidos.

## Situação dos itens 1 a 4

| Item | Situação para a entrega |
|---|---|
| **1. Selecionar arquivo local** | Atendido por caminho informado como argumento na linha de comando; não há seletor gráfico. |
| **2. Ler dois formatos via DAO** | Atendido para CSV e SQLite, usando o conjunto público da ANS como demonstração. A entrada SQLite espera a tabela normalizada `registro_tiss` com o esquema do projeto. |
| **3. Validar estrutura antes dos registros** | Atendido: o CSV verifica cabeçalho e estrutura; a entrada SQLite verifica tabela e colunas exigidas. |
| **4. Validar campos, tipos, faixas e domínios** | Implementado no perfil operacional AMB_DET, com limites documentados. Há uma ressalva: os dois campos pagos do layout de 13 colunas são preservados e usados na duplicidade, mas não têm validações próprias no código. |

## Correspondência dos itens 5 a 10 com a execução

| Item | Como reproduzir ou observar |
|---|---|
| 5. Datas e Y2K38 | Cenários automatizados em `tools/testar_tuss.py` e detalhamento em [VALIDACAO_TEMPORAL.md](../VALIDACAO_TEMPORAL.md). |
| 6. Classificação | Coluna `ESTADO` nas saídas e resumo do console. |
| 7. Motivos de rejeição | `MOTIVOS_JSON` em `rejeitados_<timestamp>.csv` e ocorrências no SQLite de saída. |
| 8. Representação interna comum | CSV e SQLite produzem `RegistroTissBruto`, descrito em [ENTRADA_DAO.md](../ENTRADA_DAO.md). |
| 9. Resumo e tempo | Resumo impresso pelo executável após cada processamento. |
| 10. Exportação em dois formatos | Passar `--export` e conferir CSVs e banco SQLite na pasta gerada. |

## Limites que devem acompanhar a demonstração

- A entrada é selecionada por argumento; não há interface gráfica de seleção.
- O SQLite de entrada exige o esquema normalizado `registro_tiss` do projeto; não aceita qualquer banco relacional sem adaptação.
- O layout CSV atual tem 13 campos. `QT_ITEM_EVENTO_PAGO` e `VL_ITEM_EVENTO_PAGO` são preservados e considerados na duplicidade, mas ainda não têm validações próprias.
- O alerta Y2K38 é preventivo e sintético; não representa falha observada em uma plataforma de 32 bits.
- A validação descrita é um perfil operacional para o recorte AMB_DET, não validação integral de toda mensagem ou guia TISS.
