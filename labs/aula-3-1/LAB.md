# Lab da Aula 3.1: uma ferramenta construída com SDD

Você vai construir um CLI de resumo mensal de vendas seguindo o método da aula: spec, plano, tarefas, implementação com o Claude Code e revisão. Os testes conferem os documentos e o programa. Tempo estimado: 1h30.

## O pedido do "cliente"

> A controladoria da Loja Aurora (rede fictícia de papelarias) fecha o mês somando à mão a exportação de vendas do PDV. Queremos um programa de linha de comando que leia o CSV exportado, descarte as linhas com problema dizendo o porquê e gere um resumo por mês e por loja. Se vier lixo demais, o programa tem que avisar.

O contrato da interface (argumentos, arquivos e códigos de saída) está no docstring de `resumo_vendas.py`. Os testes de aceitação conferem estes oito comportamentos, que você vai escrever como critérios dado-quando-então, com exemplos concretos:

| Id | Comportamento obrigatório |
|---|---|
| CA-01 | Resumo por mês (AAAA-MM) e loja com pedidos (linhas aceitas), itens (soma das quantidades) e receita (soma de quantidade × preço) |
| CA-02 | Ticket médio = receita ÷ pedidos; receita e ticket com 2 casas, arredondamento meio para cima |
| CA-03 | Linhas do resumo ordenadas por mês e depois por loja |
| CA-04 | Linha inválida fica fora do resumo e vai para `rejeitadas.csv` com o número da linha e o primeiro motivo, nesta ordem: `data_invalida`, `loja_vazia`, `quantidade_invalida`, `preco_invalido` |
| CA-05 | `id_venda` que já apareceu numa linha aceita é rejeitado com motivo `duplicada` |
| CA-06 | Taxa de rejeição acima de `--max-rejeicao` (padrão 0,05): grava os arquivos, avisa no stderr e sai com código 1 |
| CA-07 | Arquivo inexistente ou coluna obrigatória ausente: código 2, mensagem clara no stderr (sem traceback) e nenhum arquivo gravado |
| CA-08 | Duas execuções com a mesma entrada geram arquivos idênticos, byte a byte |

Você acrescenta **pelo menos dois critérios seus** (CA-09 em diante) e escreve os testes deles.

## Arquivos da pasta

| Arquivo | O que é | Você edita? |
|---|---|---|
| `modelos/spec.md`, `modelos/plano.md`, `modelos/tarefas.md` | Modelos com as seções exigidas | Não (copie para `entregas/`) |
| `entregas/spec.md`, `plano.md`, `tarefas.md` | Os seus documentos de SDD | **Você cria** (missões 1 e 2) |
| `CLAUDE.md` (nesta pasta) | As regras do método para o Claude Code, curtas | **Você cria** (missão 3) |
| `gerar_vendas.py` | Gera o CSV sintético `dados/vendas_aula31.csv` (semente 42) | Não |
| `resumo_vendas.py` | O programa: só o contrato no docstring | **Sim** (missão 4) |
| `test_meus_criterios.py` | Os testes dos seus critérios extras | **Você cria** (missão 5) |
| `test_aula_3_1.py` | Os testes do curso | Não |
| `RELATORIO.md` | O que aconteceu em cada etapa | **Você cria** (missão 6) |

## Missões

1. **Spec.** Crie a pasta `entregas/` aqui dentro, copie `modelos/spec.md` para `entregas/spec.md` e preencha. As seções `## Problema`, `## Escopo`, `## Entradas e saídas`, `## Critérios de aceitação` e `## Fora de escopo` são obrigatórias. Cada critério é um item que começa pelo id:
   ```
   - **CA-02**: Dado um mês e loja com receita 2.25 em 2 pedidos, quando rodo o resumo, então ticket_medio é 1.13.
   ```
   Use números concretos em cada critério. Pode pedir ao Claude Code que entreviste você até fechar a spec (seção 9 do texto), mas a decisão é sua.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-3-1 -k spec
   ```
2. **Plano e tarefas.** No modo de planejamento do Claude Code (`Shift+Tab` ou `/plan`), peça um plano a partir de `@aula-3-1/entregas/spec.md`, revise e grave em `entregas/plano.md`, com as seções `## Abordagem`, `## Módulos e funções`, `## Estratégia de testes` e `## Riscos`, citando os ids dos critérios. Depois escreva `entregas/tarefas.md`: pelo menos 5 tarefas `- [ ] T01 ... (CA-07)`, cada uma pequena o bastante para um commit, e todo critério coberto por alguma tarefa.
   ```powershell
   uv run pytest aula-3-1 -k "plano or tarefas"
   ```
   (O teste `tarefas_concluidas` só passa no fim, quando você marcar tudo com `[x]`.)
3. **Branch, regras e dados.** Crie um branch para o lab (`git switch -c lab-3-1`; se a pasta do curso não for um repositório git, rode `git init` e um primeiro commit antes). Escreva `labs/aula-3-1/CLAUDE.md` com no máximo 15 linhas: o comando de teste (`uv run pytest aula-3-1`), "uma tarefa por vez", "dinheiro sempre em `decimal.Decimal`" e a regra de que `test_aula_3_1.py` e os testes `test_ca*` não são alterados sem a sua aprovação (seção 9 do texto). O Claude Code lê esse arquivo quando trabalha nesta pasta. Depois gere o CSV sintético:
   ```powershell
   uv run aula-3-1/gerar_vendas.py
   ```
4. **Implementação, uma tarefa por vez.** O `CLAUDE.md` do curso diz que o Claude Code não escreve a solução de um lab sem você pedir: aqui você pede, tarefa por tarefa, e é o método que sustenta o pedido. Para cada tarefa: peça ao Claude Code só aquela tarefa, apontando a spec; rode os testes da tarefa; leia o diff; faça um commit pequeno com mensagem que cite a tarefa (`feat: valida linhas (T02, CA-04)`); marque `[x]`. Os testes de aceitação:
   ```powershell
   uv run pytest aula-3-1 -k "ca0 or dataset"
   ```
   Depois rode o programa no dataset sintético:
   ```powershell
   uv run aula-3-1/resumo_vendas.py ..\dados\vendas_aula31.csv --saida ..\dados\resumo_aula31
   ```
5. **Os seus critérios, testes primeiro.** Para cada critério seu (CA-09 em diante), escreva o teste em `test_meus_criterios.py` **antes** de implementar, veja falhar, implemente e veja passar. Cite o id no nome do teste (`test_ca09_...`) ou no docstring.
6. **Revisão e relatório.** Rode `/code-review` no Claude Code e decida, achado por achado, o que aceitar. Escreva `RELATORIO.md` com as seções `## Spec` (o que escrever a spec revelou), `## Implementação` (como foi com o Claude Code, onde ele errou e como os testes pegaram) e `## Revisão` (achados aceitos e recusados, e por quê).
   ```powershell
   uv run pytest aula-3-1
   ```
   Depois, no Claude Code: **corrige a aula 3.1**.

## Desafio extra (não vale nota)

Crie um subagente revisor só de leitura em `.claude/agents/revisor-spec.md` (com `tools: Read, Grep, Glob`) que compare o diff com `entregas/spec.md` e liste os critérios sem teste. Compare o que ele encontra com o `/code-review`.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-3-1`) | 70% | pytest |
| Análise dos documentos, do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Spec:** os critérios são testáveis, têm números concretos e cobrem os casos de borda; o fora de escopo e as perguntas em aberto mostram decisões, e não enfeite.
2. **Rastreabilidade:** plano, tarefas, testes e commits apontam para os critérios; as tarefas são pequenas, o `CLAUDE.md` é curto e protege os testes de aceitação, e o código não faz o que a spec não pediu.
3. **Revisão:** o relatório mostra leitura crítica do diff e da revisão do agente, com achados aceitos e recusados justificados.
