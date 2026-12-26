"""Regua de cobranca: gera a fila do dia, as mensagens e o relatorio CSV.

Nada e enviado: as mensagens so aparecem na tela.
"""
import csv

from datetime import date
from pathlib import Path

from conexao import CAMINHO_BANCO, abrir_leitura

PASTA_SAIDA = Path(__file__).parent / "saida"
LIMITE_DIAS_MULTA = 30
PERCENTUAL_MULTA = 2

# date(...) dos dois lados compara dia com dia; 'localtime' evita o erro do UTC a noite.
CONSULTA_REGUA = """
    WITH abertas AS (
        SELECT
            parcelas.id AS parcela_id,
            alunos.nome AS nome,
            alunos.plano AS plano,
            parcelas.valor_centavos AS valor_centavos,
            parcelas.vencimento AS vencimento,
            CAST(julianday(date('now', 'localtime'))
                 - julianday(parcelas.vencimento) AS INTEGER) AS atraso
        FROM parcelas
        JOIN alunos ON alunos.id = parcelas.aluno_id
        WHERE parcelas.pago = 0
    )
    SELECT
        parcela_id, nome, plano, valor_centavos, vencimento, atraso,
        CASE
            WHEN atraso <= 5 THEN 'lembrete'
            WHEN atraso <= 30 THEN 'cobranca'
            WHEN atraso <= 60 THEN 'prioridade'
            ELSE 'risco'
        END AS faixa
    FROM abertas
    WHERE atraso > 0
    ORDER BY atraso DESC, parcela_id
"""


def calcular_multa(valor_centavos, atraso):
    if atraso <= LIMITE_DIAS_MULTA:
        return 0
    # Somar 50 antes de dividir por 100 arredonda meio centavo para cima, sem float.
    return (valor_centavos * PERCENTUAL_MULTA + 50) // 100


def formatar_centavos(centavos):
    return f"{centavos // 100},{centavos % 100:02d}"


def proteger_celula(texto):
    # O Excel executa texto que comeca com estes sinais; o apostrofo faz virar texto comum.
    if texto.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + texto
    return texto


def buscar_fila(conexao):
    fila = []
    for linha in conexao.execute(CONSULTA_REGUA):
        parcela_id, nome, plano, valor, vencimento, atraso, faixa = linha
        multa = calcular_multa(valor, atraso)
        fila.append({
            "parcela_id": parcela_id,
            "nome": nome,
            "plano": plano,
            "vencimento": vencimento,
            "atraso": atraso,
            "faixa": faixa,
            "valor": valor,
            "multa": multa,
            "total": valor + multa,
        })
    return fila


def montar_mensagem(item):
    primeiro_nome = item["nome"].split()[0]
    total = f"R$ {formatar_centavos(item['total'])}"
    vencimento = date.fromisoformat(item["vencimento"]).strftime("%d/%m/%Y")

    if item["faixa"] == "lembrete":
        return (f"Oi, {primeiro_nome}! Sua parcela de {total} venceu em {vencimento}. "
                "Se já pagou, pode desconsiderar.")
    if item["faixa"] == "cobranca":
        link = f"https://pagar.verbo.test/parcela/{item['parcela_id']}"
        return (f"Oi, {primeiro_nome}. A parcela de {total}, vencida em {vencimento}, "
                f"está em aberto. Pague por aqui: {link}")
    if item["faixa"] == "prioridade":
        return (f"Oi, {primeiro_nome}. A parcela vencida em {vencimento} está em {total}, "
                "já com multa. Podemos combinar uma forma de pagamento?")
    return (f"Oi, {primeiro_nome}. A parcela vencida em {vencimento} está em {total}, "
            "já com multa, e seu plano corre risco de cancelamento. "
            "Fale com a gente para resolver.")


def salvar_csv(fila, pasta=PASTA_SAIDA):
    pasta.mkdir(exist_ok=True)
    caminho = pasta / f"fila_{date.today().isoformat()}.csv"
    # utf-8-sig e ponto e virgula: o Excel em portugues abre direto, com acentos.
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["parcela_id", "nome", "plano", "vencimento", "atraso",
                           "faixa", "valor", "multa", "total"])
        for item in fila:
            escritor.writerow([
                item["parcela_id"], proteger_celula(item["nome"]), item["plano"], item["vencimento"],
                item["atraso"], item["faixa"], formatar_centavos(item["valor"]),
                formatar_centavos(item["multa"]), formatar_centavos(item["total"]),
            ])
    return caminho


def mostrar_fila(fila):
    print(f"Fila do dia: {len(fila)} parcelas")
    for item in fila:
        print(f"\n[{item['faixa']}] parcela {item['parcela_id']}, {item['atraso']} dia(s)")
        print(f"  {montar_mensagem(item)}")
    total = sum(item["total"] for item in fila)
    print(f"\nTotal a recuperar: R$ {formatar_centavos(total)}")


if __name__ == "__main__":
    if not CAMINHO_BANCO.exists():
        raise SystemExit("Rode primeiro: python carga.py")
    conexao = abrir_leitura()
    fila = buscar_fila(conexao)
    conexao.close()

    mostrar_fila(fila)
    print(f"Relatório salvo em: {salvar_csv(fila)}")
