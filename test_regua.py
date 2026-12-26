"""Testes da regua. Usam um banco em memoria: o cobranca.db nao e tocado."""
import csv
import sqlite3
import tempfile
import unittest

from pathlib import Path

from carga import recriar_banco
from conexao import criar_tabelas
from regua import buscar_fila, calcular_multa, montar_mensagem, salvar_csv


class TesteRegua(unittest.TestCase):
    def setUp(self):
        self.conexao = sqlite3.connect(":memory:")
        self.conexao.execute("PRAGMA foreign_keys = ON")
        criar_tabelas(self.conexao)
        self.conexao.execute(
            "INSERT INTO alunos VALUES (1, 'Ana Prado', 'ana@verbo.test', 'anual')"
        )

    def tearDown(self):
        self.conexao.close()

    def inserir(self, dias, pago=0):
        self.conexao.execute(
            """INSERT INTO parcelas (aluno_id, valor_centavos, vencimento, pago)
               VALUES (1, 20451, date('now', 'localtime', ?), ?)""",
            (f"{-dias} days", pago),
        )

    def test_bordas_das_faixas(self):
        esperado = {
            1: "lembrete", 5: "lembrete", 6: "cobranca", 30: "cobranca",
            31: "prioridade", 60: "prioridade", 61: "risco",
        }
        for dias in esperado:
            self.inserir(dias)
        resultado = {item["atraso"]: item["faixa"] for item in buscar_fila(self.conexao)}
        self.assertEqual(resultado, esperado)

    def test_fora_da_regua(self):
        self.inserir(-1)
        self.inserir(0)
        self.inserir(45, pago=1)
        self.assertEqual(buscar_fila(self.conexao), [])

    def test_fila_comeca_pelo_maior_atraso(self):
        for dias in (6, 61, 1, 31):
            self.inserir(dias)
        atrasos = [item["atraso"] for item in buscar_fila(self.conexao)]
        self.assertEqual(atrasos, [61, 31, 6, 1])

    def test_multa(self):
        self.assertEqual(calcular_multa(20451, 30), 0)
        self.assertEqual(calcular_multa(20451, 31), 409)  # 409,02
        self.assertEqual(calcular_multa(1025, 31), 21)    # 20,5 sobe para 21
        self.assertEqual(calcular_multa(1024, 31), 20)    # 20,48 desce para 20

    def test_banco_recusa_dados_invalidos(self):
        comando = "INSERT INTO parcelas (aluno_id, valor_centavos, vencimento) VALUES (?, ?, ?)"
        invalidos = [
            (999, 20451, "2026-12-26"),
            (1, 20451, "26/12/2026"),
            (1, 20451, "2026-02-30"),
            (1, 0, "2026-12-26"),
        ]
        for dados in invalidos:
            with self.subTest(dados=dados), self.assertRaises(sqlite3.IntegrityError):
                self.conexao.execute(comando, dados)

    def test_mensagem_so_com_o_necessario(self):
        for dias in (1, 6, 31, 61):
            self.inserir(dias)
        for item in buscar_fila(self.conexao):
            mensagem = montar_mensagem(item)
            self.assertIn("Ana", mensagem)
            self.assertNotIn("Prado", mensagem)
            self.assertNotIn("@", mensagem)

    def test_carga_pode_rodar_de_novo(self):
        recriar_banco(self.conexao)
        recriar_banco(self.conexao)
        total = self.conexao.execute("SELECT COUNT(*) FROM parcelas").fetchone()[0]
        self.assertEqual(total, 10)
        self.assertEqual(len(buscar_fila(self.conexao)), 7)

    def test_csv(self):
        self.inserir(31)
        with tempfile.TemporaryDirectory() as pasta:
            caminho = salvar_csv(buscar_fila(self.conexao), Path(pasta))
            with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
                linhas = list(csv.DictReader(arquivo, delimiter=";"))
        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]["faixa"], "prioridade")
        self.assertEqual(linhas[0]["total"], "208,60")


if __name__ == "__main__":
    unittest.main()
