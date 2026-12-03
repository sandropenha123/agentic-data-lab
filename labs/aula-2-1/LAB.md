# Lab da Aula 2.1: um agente de vendas, do loop às ferramentas

Você vai construir as três peças de um agente: as ferramentas (funções puras que validam tudo), o loop (o ciclo que leva o resultado de volta ao modelo) e a ligação com o Agent SDK. As duas primeiras partes são testadas sem o modelo, com um LLM falso; a terceira roda no Haiku pela sua assinatura e deixa um log da trajetória. Tempo estimado: 1h30.

O cenário é a Loja Aurora, uma distribuidora fictícia: 200 clientes e 3.000 pedidos entre julho de 2025 e junho de 2026.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `gerar_vendas.py` | Gera `lab.a21_clientes` e `lab.a21_pedidos` no `dados/curso.duckdb`, sempre os mesmos dados | Não |
| `ferramentas.py` | As duas ferramentas do agente: `validar_filtros`, `consultar_vendas`, `resumo_cliente` e `executar_ferramenta` | **Sim** (missão 2) |
| `loop.py` | O loop do agente escrito à mão: `rodar_loop` | **Sim** (missão 3) |
| `agente.py` | Liga as suas ferramentas ao Agent SDK, roda 3 perguntas no Haiku e grava o log | Não |
| `test_aula_2_1.py` | Os testes automáticos (nenhum chama o Claude) | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

## Missões

Todos os comandos partem de `E:\Curso-IA\labs`.

1. **Gere o banco da Loja Aurora.**
   ```powershell
   cd E:\Curso-IA\labs
   uv run aula-2-1/gerar_vendas.py
   ```
   Cria `lab.a21_clientes` (C0001 a C0200; os dois últimos nunca compraram) e `lab.a21_pedidos`. Antes de seguir, faça duas consultas à mão no DuckDB, por exemplo as vendas por região no primeiro trimestre de 2026 e a ficha do cliente C0042. Você vai precisar saber o que esperar das ferramentas.
   ```powershell
   uv run python -c "import duckdb; c = duckdb.connect('../dados/curso.duckdb', read_only=True); print(*c.execute('SELECT c.regiao, count(*) n, sum(p.valor) v FROM lab.a21_pedidos p JOIN lab.a21_clientes c USING (id_cliente) WHERE p.data BETWEEN make_date(2026, 1, 1) AND make_date(2026, 3, 31) GROUP BY 1 ORDER BY 3 DESC').fetchall(), sep='\n')"
   ```

2. **Escreva as ferramentas.** Em `ferramentas.py`, implemente `validar_filtros`, `consultar_vendas`, `resumo_cliente` e `executar_ferramenta` seguindo os contratos dos docstrings e as seções 7 e 8 do texto: validação antes do banco, mensagens de erro que dizem o campo, o valor e o que é aceito, SQL com parâmetros e lista branca, datas inclusivas e nenhum caso de borda que derrube a função.
   ```powershell
   uv run pytest aula-2-1 -k ferramentas
   ```
   Os testes usam um banco em memória com os mesmos dados. Repare em dois casos que costumam pegar quem implementa de primeira: o último dia do período (`inicio = fim = 2026-03-31` precisa trazer pedidos) e o cliente sem pedidos (`C0200`: ticket médio `None`, e não uma divisão por zero).

3. **Escreva o loop.** Em `loop.py`, implemente `rodar_loop(llm, executar, pergunta, max_turnos)` com mensagens no formato da Messages API (seção 4). Os testes passam um LLM falso que segue um roteiro e conferem:
   - a resposta do assistente anexada sem alteração (texto e pedidos juntos);
   - o `tool_use_id` de cada resultado e todos os resultados do turno numa única mensagem;
   - exceções da ferramenta virando `is_error`, sem derrubar o loop;
   - a parada em `max_turnos` sem executar o último pedido;
   - a soma dos tokens de todos os turnos (o exemplo da seção 5 vira um teste).
   ```powershell
   uv run pytest aula-2-1 -k loop
   ```

4. **Rode o agente de verdade.**
   ```powershell
   uv run aula-2-1/agente.py
   ```
   São 3 perguntas ao Haiku pela sua assinatura, com `max_turns=6` cada e no máximo 15 chamadas de ferramenta no total. O script liga as **suas** funções ao Agent SDK com `@tool` e `create_sdk_mcp_server`, tira as ferramentas integradas (`tools=[]`), pré-aprova só as duas (`allowed_tools`) e usa o modo `dontAsk`. Cada chamada vai para `lab.agente_log` e cada pergunta para `lab.agente_execucoes`. A pergunta 2 cita um cliente que não existe (C0420): veja no log o que o modelo recebeu e, no terminal, o que ele respondeu. Para olhar as tabelas:
   ```powershell
   uv run python -c "import duckdb; c = duckdb.connect('../dados/curso.duckdb', read_only=True); print(*c.execute('SELECT pergunta, ordem, ferramenta, is_error, duracao_ms, left(saida, 80) FROM lab.agente_log ORDER BY pergunta, ordem').fetchall(), sep='\n'); print(*c.execute('SELECT pergunta, subtipo, num_turnos, pedidos_ferramenta, tokens_entrada, tokens_cache_gravados, tokens_cache_lidos, tokens_saida, custo_usd, duracao_ms FROM lab.agente_execucoes ORDER BY pergunta').fetchall(), sep='\n')"
   ```
   Se alguma pergunta terminar em erro (por exemplo, `error_max_turns`), leia o motivo no terminal, confira o login do Claude Code (`claude` abre sem pedir autenticação) e rode de novo: o script recria as tabelas a cada execução.

5. **Relatório.** Escreva `labs/aula-2-1/RELATORIO.md` com três seções:
   - `## Ferramentas`: as decisões de validação que você tomou e o caso que mais deu trabalho (cite o erro e como o teste o revelou);
   - `## O loop`: o que cada regra de formatação evita (id do resultado, uma mensagem só, resposta sem alteração) e como você tratou a parada por `max_turnos`;
   - `## Execução real`: chamadas de ferramenta por pergunta, turnos, tokens de entrada separados em novos, gravados no cache e lidos do cache, e o que o modelo fez com o erro do cliente C0420, tudo com os números das tabelas. Compare os tokens medidos com a conta da seção 5 e explique a diferença.

6. **Teste e entregue.**
   ```powershell
   uv run pytest aula-2-1
   ```
   Depois, no Claude Code: **corrige a aula 2.1**.

## Desafio extra (não vale nota)

Implemente a guarda de repetição do exercício 6 do texto: envolva `executar_ferramenta` numa função que, ao receber a mesma ferramenta com a mesma entrada duas vezes seguidas, devolve um erro mandando o modelo parar e explicar ao usuário o que não conseguiu. Teste com um LLM falso que repete o mesmo pedido: com a guarda, o loop deve terminar em `success`; sem ela, em `error_max_turns`. Depois, acrescente uma terceira ferramenta, `top_clientes(n)`, e veja se o agente passa a usá-la sozinho nas perguntas sobre ranking.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-2-1`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Ferramentas:** legíveis e seguras. Os valores entram por parâmetro e o eixo do agrupamento vem de uma lista branca; a validação vem antes do banco e as mensagens de erro dizem campo, valor e o que é aceito; os casos de borda (cliente sem pedidos, datas inclusivas, limite) estão tratados.
2. **Loop:** claro, sem vazamento de estado entre execuções; a ordem das mensagens, o `tool_use_id`, a parada e a contagem de tokens estão corretos e fáceis de conferir no código.
3. **Leitura do log real:** o relatório liga as tabelas `lab.agente_log` e `lab.agente_execucoes` às contas do texto (tokens acumulados, cache, custo), explica o que o modelo fez com o erro do cliente C0420 e aponta o que você mudaria para o agente gastar menos ou errar menos.
