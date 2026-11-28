import sqlite3

conexao = sqlite3.connect("verbo.db")

conexao.execute("""CREATE TABLE IF NOT EXISTS parcelas (nome TEXT, valor_centavos INTEGER, dias INTEGER)""")

linhas = conexao.execute("SELECT nome, valor_centavos, dias FROM parcelas").fetchall()
for linha in linhas:
    print(linha)

conexao.commit()
conexao.close()
print("Tabela parcelas pronta.")