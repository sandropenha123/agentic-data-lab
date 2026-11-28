# Lab da Aula 1.6: um mini-benchmark de modelos

Você vai construir o avaliador de um benchmark pequeno: corrigir as respostas de três tipos de tarefa, calcular o custo real de cada chamada a partir do `usage` (com cache), resumir acerto, custo por acerto e latência por modelo, e escrever a regra que escolhe o modelo. O benchmark em si (20 chamadas) é fornecido. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `tarefas.py` | As 10 tarefas rotuladas (4 classificações, 3 extrações, 3 contas) com gabarito | Não |
| `bench.py` | Roda as 10 tarefas no Haiku e no Sonnet e grava tudo em `lab.benchmark` | Não (só no desafio extra) |
| `avaliar.py` | O seu avaliador: funções com o contrato no docstring e o `main()` | **Sim** (missões 1 e 3) |
| `test_aula_1_6.py` | Os testes automáticos | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 4) |

## Missões

1. **Implemente as funções puras de `avaliar.py`.** São três grupos, todos testados com números fixos (sem banco e sem modelo):
   - correção: `normalizar`, `ler_json`, `extrair_numero` e `corrigir` (um corretor por tipo de tarefa, tolerando o que o modelo costuma pôr em volta da resposta: cercas de código, pontuação, número no formato brasileiro);
   - custo: `custo_chamada(uso, modelo)` com a tabela `PRECOS`, incluindo leitura de cache (multiplicador diferente por modelo), gravação de 5 minutos e de 1 hora e a faixa do Haiku acima de 100 mil tokens (seções 5 e 6 do texto);
   - decisão: `resumir` (acertos, custo total, custo por acerto, latência mediana) e `escolher_modelo` (a regra de decisão da seção 10).
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-6 -k "normalizar or json or numero or corrigir or custo or resumir or escolher"
   ```

2. **Rode o benchmark.**
   ```powershell
   uv run aula-1-6/bench.py
   ```
   São 20 chamadas curtas pela sua assinatura (10 tarefas no Haiku e 10 no Sonnet, os dois com esforço `medium`). Cada chamada grava a resposta, os quatro campos de tokens do `usage`, a parte das gravações que foi para o cache de 1 hora, a duração total e a de API e o custo estimado pelo SDK (`custo_sdk_usd`). Olhe a saída enquanto roda: a primeira chamada de cada modelo grava o cache, as outras leem.

3. **Leia o banco e imprima o resumo.** Implemente `carregar_linhas()` (SQL somente leitura em `lab.benchmark`, juntando o gabarito de `tarefas.py`) e `main()`, no formato do docstring. Depois:
   ```powershell
   uv run aula-1-6/avaliar.py
   ```
   Compare o seu custo total com a soma de `custo_sdk_usd` (uma consulta SQL basta). Se não bater, descubra por quê: é uma das perguntas do relatório.

4. **Relatório.** Escreva `labs/aula-1-6/RELATORIO.md` com três seções:
   - `## Resultados`: acertos, custo por acerto e latência mediana de cada modelo; quais tarefas cada um errou e por quê (abra as respostas no banco); quanto da saída foi pensamento (compare tokens de saída de classificação e de conta);
   - `## Custo`: de onde veio o custo (entrada nova, leitura de cache, gravação, saída), a comparação com `custo_sdk_usd` e a projeção para 100 mil tarefas por mês em cada modelo, com a conta escrita;
   - `## Escolha`: o resultado da sua regra, se você confia nele com 10 tarefas (use o intervalo da seção 10 do texto) e qual modelo você usaria para cada tipo de tarefa.

5. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-6
   ```
   Depois, no Claude Code: **corrige a aula 1.6**.

## Desafio extra (não vale nota)

Em `bench.py`, acrescente `("haiku", "low")` a `CONFIGS` e rode de novo (30 chamadas no total). O seu `avaliar.py` já agrupa por configuração: compare acerto, tokens de saída e latência entre `haiku/low` e `haiku/medium`. Valeu baixar o esforço nessas tarefas?

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-6`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código do avaliador:** funções curtas e legíveis; o corretor é tolerante ao formato sem aceitar resposta errada; o custo usa a tabela (nada de preço fixo espalhado no código) e trata cache e faixa longa de forma explícita.
2. **Leitura dos resultados:** o relatório explica os erros com as respostas reais, separa o custo em entrada, cache e saída e explica a diferença para o `custo_sdk_usd`.
3. **Decisão:** a escolha segue a regra, reconhece o limite de 10 tarefas (intervalo de confiança) e recomenda modelo e esforço por tipo de tarefa, com a projeção mensal coerente com os números medidos.
