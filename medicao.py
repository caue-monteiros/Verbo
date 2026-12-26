"""Compara o tempo na mao (estimativa) com o tempo medido da automacao.

Usa um banco em memoria e uma pasta temporaria: nada do projeto e alterado.
"""
import sqlite3
import tempfile
import time

from pathlib import Path

from conexao import criar_tabelas
from regua import buscar_fila, montar_mensagem, salvar_csv

# Estimativa da minha experiencia no pos-vendas: conferir atraso, calcular multa e escrever.
MINUTOS_NA_MAO = 10


def medir(quantidade):
    conexao = sqlite3.connect(":memory:")
    criar_tabelas(conexao)
    conexao.execute("INSERT INTO alunos VALUES (1, 'Ana Prado', 'ana@verbo.test', 'anual')")
    for numero in range(quantidade):
        dias = numero % 90 + 1
        conexao.execute(
            """INSERT INTO parcelas (aluno_id, valor_centavos, vencimento)
               VALUES (1, 20451, date('now', 'localtime', ?))""",
            (f"{-dias} days",),
        )

    with tempfile.TemporaryDirectory() as pasta:
        inicio = time.perf_counter()
        fila = buscar_fila(conexao)
        for item in fila:
            montar_mensagem(item)
        salvar_csv(fila, Path(pasta))
        duracao = time.perf_counter() - inicio
    conexao.close()
    return len(fila), duracao


if __name__ == "__main__":
    for quantidade in (7, 100, 1000):
        processadas, segundos = medir(quantidade)
        horas, minutos = divmod(processadas * MINUTOS_NA_MAO, 60)
        print(f"{processadas} parcelas: na mão {horas}h{minutos:02d} (estimativa), "
              f"automação {segundos:.3f}s (medido)")
