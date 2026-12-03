# Lab da Aula 4.1: seu primeiro agente com o Agent SDK

Você vai construir um agente de inteligência de mercado para a Vale Verde Bebidas (uma fabricante fictícia de sucos, água, isotônicos e chás): quatro ferramentas que consultam o DuckDB, o registro (trace) de cada execução e o agente em si, com o Agent SDK. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `gerar_mercado.py` | Gera o banco sintético (4 tabelas `lab.a41_*`) | Não |
| `ferramentas.py` | As ferramentas do agente, como funções puras | **Sim** (missão 2) |
| `registro.py` | Do fluxo de mensagens do SDK ao trace e ao custo | **Sim** (missão 3) |
| `agente.py` | `@tool`, opções do agente e runner com streaming | **Sim** (missão 4) |
| `rodar_lab.py` | Roda as 6 perguntas e grava o trace no DuckDB | Não |
| `test_aula_4_1.py` | Os testes do lab | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

## Missões

1. **Gere o banco e conheça os dados.**
   ```powershell
   cd E:\Curso-IA\labs
   uv run aula-4-1/gerar_mercado.py
   ```
   São 4 tabelas: `a41_produtos` (8 produtos), `a41_vendas` (uma linha por mês, região **e produto**), `a41_mercado` (unidades de **todas** as marcas, por mês, região e categoria) e `a41_precos` (preço médio por marca). Antes de escrever qualquer ferramenta, abra o banco (`uv run python` com `duckdb`, ou o DBeaver) e calcule à mão a participação do suco no Nordeste em fevereiro e em março de 2026 (unidades da Vale Verde ÷ unidades do mercado). Você vai precisar saber o que esperar das ferramentas. Há duas histórias escondidas nos dados: uma queda de participação no Nordeste e um crescimento no Sul.

2. **Escreva as ferramentas.** Em `ferramentas.py`, implemente `validar_mes`, `validar_opcao`, `participacao_mercado`, `comparar_precos`, `variacao_vendas`, `limitar` e `executar`, seguindo os contratos dos docstrings e a seção 5 do texto: validar antes de consultar, erros que dizem o que corrigir, SQL só com parâmetros e valores de lista branca, resultado agregado no banco e com tamanho limitado. Atenção ao caso da seção 6: `a41_vendas` tem uma linha por produto, e o mercado não pode ser somado uma vez por produto.
   ```powershell
   uv run pytest aula-4-1 -k ferramentas
   ```
   Os testes comparam cada ferramenta com um SQL escrito à parte, conferem as mensagens de erro, recusam texto de SQL no lugar de uma região e exigem que `executar` nunca levante exceção.

3. **Escreva o registro.** Em `registro.py`, implemente `eventos_da_mensagem`, `custo_estimado`, `resumir` e `gravar_execucao`. Os testes montam mensagens do SDK à mão (`SystemMessage`, `AssistantMessage`, `UserMessage`, `ResultMessage`), sem chamar o modelo. Repare em dois detalhes da seção 11: chamadas em paralelo saem na mesma resposta (mesmo `id_mensagem`), e gravar de novo o mesmo `id_execucao` substitui, não duplica.
   ```powershell
   uv run pytest aula-4-1 -k registro
   ```

4. **Monte o agente.** Em `agente.py`, implemente `definir_ferramentas` (as quatro ferramentas com `@tool`: nome, descrição, esquema JSON completo, `readOnlyHint`), `montar_opcoes` (as opções da seção 8) e `rodar_pergunta` (o runner que consome o fluxo, mostra cada evento na hora e sobrevive à exceção que a `query()` levanta depois de um resultado de erro). Os testes do runner trocam a `query()` por uma versão falsa, então nada chama o modelo.
   ```powershell
   uv run pytest aula-4-1 -k agente
   ```

5. **Rode o agente de verdade.**
   ```powershell
   uv run aula-4-1/rodar_lab.py
   ```
   São 6 perguntas ao Haiku pela sua assinatura (cerca de 15 a 25 chamadas ao modelo no total). Acompanhe a saída: cada linha é um evento do trace. A p4 pergunta por uma categoria que não existe (refrigerantes), a p5 pede um valor fora do período dos dados e a p6 é a p1 com `max_turns=1`, de propósito. Para repetir só algumas: `uv run aula-4-1/rodar_lab.py p2 p4`. O trace fica em `lab.a41_execucoes` e `lab.a41_trace`.
   ```powershell
   uv run pytest aula-4-1 -k log
   ```

6. **Relatório.** Escreva `labs/aula-4-1/RELATORIO.md` com três seções, sempre com números do **seu** trace:
   - `## Trace`: para cada pergunta, quais ferramentas foram chamadas, em quantos turnos, e o que o agente fez diante da categoria inexistente da p4 (se chamou uma ferramenta com ela, o que veio no erro; se não chamou, como ele soube), do pedido impossível da p5 e do limite da p6. Cite pelo menos um trecho do trace (ordem dos eventos) que mostre uma decisão do agente.
   - `## Custo`: tokens e custo por pergunta (o do SDK e o da sua conta em `custo_estimado_usd`), o total das seis, a média de uma pergunta respondida, e uma projeção para 200 perguntas por dia no Haiku 5.5 e no Sonnet 5.5 com os tokens que você mediu, em US$, com a conta escrita. Explique a diferença entre o valor do SDK e o seu (veja o prazo do cache na seção 12) e diga por que nenhum dos dois é o que você paga na assinatura.
   - `## Desenho das ferramentas`: quais decisões de desenho (enum, mensagem de erro, agregação, limite de linhas, descrição) fizeram diferença no seu trace, qual ferramenta você mudaria e por quê.

7. **Teste e entregue.**
   ```powershell
   uv run pytest aula-4-1
   ```
   Depois, no Claude Code: **corrige a aula 4.1**.

## Desafio extra (não vale nota)

- Adicione `max_budget_usd` às opções com um valor menor que o custo de uma pergunta no seu trace (por exemplo, a metade do custo da p3), rode a p3 e veja o subtipo `error_max_budget_usd`. Depois explique por que o gasto pode ultrapassar o limite em até o custo de uma resposta.
- Ligue `include_partial_messages=True` e imprima o texto da resposta final token a token (eventos `StreamEvent`, seção 10).
- Crie uma quinta ferramenta, `ranking_regioes`, que devolve as regiões ordenadas por participação numa categoria e mês, com testes no mesmo estilo dos de `ferramentas.py`.
- Rode as perguntas p1 a p5 com `model="sonnet"` (mude `MODELO` em `agente.py` e o argumento `modelo` do `gravar_execucao`) e compare custo e tempo com o Haiku.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-4-1`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Desenho das ferramentas:** descrições que dizem o que devolvem e quando usar, esquemas completos, validação com mensagens que ensinam o modelo a corrigir, agregação no banco e limite de linhas, SQL parametrizado sem texto do modelo.
2. **Agente e trace:** opções coerentes com o que o agente precisa (nenhuma ferramenta embutida, permissão sem pedir a ninguém, isolamento das configurações da máquina), runner que mostra os passos ao vivo e trata a exceção posterior ao resultado de erro, trace gravado de forma idempotente.
3. **Leitura do trace e do custo:** o relatório interpreta o que o agente fez a partir dos eventos (não só descreve a resposta final), a conta de custo usa os tokens medidos e está escrita passo a passo, e a diferença entre estimativa e fatura é explicada.
