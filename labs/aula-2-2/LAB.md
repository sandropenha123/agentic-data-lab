# Lab da Aula 2.2: os padrões de workflow em código

Você vai escrever os padrões de workflow como cinco funções que recebem o LLM por parâmetro: encadeamento, roteamento, paralelização (por seções e por votação) e avaliador-otimizador. O quinto padrão do artigo, o orquestrador-trabalhadores, fica no desafio extra. Os testes usam um LLM falso e determinístico, então conferem a lógica (ordem, desvio, paralelismo medido pelo relógio, parada) sem gastar uma chamada. No fim, os seus padrões rodam no Haiku, pela sua assinatura, sobre ocorrências de entrega fictícias da Loja Aurora, e você mede chamadas, tempo e custo de cada um. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `padroes.py` | Os padrões: `encadear`, `rotear`, `paralelizar`, `votar` e `avaliar_otimizar` (com o contrato no docstring) | **Sim** (missões 1 a 4) |
| `dados_aurora.py` | As ocorrências fictícias, os prompts e os gates do rodar_real.py | Não |
| `rodar_real.py` | Roda os seus padrões no Haiku (no máximo 25 chamadas) e grava as medições | Não |
| `test_aula_2_2.py` | Os testes automáticos (nenhum chama o Claude) | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

Todas as funções de `padroes.py` são assíncronas (`async def`) e recebem o LLM como uma função `async def llm(prompt: str) -> str`. Se `async` e `await` ainda não são familiares, leia a seção 9 do texto antes de começar.

## Missões

Todos os comandos partem de `E:\Curso-IA\labs`.

1. **Encadeamento.** Implemente `encadear` (seções 3 e 9 do texto): a saída de cada etapa vira a entrada da seguinte, e a cadeia para no primeiro gate que reprovar.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-2-2 -k encadear
   ```
   Atenção ao prompt com chaves literais: o da etapa 1 do `dados_aurora.py` traz um exemplo de JSON, e quem monta o prompt com `str.format` quebra aqui. Um dos testes confere exatamente isso.

2. **Roteamento.** Implemente `rotear` (seções 4 e 9): uma chamada para classificar e outra para tratar, com a resposta do classificador normalizada e uma rota padrão para o que ele não reconhecer.
   ```powershell
   uv run pytest aula-2-2 -k rotear
   ```

3. **Paralelização e votação.** Implemente `paralelizar` e `votar` (seções 5 e 9). Os testes medem o tempo no relógio: seis chamadas falsas de 0,2 s precisam terminar em menos de 0,6 s, o pico de chamadas simultâneas respeita o `limite`, a ordem do resultado é a dos itens e uma chamada que falha não derruba as outras.
   ```powershell
   uv run pytest aula-2-2 -k "paralelizar or votar"
   ```

4. **Avaliador-otimizador.** Implemente `avaliar_otimizar` (seção 7): gera, avalia, e refaz com o feedback até a nota atingir o limiar ou as iterações acabarem. A saída é o rascunho de maior nota, e não necessariamente o último.
   ```powershell
   uv run pytest aula-2-2 -k avaliador
   ```

5. **Rode no Haiku e meça.**
   ```powershell
   uv run aula-2-2/rodar_real.py
   ```
   São no máximo 25 chamadas pela sua assinatura: 3 no encadeamento, 6 no roteamento, 5 na paralelização (3 ao mesmo tempo), 3 na votação e de 2 a 6 no avaliador-otimizador. Cada chamada vai para `lab.padroes_chamadas` e cada padrão para `lab.padroes_execucoes`. Se alguma chamada terminar em erro, o script avisa no fim: confira o login do Claude Code e rode de novo (as tabelas são recriadas a cada execução).

   Depois olhe as duas tabelas e compare o tempo total de cada padrão com a soma dos tempos das suas chamadas:
   ```powershell
   uv run python -c "import duckdb; c = duckdb.connect('../dados/curso.duckdb', read_only=True); print(*c.execute('SELECT padrao, chamadas, tempo_total_s, soma_chamadas_s, tokens_entrada, tokens_saida, custo_usd FROM lab.padroes_execucoes').fetchall(), sep='\n')"
   ```
   Nos padrões sequenciais, o total é perto da soma; na paralelização, é bem menor; na votação, é perto do tempo de uma chamada só. Repare também no que o encadeamento fez (o JSON de cada etapa e se algum gate reprovou) e na nota que o avaliador deu em cada iteração: o campo `detalhe` guarda o resultado de cada padrão.

6. **Relatório.** Escreva `labs/aula-2-2/RELATORIO.md` com três seções:
   - `## Os padrões`: o que cada função garante e o erro de implementação que mais deu trabalho (cite o teste que o revelou);
   - `## Medições`: uma tabela ou lista com chamadas, tempo total, soma dos tempos e custo de cada padrão, o ganho de tempo da paralelização (soma ÷ total) e por que ele não chegou a 5 vezes;
   - `## Decisão`: para três casos (um relatório semanal com os mesmos dez números, a investigação de por que a margem de uma região caiu, a triagem de 50 mil chamados de suporte por mês), diga qual padrão ou se um agente, e justifique com custo, latência e previsibilidade.

7. **Teste e entregue.**
   ```powershell
   uv run pytest aula-2-2
   ```
   Depois, no Claude Code: **corrige a aula 2.2**.

## Desafio extra (não vale nota)

Implemente o orquestrador-trabalhadores (seção 6) como `orquestrar(tarefa, llm, max_subtarefas=4)`: uma chamada pede ao LLM um JSON com a lista de subtarefas (limite de 4), os trabalhadores rodam com a sua `paralelizar`, e uma última chamada sintetiza as respostas. Teste com um LLM falso que devolve o plano em JSON e confira o número de chamadas (1 + subtarefas + 1) e o que acontece quando o plano vem inválido (um gate, como no encadeamento).

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-2-2`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código dos padrões:** correto e legível; o encadeamento troca o marcador sem `str.format`; a paralelização usa `asyncio.gather` e `Semaphore` e isola as falhas; o avaliador-otimizador deixa claras as duas paradas (limiar e máximo de iterações) e devolve o rascunho de maior nota.
2. **Leitura das medições:** o relatório explica, com os números das tabelas, por que o tempo total fica perto da soma nos padrões sequenciais, quanto a paralelização ganhou e por que o ganho tem teto (o limite de simultâneas, a maior chamada), e o que a votação custou em chamadas.
3. **Decisão:** os três casos recebem um padrão (ou um agente) coerente com as contas da aula: custo em chamadas e tokens, latência e previsibilidade do caminho; o relatório diz o que mudaria a decisão.
