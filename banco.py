import sqlite3

conexao = sqlite3.connect("verbo.db")

conexao.execute("""CREATE TABLE IF NOT EXISTS parcelas (nome TEXT, valor_centavos INTEGER, dias INTEGER)""")

conexao.commit()
conexao.close()
print("Tabela parcelas pronta.")