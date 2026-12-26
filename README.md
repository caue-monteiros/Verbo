# Verbo: cobrança automática para uma escola de idiomas

Sistema que calcula quem está em atraso, aplica a multa, escreve a mensagem de cada aluno e mostra a inadimplência num painel. Roda sozinho todo dia.

A Verbo é uma escola online **fictícia**. As regras vêm da minha experiência no pós-vendas de uma edtech, onde trabalho desde 2023 com cobrança, cancelamentos e negociação. Nenhum dado real de aluno ou empresa entra aqui.

**Python · SQL (SQLite) · Power BI · Git**

![Painel no Power BI com receita por mês, inadimplência por plano e valor em atraso por faixa](imagens/painel.jpg)

## Resultado

Preparar a cobrança de uma parcela na mão (conferir o atraso, calcular a multa e escrever a mensagem) leva uns 10 minutos.

| Parcelas na fila | Na mão (estimativa) | Automação (medido) |
|---|---|---|
| 7 | 1h10 | menos de 1 segundo |
| 100 | 16h40 | menos de 1 segundo |
| 1000 | 166h40 | menos de 1 segundo |

O tempo na mão é uma estimativa minha, não uma cronometragem. A conta cobre só a preparação: enviar, revisar e negociar continuam com uma pessoa. Para repetir a medição: `python medicao.py`.

## Como funciona

```mermaid
flowchart LR
    A[(cobranca.db)] --> B[Régua diária]
    B --> C[Fila do dia em CSV]
    B --> D[Mensagens na tela]
    E[(historico.db)] --> F[Exportação sem nome nem e-mail]
    F --> G[Painel no Power BI]
```

A régua classifica cada parcela em aberto pelo atraso, calculado a partir do vencimento:

| Atraso | Faixa | Ação | Multa |
|---|---|---|---|
| 1 a 5 dias | lembrete | lembrete gentil | não |
| 6 a 30 dias | cobrança | link de pagamento (fictício) | não |
| 31 a 60 dias | prioridade | contato direto e negociação | 2% |
| mais de 60 dias | risco | risco de cancelamento | 2% |

Nenhuma mensagem é enviada: o sistema prepara, e uma pessoa decide.

No painel, a inadimplência é o valor vencido e não pago, dividido por tudo o que já venceu. A diferença entre os planos foi definida por mim ao gerar os dados, então não é uma descoberta sobre alunos reais.

## Decisões técnicas

- **Vencimento no lugar de dias de atraso.** Um número de dias digitado à mão fica errado no dia seguinte. A data não.
- **Dinheiro em centavos inteiros**, com arredondamento explícito, para não perder centavos com número decimal.
- **O banco recusa dado inválido.** Data que não existe, valor zero ou parcela sem aluno param na entrada, em vez de sumir da régua sem aviso.
- **Bordas testadas.** Os 18 testes automáticos cobrem 0, 1, 5, 6, 30, 31, 60 e 61 dias, a multa, os CSVs e as proteções de segurança.
- **Números do painel conferidos** contra o cálculo em Python.

## Segurança e privacidade

- Só dados fictícios, com e-mails no domínio reservado `verbo.test`. O painel não recebe nome nem e-mail.
- A régua e o painel abrem o banco só para leitura, e a tarefa diária roda sem permissão de administrador.
- Valores entram no SQL sempre com `?`, contra SQL injection, e nomes não viram fórmula ao abrir o CSV no Excel.
- As filas, que têm nomes, são apagadas depois de 30 dias. O log não guarda dados de alunos.
- Uma trava de commit recusa bancos, relatórios, `.env`, senhas, tokens e e-mails fora do `verbo.test`. Ela ajuda, mas não reconhece todo tipo de segredo.

## Como rodar

Precisa só do Python 3, sem instalar bibliotecas.

    python carga.py       # cria o banco com dados fictícios (apaga o anterior)
    python regua.py       # mostra a fila do dia e salva o CSV em saida/
    python -m unittest    # roda os testes

Para o painel, com o Power BI Desktop instalado:

    python historico.py   # gera 12 meses fictícios (apaga os anteriores)
    python painel.py      # exporta os CSVs e mostra os números para conferir

Depois, abra `powerbi/Verbo.pbip` e clique em **Atualizar**.

<details>
<summary>Rodar todo dia no Windows e ligar a trava de commit</summary>

O `rotina.py` gera o CSV e anota cada execução em `saida/rotina.log`. No meu computador, o Agendador de Tarefas roda esse arquivo às 9h, na tarefa `Verbo - regua diaria`. Para pausar, religar ou apagar, no PowerShell:

    Disable-ScheduledTask -TaskName "Verbo - regua diaria"
    Enable-ScheduledTask -TaskName "Verbo - regua diaria"
    Unregister-ScheduledTask -TaskName "Verbo - regua diaria"

Para ligar a trava de commit numa cópia nova do repositório:

    git config core.hooksPath .githooks

</details>

## Arquivos

| Arquivo | O que faz |
|---|---|
| [regua.py](regua.py) | consulta SQL da régua, multa, mensagens e CSV |
| [rotina.py](rotina.py) | execução diária, com log e descarte de filas antigas |
| [conexao.py](conexao.py) e [carga.py](carga.py) | banco, tabelas e dados fictícios da régua |
| [historico.py](historico.py) e [painel.py](painel.py) | 12 meses fictícios e exportação para o painel |
| [powerbi/](powerbi) | painel em formato de projeto, com cada mudança visível no Git |
| [medicao.py](medicao.py) | comparação de tempo |
| `test_*.py` | testes automáticos |

## Como o projeto cresceu

Comecei como iniciante em programação e deixei as primeiras versões no repositório, porque elas mostram o caminho:

1. [aluno.py](aluno.py): cadastro de turma, com funções, listas e dicionários.
2. [cobranca.py](cobranca.py): a primeira régua, com `Decimal` para dinheiro.
3. [banco.py](banco.py): a mesma régua com SQL, usando `INSERT`, `SELECT`, `WHERE`, `COUNT` e `SUM`.
4. A automação e o painel descritos acima, construídos com ajuda de IA (Claude): eu defini as regras de negócio e aprovei cada etapa.

Os exercícios que fiz para fixar cada conceito estão em [exercicios/](exercicios).
