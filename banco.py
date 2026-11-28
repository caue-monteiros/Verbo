import sqlite3

from decimal import Decimal, InvalidOperation
from pathlib import Path

LIMITE_DIAS = 30
CAMINHO_BANCO = Path(__file__).parent / "verbo.db"

def ler_nome(pergunta):
    while True:
        nome = input(pergunta).strip()
        if nome != "":
            return nome
        print("Insira algum nome.")

def ler_valor(pergunta):
    while True:
        try:
            valor = Decimal(input(pergunta).strip().replace(",", "."))
            if valor.is_finite():
                return valor
        except InvalidOperation:
            pass
        print("Valor inválido. Digite um número, ex: 89.90")

def ler_inteiro(pergunta):
    while True:
        try:
            return int(input(pergunta))
        except ValueError:
            print("Valor inválido. Digite um número inteiro, ex: 15")

conexao = sqlite3.connect(CAMINHO_BANCO)

conexao.execute("""CREATE TABLE IF NOT EXISTS parcelas (nome TEXT, valor_centavos INTEGER, dias INTEGER)""")

while True:
    nome = ler_nome("Nome do aluno: ")
    valor = ler_valor("Valor da parcela: ")
    dias = ler_inteiro("Dias de atraso: ")
    valor_centavos = int(valor * 100)
    conexao.execute(
        "INSERT INTO parcelas (nome, valor_centavos, dias) VALUES (?, ?, ?)",
        (nome, valor_centavos, dias)
    )
    continuar = input("Cadastrar outra? (s/n): ").strip().lower()
    if continuar != "s":
        break

linhas = conexao.execute("SELECT nome, valor_centavos, dias FROM parcelas").fetchall()
for nome, centavos, dias in linhas:
    print(f"- {nome}: R$ {Decimal(centavos) / 100:.2f} ({dias} dias)")

quantidade, total_centavos = conexao.execute(
        "SELECT COUNT(*), COALESCE(SUM(valor_centavos), 0) FROM parcelas"
).fetchone()
print(f"Parcelas cadastradas: {quantidade}")
print(f"Total a recuperar: R$ {Decimal(total_centavos) / 100:.2f}")

print(f"Prioridade (mais de {LIMITE_DIAS} dias):")
prioridade = conexao.execute(
    "SELECT nome, valor_centavos, dias FROM parcelas WHERE dias > ?",
    (LIMITE_DIAS,)
).fetchall()
for nome, centavos, dias in prioridade:
    print(f"- {nome}: R$ {Decimal(centavos) / 100:.2f} ({dias} dias)")

total_prioridade_centavos = conexao.execute(
        "SELECT COALESCE(SUM(valor_centavos), 0) FROM parcelas WHERE dias > ?",
    (LIMITE_DIAS,)
).fetchone()[0]
print(f"Total prioridade: R$ {Decimal(total_prioridade_centavos) / 100:.2f}")

conexao.commit()
conexao.close()
print("Tabela parcelas pronta.")