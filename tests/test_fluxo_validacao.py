from pathlib import Path
import csv
import os
import shutil
import sqlite3
import subprocess
import sys


def exigir(condicao, mensagem):
    if not condicao:
        raise AssertionError(f"Teste falhou: {mensagem}")


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "LEGATECH_Core"

EXE = CORE / "bin" / "Release" / (
    "LEGATECH_Core.exe" if os.name == "nt" else "LEGATECH_Core"
)

ENTRADA = ROOT / "data" / "sample" / "PR_202501_AMB_DET_validacao.csv"
TUSS22 = ROOT / "data" / "reference" / "tuss22_202501.csv"
TUSS63 = ROOT / "data" / "reference" / "tuss63_202501.csv"
TUSS20 = ROOT / "data" / "reference" / "tuss20_202501.csv"

SAIDA = ROOT / "data" / "output" / "saida_regressao_auto"


def contar_csv(caminho):
    with caminho.open("r", encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.reader(arquivo, delimiter=";"))
    return max(0, len(linhas) - 1)


def arquivo_exportado(pasta, nome_base, extensao):
    candidatos = list(pasta.glob(f"{nome_base}_*.{extensao}"))
    if candidatos:
        return max(candidatos, key=lambda arquivo: arquivo.stat().st_mtime)
    return pasta / f"{nome_base}.{extensao}"


def main():
    print("=== LEGATECH Core - teste de regressao do fluxo ===")

    exigir(EXE.exists(), f"Executavel nao encontrado: {EXE}")
    exigir(ENTRADA.exists(), f"Massa controlada nao encontrada: {ENTRADA}")
    exigir(TUSS22.exists(), f"TUSS 22 nao encontrada: {TUSS22}")
    exigir(TUSS63.exists(), f"TUSS 63 nao encontrada: {TUSS63}")
    exigir(TUSS20.exists(), f"TUSS 20 nao encontrada: {TUSS20}")

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    for pasta_anterior in SAIDA.parent.glob(SAIDA.name + "_*"):
        if pasta_anterior.is_dir():
            shutil.rmtree(pasta_anterior)

    ambiente = os.environ.copy()

    # Runtime do MinGW usado pelo Code::Blocks no Windows.
    if os.name == "nt":
        mingw = Path(
            ambiente.get(
                "LEGATECH_MINGW_BIN",
                r"C:\Program Files\CodeBlocks\MinGW\bin"
            )
        )

        if mingw.exists():
            ambiente["PATH"] = str(mingw) + os.pathsep + ambiente.get("PATH", "")

    comando = [
        str(EXE),
        str(ENTRADA),
        str(TUSS22),
        str(TUSS63),
        "--export",
        str(SAIDA),
    ]

    # RF01: sem caminho informado, o Core deve pedir uma entrada em vez de usar a amostra.
    sem_entrada = subprocess.run(
        [str(EXE)],
        cwd=CORE,
        env=ambiente,
        capture_output=True,
        text=True,
        check=False
    )
    exigir(sem_entrada.returncode == 1, "Core deveria exigir o caminho do arquivo CSV")
    exigir(
        "Informe o caminho do arquivo CSV" in sem_entrada.stderr,
        "mensagem de caminho de entrada obrigatorio ausente"
    )

    print("\nExecutando Core...")
    processo = subprocess.run(
        comando,
        cwd=CORE,
        env=ambiente,
        check=False
    )

    exigir(processo.returncode == 0, f"Core retornou RC={processo.returncode}")

    # O Core acrescenta timestamp ao nome-base informado em --export.
    pastas_saida = list(SAIDA.parent.glob(SAIDA.name + "_*"))
    exigir(bool(pastas_saida), "pasta de exportacao com timestamp nao foi criada")
    saida_gerada = max(pastas_saida, key=lambda pasta: pasta.stat().st_mtime)
    aceitos_csv = arquivo_exportado(saida_gerada, "aceitos", "csv")
    rejeitados_csv = arquivo_exportado(saida_gerada, "rejeitados", "csv")
    contexto_csv = arquivo_exportado(saida_gerada, "contexto", "csv")
    banco_sqlite = arquivo_exportado(saida_gerada, "resultados", "db")

    # Artefatos de saida
    exigir(aceitos_csv.exists(), "aceitos.csv nao foi criado")
    exigir(rejeitados_csv.exists(), "rejeitados.csv nao foi criado")
    exigir(contexto_csv.exists(), "contexto.csv nao foi criado")
    exigir(banco_sqlite.exists(), "resultados.db nao foi criado")

    # CSV: 4 validos; 6 rejeitados, incluindo um registro divergente de estrutura.
    exigir(contar_csv(aceitos_csv) == 4, "aceitos.csv deveria conter 4 registros")
    exigir(contar_csv(rejeitados_csv) == 6, "rejeitados.csv deveria conter 6 registros")
    exigir(contar_csv(contexto_csv) == 1, "contexto.csv deveria conter 1 execucao")

    # Auditoria SQLite
    with sqlite3.connect(banco_sqlite) as banco:
        execucao = banco.execute(
            """
            select
                total,
                validos,
                alertas,
                rejeitados,
                estrutura_divergente
            from auditoria_execucao
            """
        ).fetchone()

        exigir(execucao is not None, "auditoria_execucao nao encontrada")
        exigir(
            execucao == (10, 4, 0, 6, 1),
            f"totais inesperados: {execucao}"
        )

        estados = dict(
            banco.execute(
                """
                select estado, count(*)
                from auditoria_resultado
                group by estado
                """
            ).fetchall()
        )

        exigir(estados.get("VALIDO") == 4, "esperados 4 VALIDOS")
        exigir(
            estados.get("VALIDO_COM_ALERTA", 0) == 0,
            "nao deveria haver VALIDO_COM_ALERTA neste cenario"
        )
        exigir(estados.get("REJEITADO") == 6, "esperados 6 REJEITADOS")

        # A duplicidade deve estar registrada como motivo de um resultado rejeitado.
        duplicidades = banco.execute(
            """
            select count(*)
            from auditoria_ocorrencia o
            join auditoria_resultado r
              on r.id = o.resultado_id
            where r.id_evento = '990000000001'
              and r.estado = 'REJEITADO'
              and o.tipo = 'MOTIVO'
              and o.mensagem like 'DUPLICIDADE:%'
            """
        ).fetchone()[0]

        exigir(
            duplicidades == 1,
            f"esperada 1 duplicidade rejeitada, encontradas {duplicidades}"
        )

        # Caso critico: rejeitado preservando alerta e motivo.
        estado_005 = banco.execute(
            """
            select estado
            from auditoria_resultado
            where id_evento = '990000000005'
            """
        ).fetchone()

        exigir(
            estado_005 == ("REJEITADO",),
            "990000000005 deveria estar REJEITADO"
        )

        ocorrencias_005 = banco.execute(
            """
            select tipo, mensagem
            from auditoria_ocorrencia o
            join auditoria_resultado r
              on r.id = o.resultado_id
            where r.id_evento = '990000000005'
            order by o.ordem
            """
        ).fetchall()

        tem_alerta = any(
            tipo == "ALERTA" and "CODIGO_NAO_LOCALIZADO_NO_CATALOGO" in mensagem
            for tipo, mensagem in ocorrencias_005
        )

        tem_motivo = any(
            tipo == "MOTIVO" and "IND_PACOTE" in mensagem
            for tipo, mensagem in ocorrencias_005
        )

        exigir(
            tem_alerta,
            "990000000005 deveria preservar alerta de codigo ausente do catalogo"
        )
        exigir(
            tem_motivo,
            "990000000005 deveria possuir MOTIVO IND_PACOTE"
        )

        # Tabela propria contextual.
        estado_006 = banco.execute(
            """
            select estado
            from auditoria_resultado
            where id_evento = '990000000006'
            """
        ).fetchone()

        exigir(
            estado_006 == ("VALIDO",),
            "990000000006 deveria permanecer VALIDO"
        )

        # Mesmo ID e mesmos 11 campos anteriores, mas quantidade/valor pagos diferentes.
        estado_009 = banco.execute(
            """
            select estado
            from auditoria_resultado
            where linha_fisica = 10
            """
        ).fetchone()
        exigir(
            estado_009 == ("VALIDO",),
            "linha 10 deveria ser aceita: somente QT_ITEM_EVENTO_PAGO difere"
        )
        duplicidade_009 = banco.execute(
            """
            select count(*)
            from auditoria_ocorrencia o
            join auditoria_resultado r
              on r.id = o.resultado_id
            where r.linha_fisica = 10
              and o.tipo = 'MOTIVO'
              and o.mensagem like 'DUPLICIDADE:%'
            """
        ).fetchone()[0]
        exigir(
            duplicidade_009 == 0,
            "linha 10 nao deveria ser duplicada quando QT_ITEM_EVENTO_PAGO difere"
        )

        # Mantem os 11 campos anteriores e altera apenas VL_ITEM_EVENTO_PAGO.
        estado_010 = banco.execute(
            """
            select estado
            from auditoria_resultado
            where linha_fisica = 11
            """
        ).fetchone()
        exigir(
            estado_010 == ("VALIDO",),
            "linha 11 deveria ser aceita: somente VL_ITEM_EVENTO_PAGO difere"
        )
        duplicidade_010 = banco.execute(
            """
            select count(*)
            from auditoria_ocorrencia o
            join auditoria_resultado r
              on r.id = o.resultado_id
            where r.linha_fisica = 11
              and o.tipo = 'MOTIVO'
              and o.mensagem like 'DUPLICIDADE:%'
            """
        ).fetchone()[0]
        exigir(
            duplicidade_010 == 0,
            "linha 11 nao deveria ser duplicada quando VL_ITEM_EVENTO_PAGO difere"
        )

        # Estrutura divergente.
        divergente = banco.execute(
            """
            select count(*)
            from auditoria_ocorrencia
            where mensagem = 'ESTRUTURA_DIVERGENTE_DO_CONTRATO'
            """
        ).fetchone()[0]

        exigir(
            divergente == 1,
            "esperada 1 ocorrencia de estrutura divergente"
        )

    # Regressao separada para o CSV legado de 11 campos.
    entrada_legado = ROOT / "data" / "sample" / "PR_202501_AMB_DET_validacao_legado.csv"
    saida_legado_base = SAIDA.parent / "saida_regressao_csv_legado"

    exigir(entrada_legado.exists(), f"Massa legada nao encontrada: {entrada_legado}")

    if saida_legado_base.exists():
        shutil.rmtree(saida_legado_base)
    for pasta_anterior in saida_legado_base.parent.glob(saida_legado_base.name + "_*"):
        if pasta_anterior.is_dir():
            shutil.rmtree(pasta_anterior)

    comando_legado = [
        str(EXE),
        str(entrada_legado),
        str(TUSS22),
        str(TUSS63),
        "--export",
        str(saida_legado_base),
    ]
    processo_legado = subprocess.run(
        comando_legado,
        cwd=CORE,
        env=ambiente,
        check=False
    )
    exigir(
        processo_legado.returncode == 0,
        f"Core CSV legado retornou RC={processo_legado.returncode}"
    )

    pastas_legado = list(
        saida_legado_base.parent.glob(saida_legado_base.name + "_*")
    )
    exigir(bool(pastas_legado), "saida do CSV legado nao foi criada")
    saida_legada = max(pastas_legado, key=lambda pasta: pasta.stat().st_mtime)
    aceitos_legado = arquivo_exportado(saida_legada, "aceitos", "csv")
    rejeitados_legado = arquivo_exportado(saida_legada, "rejeitados", "csv")
    auditoria_legada = arquivo_exportado(saida_legada, "resultados", "db")

    exigir(contar_csv(aceitos_legado) == 1, "CSV legado deveria manter 1 registro aceito")
    exigir(contar_csv(rejeitados_legado) == 1, "CSV legado deveria rejeitar a repeticao")
    exigir(auditoria_legada.exists(), "auditoria do CSV legado nao foi criada")

    with sqlite3.connect(auditoria_legada) as banco_legado:
        totais_legados = banco_legado.execute(
            """
            select total, validos, alertas, rejeitados, estrutura_divergente
            from auditoria_execucao
            """
        ).fetchone()
        exigir(
            totais_legados == (2, 1, 0, 1, 0),
            f"totais inesperados no CSV legado: {totais_legados}"
        )
        repeticoes_legadas = banco_legado.execute(
            """
            select count(*)
            from auditoria_ocorrencia
            where tipo = 'MOTIVO'
              and mensagem like 'DUPLICIDADE:%'
            """
        ).fetchone()[0]
        exigir(
            repeticoes_legadas == 1,
            f"esperada 1 duplicidade no CSV legado, encontradas {repeticoes_legadas}"
        )

    print("PASS - compatibilidade CSV legado de 11 campos")

    print()
    print("==========================================")
    print("PASS - regressao do fluxo validada")
    print("==========================================")
    print("Total:                 10")
    print("VALIDO:                4")
    print("VALIDO_COM_ALERTA:     0")
    print("REJEITADO:             6")
    print("Estrutura divergente:  1")
    print("Duplicidade:           OK")
    print("CSV:                    OK")
    print("SQLite:                 OK")
    print("Alerta + motivo:        OK")
    print("Tabela propria:         OK")


if __name__ == "__main__":
    try:
        main()
    except Exception as erro:
        print()
        print(f"FAIL - {erro}", file=sys.stderr)
        sys.exit(1)