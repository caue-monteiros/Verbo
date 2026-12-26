"""Rotina diaria: gera o CSV da regua e registra a execucao em saida/rotina.log.

Feita para rodar sem ninguem olhando, pelo Agendador de Tarefas do Windows.
O log nunca guarda nome, e-mail ou valor por aluno.
"""
import sys
import time

from datetime import date, datetime, timedelta

from conexao import CAMINHO_BANCO, abrir_leitura
from regua import PASTA_SAIDA, buscar_fila, salvar_csv


DIAS_GUARDADOS = 30


def apagar_filas_antigas(hoje, pasta=PASTA_SAIDA):
    """LGPD: a fila tem nomes, entao so fica guardada enquanto e util."""
    limite = hoje - timedelta(days=DIAS_GUARDADOS)
    apagadas = 0
    for caminho in pasta.glob("fila_*.csv"):
        try:
            dia = date.fromisoformat(caminho.stem.removeprefix("fila_"))
        except ValueError:
            continue  # nao foi a rotina que criou: nao mexe
        if dia < limite:
            caminho.unlink()
            apagadas += 1
    return apagadas


def registrar(texto, pasta=PASTA_SAIDA):
    pasta.mkdir(exist_ok=True)
    momento = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(pasta / "rotina.log", "a", encoding="utf-8") as arquivo:
        arquivo.write(f"{momento} {texto}\n")


def executar():
    if not CAMINHO_BANCO.exists():
        raise FileNotFoundError("cobranca.db")
    conexao = abrir_leitura()
    try:
        fila = buscar_fila(conexao)
    finally:
        conexao.close()
    salvar_csv(fila)
    return len(fila), apagar_filas_antigas(date.today())


def main():
    inicio = time.perf_counter()
    try:
        quantidade, apagadas = executar()
    except Exception as erro:
        # So o tipo do erro: a mensagem completa poderia trazer dados.
        registrar(f"ERRO {type(erro).__name__}")
        return 1
    duracao = time.perf_counter() - inicio
    registrar(f"OK {quantidade} parcelas em {duracao:.2f}s, {apagadas} filas antigas apagadas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
