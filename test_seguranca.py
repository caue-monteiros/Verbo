"""Testes das protecoes: leitura sem escrita, CSV seguro, descarte e log sem dados."""
import sqlite3
import tempfile
import unittest

from datetime import date
from pathlib import Path
from unittest import mock

import rotina

from carga import recriar_banco
from conexao import abrir_conexao, abrir_leitura
from regua import buscar_fila, proteger_celula, salvar_csv


class TesteSeguranca(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.banco = self.pasta / "teste.db"
        conexao = abrir_conexao(self.banco)
        recriar_banco(conexao)
        conexao.close()

    def test_leitura_nao_grava(self):
        conexao = abrir_leitura(self.banco)
        self.addCleanup(conexao.close)
        self.assertEqual(len(buscar_fila(conexao)), 7)
        with self.assertRaises(sqlite3.OperationalError):
            conexao.execute("DELETE FROM parcelas WHERE id = 1")

    def test_leitura_nao_cria_banco(self):
        ausente = self.pasta / "ausente.db"
        with self.assertRaises(sqlite3.OperationalError):
            abrir_leitura(ausente)
        self.assertFalse(ausente.exists())

    def test_sql_injection_vira_texto(self):
        nome = "Ana'); DROP TABLE alunos; --"
        conexao = abrir_conexao(self.banco)
        self.addCleanup(conexao.close)
        conexao.execute(
            "INSERT INTO alunos (id, nome, email, plano) VALUES (?, ?, ?, ?)",
            (99, nome, "ana@verbo.test", "anual"),
        )
        salvo = conexao.execute("SELECT nome FROM alunos WHERE id = ?", (99,)).fetchone()[0]
        self.assertEqual(salvo, nome)

    def test_formula_no_csv_vira_texto(self):
        for perigoso in ("=1+1", "+1", "-1", "@SUM(A1)", "\t=1"):
            self.assertEqual(proteger_celula(perigoso), "'" + perigoso)
        self.assertEqual(proteger_celula("Ana Prado"), "Ana Prado")

        conexao = abrir_leitura(self.banco)
        self.addCleanup(conexao.close)
        fila = buscar_fila(conexao)
        fila[0]["nome"] = "=1+1"
        texto = salvar_csv(fila, self.pasta).read_text(encoding="utf-8-sig")
        self.assertIn(";'=1+1;", texto)

    def test_descarte_so_apaga_fila_antiga(self):
        hoje = date(2026, 12, 26)
        ficam = ["fila_2026-12-26.csv", "fila_2026-11-26.csv", "fila_minha.csv", "outro.csv"]
        for nome in ficam + ["fila_2026-11-25.csv"]:
            (self.pasta / nome).touch()
        self.assertEqual(rotina.apagar_filas_antigas(hoje, self.pasta), 1)
        self.assertEqual({c.name for c in self.pasta.glob("*.csv")}, set(ficam))

    def test_log_de_erro_nao_leva_dados(self):
        with mock.patch.object(rotina, "executar", side_effect=ValueError("Ana ana@verbo.test")), \
             mock.patch.object(rotina, "registrar") as registrar:
            self.assertEqual(rotina.main(), 1)
        registrar.assert_called_once_with("ERRO ValueError")


if __name__ == "__main__":
    unittest.main()
