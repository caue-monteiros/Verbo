"""Testes do historico e da exportacao. Usam banco em memoria e pasta temporaria."""
import csv
import sqlite3
import tempfile
import unittest

from datetime import date
from pathlib import Path

from historico import gerar_historico, somar_meses
from painel import exportar


def em_centavos(texto):
    return int(texto.replace(",", ""))


class TestePainel(unittest.TestCase):
    def setUp(self):
        self.conexao = sqlite3.connect(":memory:")
        self.conexao.execute("PRAGMA foreign_keys = ON")
        gerar_historico(self.conexao, date.today())

    def tearDown(self):
        self.conexao.close()

    def valor(self, consulta):
        return self.conexao.execute(consulta).fetchone()[0]

    def test_somar_meses_vira_o_ano(self):
        self.assertEqual(somar_meses(date(2026, 1, 1), -1), date(2025, 12, 1))
        self.assertEqual(somar_meses(date(2026, 12, 1), 1), date(2027, 1, 1))

    def test_mesma_semente_gera_os_mesmos_dados(self):
        antes = self.conexao.execute("SELECT * FROM parcelas").fetchall()
        gerar_historico(self.conexao, date.today())
        self.assertEqual(self.conexao.execute("SELECT * FROM parcelas").fetchall(), antes)

    def test_pagamentos_coerentes(self):
        self.assertEqual(
            self.valor("SELECT COUNT(*) FROM parcelas WHERE pago = 1"),
            self.valor("SELECT COUNT(*) FROM pagamentos"),
        )
        self.assertEqual(self.valor(
            "SELECT COUNT(*) FROM pagamentos WHERE data_pagamento > date('now', 'localtime')"
        ), 0)

    def test_csv_bate_com_o_banco_e_nao_tem_dado_pessoal(self):
        with tempfile.TemporaryDirectory() as pasta:
            exportar(self.conexao, Path(pasta))
            textos = {
                nome: (Path(pasta) / nome).read_text(encoding="utf-8-sig")
                for nome in ("alunos.csv", "parcelas.csv")
            }
        for texto in textos.values():
            self.assertNotIn("@", texto)
            self.assertNotIn("Aluno ", texto)

        linhas = list(csv.DictReader(textos["parcelas.csv"].splitlines(), delimiter=";"))
        self.assertEqual(len(linhas), self.valor("SELECT COUNT(*) FROM parcelas"))
        recebido = sum(em_centavos(l["valor_pago"]) for l in linhas if l["situacao"] == "paga")
        self.assertEqual(recebido, self.valor("SELECT SUM(valor_pago_centavos) FROM pagamentos"))
        atrasado = sum(em_centavos(l["valor"]) for l in linhas if l["situacao"] == "atrasada")
        self.assertEqual(atrasado, self.valor(
            """SELECT SUM(valor_centavos) FROM parcelas
               WHERE pago = 0 AND vencimento < date('now', 'localtime')"""
        ))
        for linha in linhas:
            self.assertEqual(linha["situacao"] == "atrasada", linha["faixa"] != "")


if __name__ == "__main__":
    unittest.main()
