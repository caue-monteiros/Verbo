"""Recria o cobranca.db do zero, so com dados ficticios.

Os vencimentos sao relativos a hoje, entao sempre ha parcelas em todas as faixas.
"""
from conexao import abrir_conexao, criar_tabelas

ALUNOS = [
    # (id, nome, email, plano)
    (1, "Ana Prado", "ana@verbo.test", "anual"),
    (2, "Bruno Leal", "bruno@verbo.test", "mensal"),
    (3, "Carla Nunes", "carla@verbo.test", "anual"),
    (4, "Diego Rocha", "diego@verbo.test", "mensal"),
    (5, "Elisa Maia", "elisa@verbo.test", "mensal"),
    (6, "Fabio Teles", "fabio@verbo.test", "anual"),
]

PARCELAS = [
    # (aluno_id, valor_centavos, dias_de_atraso, pago)
    (1, 20451, -10, 0),  # ainda nao venceu
    (1, 20451, 0, 0),    # vence hoje: fora da regua
    (2, 24060, 1, 0),    # bordas de cada faixa
    (3, 20451, 5, 0),
    (4, 24060, 6, 0),
    (5, 24060, 30, 0),
    (6, 20451, 31, 0),
    (2, 24060, 60, 0),
    (4, 24060, 61, 0),
    (3, 20451, 45, 1),   # atrasou, mas ja foi paga: fora da regua
]


def recriar_banco(conexao):
    # parcelas sai primeiro, porque aponta para alunos.
    conexao.execute("DROP TABLE IF EXISTS parcelas")
    conexao.execute("DROP TABLE IF EXISTS alunos")
    criar_tabelas(conexao)

    conexao.executemany(
        "INSERT INTO alunos (id, nome, email, plano) VALUES (?, ?, ?, ?)", ALUNOS
    )
    for aluno_id, valor_centavos, dias, pago in PARCELAS:
        conexao.execute(
            """INSERT INTO parcelas (aluno_id, valor_centavos, vencimento, pago)
               VALUES (?, ?, date('now', 'localtime', ?), ?)""",
            (aluno_id, valor_centavos, f"{-dias} days", pago),
        )
    conexao.commit()


if __name__ == "__main__":
    conexao = abrir_conexao()
    recriar_banco(conexao)
    conexao.close()
    print(f"Banco recriado: {len(ALUNOS)} alunos e {len(PARCELAS)} parcelas.")
