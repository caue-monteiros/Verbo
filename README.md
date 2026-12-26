# Verbo

A Verbo é uma escola de idiomas online fictícia que criei para praticar. Ela imita a operação de uma edtech de verdade: planos, mensalidades, descontos e cobrança, sem usar dados reais de nenhuma empresa.

## Por que este repositório existe

Trabalho desde 2023 no pós-vendas de uma edtech, lidando com cobrança, cancelamentos e negociação com alunos. Estou migrando para tecnologia, e aqui construo, passo a passo, ferramentas que resolvem problemas reais de uma operação como essa: dados entrando, regras de negócio aplicadas, resultados que dá para medir.

## Resultado: tempo economizado

Preparar a cobrança de uma parcela na mão (conferir o atraso, calcular a multa e escrever a mensagem) leva uns 10 minutos, pela minha experiência no pós-vendas. A régua faz a mesma preparação assim:

| Parcelas na fila | Na mão (estimativa) | Automação (medido) |
|---|---|---|
| 7 | 1h10 | menos de 1 segundo |
| 100 | 16h40 | menos de 1 segundo |
| 1000 | 166h40 | menos de 1 segundo |

O tempo na mão é uma estimativa, não uma cronometragem. A conta cobre só a preparação: enviar a mensagem, revisar os casos e negociar continuam com uma pessoa. Para repetir a medição: `python medicao.py`.

## Painel

![Painel no Power BI com receita por mês, inadimplência por plano e valor em atraso por faixa](imagens/painel.jpg)

Os dados são fictícios. A inadimplência é o valor vencido e não pago, dividido por tudo o que já venceu.

## O que já funciona

- **aluno.py**: cadastra uma turma inteira. Para cada aluno, pergunta nome, plano, mensalidade e meses pagos, aplica 15% de desconto no plano anual e guarda tudo numa ficha. No fim, mostra quantos alunos foram cadastrados, o total da turma e o total separado por plano (anual e mensal). O código é organizado em funções: `cadastrar_turma()` faz o cadastro e devolve a turma, e `mostrar_resumo(turma)` recebe a turma e mostra o resumo.
- **cobranca.py**: régua de cobrança. Cadastra parcelas em atraso (aluno, valor e dias de atraso), aplica multa de 2% nas parcelas com mais de 30 dias e mostra o total a recuperar e um bloco de **Prioridade** só com as parcelas mais atrasadas.
- **banco.py**: a régua de cobrança com banco de dados SQLite. Cada parcela vira uma linha da tabela `parcelas` (o dinheiro é guardado em centavos inteiros, sem erro de arredondamento) e continua salva depois que o programa fecha. A Prioridade é uma consulta com `WHERE`, e a quantidade e os totais saem de `COUNT` e `SUM`, sem laço no Python. O arquivo do banco (`verbo.db`) é criado ao lado do `banco.py` e não vai para o GitHub.
- **regua.py**: automação da cobrança. Calcula o atraso a partir da data de vencimento, classifica cada parcela em aberto, aplica a multa e gera a fila do dia, a mensagem de cada aluno e um relatório CSV na pasta `saida/`. Nenhuma mensagem é enviada: elas só aparecem na tela.

  | Atraso | Faixa | Ação |
  |---|---|---|
  | 1 a 5 dias | lembrete | lembrete gentil |
  | 6 a 30 dias | cobranca | cobrança com link de pagamento (fictício) |
  | 31 a 60 dias | prioridade | contato direto e negociação, com multa de 2% |
  | mais de 60 dias | risco | risco de cancelamento, com multa de 2% |

- **conexao.py** e **carga.py**: o primeiro abre o banco `cobranca.db` e cria as tabelas `alunos` e `parcelas`; o segundo recria o banco com dados fictícios e vencimentos relativos a hoje, para sempre haver parcelas em todas as faixas.
- **rotina.py**: roda a régua sem ninguém olhando. Gera o CSV do dia e anota cada execução em `saida/rotina.log` (sucesso ou erro, quantidade e duração), sem dados de alunos.
- **historico.py** e **painel.py**: o primeiro gera 12 meses fictícios de parcelas de 100 alunos, num banco separado (`historico.db`); o segundo exporta os CSVs para o Power BI, sem nome nem e-mail, e mostra a receita por mês e a inadimplência por plano. As taxas de atraso são inventadas por mim no `historico.py`, então a diferença entre os planos não é uma descoberta.
- **powerbi/**: o painel, salvo como projeto do Power BI (PBIP, em arquivos de texto, para o Git mostrar cada mudança). Os dados não vão junto: cada pessoa gera os seus.
- **test_regua.py** e **test_painel.py**: testes automáticos das bordas de cada faixa, da multa, das regras do banco e dos CSVs.
- **test_seguranca.py**: testes das proteções descritas em [Segurança e privacidade](#segurança-e-privacidade).
- Entradas protegidas: o programa não quebra se o aluno digitar letras no valor, aceita vírgula ou ponto e repete a pergunta até receber um plano válido.
- **exercicios/**: exercícios de fixação resolvidos (condições, laços, tratamento de erros e estrutura de programas), um arquivo por tema.

## Como rodar

    python aluno.py
    python cobranca.py
    python banco.py

Automação da cobrança (o `carga.py` apaga e recria o `cobranca.db`):

    python carga.py
    python regua.py

Rotina diária, que no meu computador roda às 9h pelo Agendador de Tarefas do Windows (tarefa `Verbo - regua diaria`):

    python rotina.py

Para pausar, religar ou apagar a tarefa, no PowerShell:

    Disable-ScheduledTask -TaskName "Verbo - regua diaria"
    Enable-ScheduledTask -TaskName "Verbo - regua diaria"
    Unregister-ScheduledTask -TaskName "Verbo - regua diaria"

Dados do painel (o `historico.py` apaga e recria o `historico.db`):

    python historico.py
    python painel.py

Depois, abra `powerbi/Verbo.pbip` no Power BI Desktop e clique em **Atualizar**. O `painel.py` já grava no projeto a pasta dos CSVs, num arquivo que fica fora do Git.

Testes:

    python -m unittest

## Segurança e privacidade

- **Só dados fictícios**, com e-mails no domínio reservado `verbo.test`. Os CSVs do painel não levam nome nem e-mail.
- **SQL injection**: valores sempre com `?`, nunca montados no texto do SQL.
- **Menor privilégio**: a régua, a rotina e o painel abrem o banco só para leitura, e a tarefa agendada roda sem permissão de administrador.
- **Fórmulas no CSV**: nome que comece com `=`, `+`, `-` ou `@` vira texto comum, para o Excel não executar.
- **Descarte**: a rotina apaga as filas com mais de 30 dias, porque elas têm nomes. O log não guarda dados de alunos.
- **Trava de commit**: um hook do Git recusa bancos, relatórios, `.env`, senhas, tokens e e-mails fora do `verbo.test`. Ele ajuda, mas não reconhece todo tipo de segredo. Para ligar em cada cópia do repositório:

      git config core.hooksPath .githooks

- **Sem bibliotecas externas**: só a biblioteca padrão do Python, então não há dependência de terceiros para vigiar.

## O que aprendi construindo

- Variáveis e tipos de dado (texto, número inteiro e número decimal)
- Entrada de dados com `input()` e conversão de tipos com `int()` e `float()`
- Regras de negócio com `if`
- Padronização de texto com `.strip()` e `.lower()`
- Arredondamento de valores em dinheiro com `round()`
- Dinheiro com `Decimal` (sem os erros de arredondamento do `float`) e arredondamento de centavos com `quantize`
- Constantes com nome (`LIMITE_DIAS`, `PERCENTUAL_MULTA`) no lugar de números soltos no código
- Laços com `while` e `for`, validação de entrada com `try/except`
- Funções com parâmetros e `return`, para não repetir código
- Organização do programa em funções (uma que devolve dados, outra que recebe e mostra), com o programa principal no fim do arquivo
- Listas e dicionários: cada aluno vira uma ficha, e a turma é uma lista de fichas
- Acumuladores, contadores e filtros para gerar resumos (total geral, por plano e por prioridade)
- Estrutura de um programa: o que vem antes, dentro e depois de um laço
- Leitura de mensagens de erro e caça a bugs silenciosos
- SQL com `sqlite3`: `CREATE TABLE`, `INSERT`, `SELECT`, filtro com `WHERE`, `COUNT` e `SUM`, correção de dados com `UPDATE` (sempre com `WHERE`) e `COALESCE` para total vazio
- Consultas com `?` no lugar dos valores, que protege contra SQL injection
- Dinheiro em centavos inteiros no banco, convertido para reais só na hora de mostrar
- Caminho de arquivo com `pathlib`, para o programa funcionar de qualquer pasta
- Duas tabelas ligadas por chave estrangeira, com `CHECK` para o banco recusar dados inválidos
- Atraso calculado no SQL a partir do vencimento e classificação com `CASE WHEN`
- Testes automáticos com `unittest`, principalmente nas bordas das regras
- Modelo de dados no Power BI: tabelas ligadas, calendário e medidas em DAX, com os números conferidos contra o Python
- Versionamento com Git e publicação no GitHub, com `.gitignore` para não subir arquivos temporários