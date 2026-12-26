"""Exporta os dados do painel em CSV e mostra os indicadores para conferencia.

Os CSVs nao levam nome nem e-mail: o painel nao precisa deles.
"""
import csv

from pathlib import Path

from conexao import abrir_leitura
from historico import CAMINHO_HISTORICO
from regua import buscar_fila, formatar_centavos

PASTA_PAINEL = Path(__file__).parent / "saida" / "painel"
MODELO_POWERBI = Path(__file__).parent / "powerbi" / "Verbo.SemanticModel" / "definition"

CONSULTA_PARCELAS = """
    SELECT
        parcelas.id, parcelas.aluno_id, parcelas.vencimento, parcelas.valor_centavos,
        pagamentos.data_pagamento, pagamentos.valor_pago_centavos,
        parcelas.vencimento < date('now', 'localtime') AS vencida
    FROM parcelas
    LEFT JOIN pagamentos ON pagamentos.parcela_id = parcelas.id
    ORDER BY parcelas.id
"""

# Inadimplencia = valor vencido e nao pago / valor de tudo o que ja venceu (sem multa).
CONSULTA_INADIMPLENCIA = """
    SELECT
        alunos.plano,
        SUM(CASE WHEN parcelas.pago = 0 THEN parcelas.valor_centavos ELSE 0 END) AS em_atraso,
        SUM(parcelas.valor_centavos) AS vencido
    FROM parcelas
    JOIN alunos ON alunos.id = parcelas.aluno_id
    WHERE parcelas.vencimento < date('now', 'localtime')
    GROUP BY alunos.plano
    ORDER BY alunos.plano
"""

CONSULTA_RECEITA = """
    SELECT strftime('%Y-%m', data_pagamento) AS mes, SUM(valor_pago_centavos)
    FROM pagamentos
    GROUP BY mes
    ORDER BY mes
"""


def montar_parcelas(conexao):
    atrasadas = {item["parcela_id"]: item for item in buscar_fila(conexao)}
    linhas = []
    for linha in conexao.execute(CONSULTA_PARCELAS):
        parcela_id, aluno_id, vencimento, valor, data, pago, vencida = linha
        atrasada = atrasadas.get(parcela_id)
        if data is not None:
            situacao = "paga"
        elif atrasada:
            situacao = "atrasada"
        else:
            situacao = "a vencer"
        linhas.append([
            parcela_id, aluno_id, vencimento, formatar_centavos(valor), situacao,
            "sim" if vencida else "nao",
            data or "", formatar_centavos(pago) if pago else "",
            atrasada["atraso"] if atrasada else "", atrasada["faixa"] if atrasada else "",
        ])
    return linhas


def salvar(caminho, cabecalho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)


def exportar(conexao, pasta=PASTA_PAINEL):
    pasta.mkdir(parents=True, exist_ok=True)
    alunos = conexao.execute("SELECT id, plano FROM alunos ORDER BY id").fetchall()
    salvar(pasta / "alunos.csv", ["aluno_id", "plano"], alunos)
    salvar(
        pasta / "parcelas.csv",
        ["parcela_id", "aluno_id", "vencimento", "valor", "situacao", "vencida",
         "data_pagamento", "valor_pago", "atraso", "faixa"],
        montar_parcelas(conexao),
    )


def apontar_powerbi(pasta_csv=PASTA_PAINEL, modelo=MODELO_POWERBI):
    """Grava no projeto do Power BI onde estao os CSVs.

    O arquivo fica fora do Git: o caminho muda em cada computador e mostra o usuario.
    """
    (modelo / "expressions.tmdl").write_text(
        f'expression PastaPainel = "{pasta_csv}" '
        'meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n',
        encoding="utf-8",
    )


def mostrar_indicadores(conexao):
    print("Receita recebida por mês:")
    total = 0
    for mes, centavos in conexao.execute(CONSULTA_RECEITA):
        total += centavos
        print(f"  {mes}: R$ {formatar_centavos(centavos)}")
    print(f"  Total: R$ {formatar_centavos(total)}")

    print("Inadimplência por plano:")
    soma_atraso = soma_vencido = 0
    for plano, em_atraso, vencido in conexao.execute(CONSULTA_INADIMPLENCIA):
        soma_atraso += em_atraso
        soma_vencido += vencido
        print(f"  {plano}: {100 * em_atraso / vencido:.1f}% (R$ {formatar_centavos(em_atraso)})")
    if soma_vencido:
        print(f"  geral: {100 * soma_atraso / soma_vencido:.1f}% (R$ {formatar_centavos(soma_atraso)})")


if __name__ == "__main__":
    if not CAMINHO_HISTORICO.exists():
        raise SystemExit("Rode primeiro: python historico.py")
    conexao = abrir_leitura(CAMINHO_HISTORICO)
    exportar(conexao)
    apontar_powerbi()
    mostrar_indicadores(conexao)
    conexao.close()
    print(f"CSVs salvos em: {PASTA_PAINEL}")
