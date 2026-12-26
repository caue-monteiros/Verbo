import sqlite3

from pathlib import Path

CAMINHO_BANCO = Path(__file__).parent / "cobranca.db"


def abrir_conexao(caminho=CAMINHO_BANCO):
    conexao = sqlite3.connect(caminho)
    # O SQLite so confere a chave estrangeira se isto for ligado em toda conexao.
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def abrir_leitura(caminho=CAMINHO_BANCO):
    # Menor privilegio: quem so consulta nao consegue gravar nem criar banco vazio.
    conexao = sqlite3.connect(f"{Path(caminho).resolve().as_uri()}?mode=ro", uri=True)
    return conexao


def criar_tabelas(conexao):
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS alunos (
            id INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            email TEXT NOT NULL,
            plano TEXT NOT NULL CHECK (plano IN ('anual', 'mensal'))
        )
    """)
    # vencimento IS date(vencimento): so aceita data real no formato AAAA-MM-DD.
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS parcelas (
            id INTEGER PRIMARY KEY,
            aluno_id INTEGER NOT NULL REFERENCES alunos(id),
            valor_centavos INTEGER NOT NULL CHECK (valor_centavos > 0),
            vencimento TEXT NOT NULL CHECK (vencimento IS date(vencimento)),
            pago INTEGER NOT NULL DEFAULT 0 CHECK (pago IN (0, 1))
        )
    """)
