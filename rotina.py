"""Rotina diaria: gera o CSV da regua e registra a execucao em saida/rotina.log.

Feita para rodar sem ninguem olhando, pelo Agendador de Tarefas do Windows.
O log nunca guarda nome, e-mail ou valor por aluno.
"""
import sys
import time

from datetime import datetime

from conexao import CAMINHO_BANCO, abrir_conexao
from regua import PASTA_SAIDA, buscar_fila, salvar_csv


def registrar(texto, pasta=PASTA_SAIDA):
    pasta.mkdir(exist_ok=True)
    momento = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(pasta / "rotina.log", "a", encoding="utf-8") as arquivo:
        arquivo.write(f"{momento} {texto}\n")


def executar():
    # Sem esta conferencia, o SQLite criaria um banco vazio e o erro passaria batido.
    if not CAMINHO_BANCO.exists():
        raise FileNotFoundError("cobranca.db")
    conexao = abrir_conexao()
    try:
        fila = buscar_fila(conexao)
    finally:
        conexao.close()
    salvar_csv(fila)
    return len(fila)


def main():
    inicio = time.perf_counter()
    try:
        quantidade = executar()
    except Exception as erro:
        # So o tipo do erro: a mensagem completa poderia trazer dados.
        registrar(f"ERRO {type(erro).__name__}")
        return 1
    duracao = time.perf_counter() - inicio
    registrar(f"OK {quantidade} parcelas em {duracao:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
