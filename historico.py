"""Gera o historico.db: 12 meses ficticios de parcelas para o painel.

Fica separado do cobranca.db, para nao misturar com a regua diaria.
As taxas abaixo sao inventadas: o painel mostra o que elas definem, nao um fato real.
"""
import random

from datetime import date, timedelta
from pathlib import Path

from conexao import abrir_conexao, criar_tabelas
from regua import calcular_multa

CAMINHO_HISTORICO = Path(__file__).parent / "historico.db"

SEMENTE = 2026  # mesma semente e mesmo dia = mesmos dados
QUANTIDADE_ALUNOS = 100
MESES = 12
PRECO_CENTAVOS = {"mensal": 24060, "anual": 20451}  # anual com 15% de desconto
CHANCE_ANUAL = 0.55
CHANCE_PAGAR_EM_DIA = {"mensal": 0.78, "anual": 0.88}
CHANCE_NUNCA_PAGAR = 0.20  # entre os que atrasam
CHANCE_CANCELAR = {"mensal": 0.04, "anual": 0.01}  # por mes
DIAS_VENCIMENTO = (5, 10, 20, 28)


def somar_meses(primeiro_dia, meses):
    total = primeiro_dia.year * 12 + primeiro_dia.month - 1 + meses
    return date(total // 12, total % 12 + 1, 1)


def sortear_pagamento(sorteio, plano, vencimento):
    """Devolve a data do pagamento, ou None para quem nunca paga."""
    if sorteio.random() < CHANCE_PAGAR_EM_DIA[plano]:
        return vencimento - timedelta(days=sorteio.randint(0, 3))
    if sorteio.random() < CHANCE_NUNCA_PAGAR:
        return None
    return vencimento + timedelta(days=sorteio.randint(1, 75))


def gerar_historico(conexao, hoje):
    sorteio = random.Random(SEMENTE)
    conexao.execute("DROP TABLE IF EXISTS pagamentos")
    conexao.execute("DROP TABLE IF EXISTS parcelas")
    conexao.execute("DROP TABLE IF EXISTS alunos")
    criar_tabelas(conexao)
    conexao.execute("""
        CREATE TABLE pagamentos (
            parcela_id INTEGER PRIMARY KEY REFERENCES parcelas(id),
            data_pagamento TEXT NOT NULL CHECK (data_pagamento IS date(data_pagamento)),
            valor_pago_centavos INTEGER NOT NULL CHECK (valor_pago_centavos > 0)
        )
    """)

    primeiro_mes = somar_meses(hoje.replace(day=1), -(MESES - 1))
    for aluno_id in range(1, QUANTIDADE_ALUNOS + 1):
        plano = "anual" if sorteio.random() < CHANCE_ANUAL else "mensal"
        conexao.execute(
            "INSERT INTO alunos (id, nome, email, plano) VALUES (?, ?, ?, ?)",
            (aluno_id, f"Aluno {aluno_id:03d}", f"aluno{aluno_id:03d}@verbo.test", plano),
        )
        # 60% ja eram alunos no inicio; os outros entram ao longo do ano.
        entrada = 0 if sorteio.random() < 0.60 else sorteio.randint(1, MESES - 1)
        dia = sorteio.choice(DIAS_VENCIMENTO)

        for mes in range(entrada, MESES):
            if mes > entrada and sorteio.random() < CHANCE_CANCELAR[plano]:
                break
            vencimento = somar_meses(primeiro_mes, mes).replace(day=dia)
            valor = PRECO_CENTAVOS[plano]
            pagamento = sortear_pagamento(sorteio, plano, vencimento)
            pago = pagamento is not None and pagamento <= hoje
            parcela_id = conexao.execute(
                """INSERT INTO parcelas (aluno_id, valor_centavos, vencimento, pago)
                   VALUES (?, ?, ?, ?)""",
                (aluno_id, valor, vencimento.isoformat(), int(pago)),
            ).lastrowid
            if pago:
                multa = calcular_multa(valor, (pagamento - vencimento).days)
                conexao.execute(
                    "INSERT INTO pagamentos VALUES (?, ?, ?)",
                    (parcela_id, pagamento.isoformat(), valor + multa),
                )
    conexao.commit()


if __name__ == "__main__":
    conexao = abrir_conexao(CAMINHO_HISTORICO)
    gerar_historico(conexao, date.today())
    total = conexao.execute("SELECT COUNT(*) FROM parcelas").fetchone()[0]
    conexao.close()
    print(f"Histórico gerado: {QUANTIDADE_ALUNOS} alunos e {total} parcelas.")
