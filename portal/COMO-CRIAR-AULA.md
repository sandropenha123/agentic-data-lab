# Como criar uma aula do Agentic Data Lab (padrão v7)

Este é o padrão de toda aula do curso. A **Aula 1.1** é o exemplo de referência: leia os arquivos dela antes de escrever qualquer aula.

- `portal/conteudo/aula-1-1.json` (vídeo, quiz, lab, leituras)
- `portal/conteudo/aula-1-1.texto.html` (texto longo)
- `labs/aula-1-1/` (LAB.md, stub do aluno, scripts fornecidos, testes)

A grade (títulos, resumos e ordem das 71 aulas) está em `portal/conteudo/curso.json`.

## 1. Quem é o aluno e qual é a régua

- O aluno é tech lead de dados: sabe SQL, Python e pipelines, e quer entender agentes de IA **por dentro**, para decidir arquitetura e responder pelo que vai para produção.
- A régua é a de um **livro técnico** (nível *Hands-On Large Language Models* e *AI Engineering*): conceito completo, exemplos resolvidos e código. Uma aula rasa (resumo de conceitos, lab de "rodar e relatar") não serve.
- O formato de cada aula: **intuição com analogia → a conta com números pequenos → código → prática**. Sem cálculo avançado; a matemática é a que cabe numa planilha.
- Cada aula vale 3 horas: cerca de 1 h de leitura, vídeo de 15 a 20 min e lab de cerca de 1h30.

## 2. Arquivos de uma aula `<id>` (ex.: `4-3`)

| Arquivo | Conteúdo |
|---|---|
| `portal/conteudo/aula-<id>.json` | metadados, vídeo, quiz, lab e leituras (sem a chave `texto`) |
| `portal/conteudo/aula-<id>.texto.html` | o texto longo (o `build.py` injeta no JSON) |
| `labs/aula-<id>/` | o lab: `LAB.md`, `test_aula_<id com _>.py`, stubs do aluno e scripts fornecidos |
| `_professor/solucoes/aula-<id>/` | a solução de referência usada para validar os testes |

Não edite `curso.json`, `index.html`, `build.py`, `labs/pyproject.toml`, `CLAUDE.md`, skills nem a pasta `dados/`: quem libera e publica é o professor.

## 3. O texto (`aula-<id>.texto.html`)

- **Tamanho:** 7.000 a 9.000 palavras, em 12 a 17 seções `<h2 id="s-...">` numeradas ("1. ...").
- **Abre** com o sumário: `<div class="toc"><span class="kicker">Nesta leitura · cerca de 60 minutos</span><ol><li><a href="#s-...">...</a></li>...</ol></div>`.
- **Fecha** com `s-exercicios` ("Exercícios resolvidos": 5 ou 6 exercícios, cada um num `<div class="exemplo">` com a resposta dentro de `<details><summary>Resposta</summary>...</details>`) e `s-resumo` ("Para levar": `<div class="levar"><ul>...</ul></div>` e um glossário em tabela).
- **Classes disponíveis:**
  - `<div class="box">` (destaque) e `<div class="box alerta">` (cuidado);
  - `<div class="exemplo"><span class="rot">Exemplo resolvido · ...</span>...</div>`;
  - `<div class="conta"><span class="rot">A conta · ...</span><span>linha 1</span><span>linha 2</span></div>` (contas em fonte mono, uma linha por `<span>`);
  - `<div class="tbl"><table>...</table></div>`, com `class="n"` nas células numéricas;
  - `<pre><code>...</code></pre>` para código (escape `<`, `>` e `&`).
- **Conteúdo obrigatório:**
  - pelo menos 3 exemplos resolvidos com números conferidos (rode as contas em Python antes de escrever);
  - código comentado quando o assunto for implementável;
  - uma seção sobre limites, armadilhas ou erros comuns;
  - ligação explícita com agentes de dados ("o que isso muda para quem constrói agentes");
  - remissões a aulas anteriores e seguintes pelo número ("na Aula 1.3...").
- **Fatos:** só afirme o que conferiu na documentação oficial ou em fonte primária. Números de preço, limites, nomes de API e de recursos do Claude/Claude Code: confira (lista de fatos já verificados na seção 9). Na dúvida, descreva o conceito sem o número.
- **Tom (o do Sandro):** português do Brasil, direto e didático, frases curtas. Evite:
  - travessão (—): use vírgula, dois-pontos ou parênteses;
  - palavras de marketing ("poderoso", "robusto", "revolucionário", "jornada", "mergulhar", "desbloquear");
  - fórmulas de texto de IA ("não é apenas X, mas Y", "vale ressaltar", "em resumo," no começo de parágrafo);
  - emojis no texto.
- **Dados:** sempre fictícios ou públicos (empresas inventadas como "Loja Aurora"). Não cite a empresa do Sandro, a área da saúde nem "dados da empresa".

## 4. O vídeo (`video.cenas` no JSON)

- **Tamanho:** 14 a 18 cenas, 65 a 80 beats, 1.900 a 2.400 palavras narradas (cerca de 15 a 18 min).
- **Estilo:** "draw my life". Cada cena é um quadro que vai sendo desenhado enquanto as falas são narradas. **Toda cena precisa de uma analogia ou imagem concreta** (mapa, cozinha, biblioteca, fábrica...) e de desenho que explique, e não só texto escrito no quadro.
- **Falas:**
  - até ~300 caracteres, em português;
  - números por extenso ("quarenta e cinco");
  - toda fala começa com palavra em português (termo em inglês no início faz a voz trocar de idioma);
  - siglas e termos técnicos podem aparecer no meio da frase.
- **Quadro:** 1280 × 720. O título da cena é desenhado sozinho no topo (y ≈ 88). Desenhe entre **x 40–1240 e y 160–700**. `y` do texto é a linha de base. A largura de um texto é cerca de `0,5 × tam × caracteres`: confira se cabe.
- O que um beat desenha **fica** no quadro até o fim da cena. Planeje o layout da cena inteira antes, para nada se sobrepor.

### Elementos de `desenhar`

| `t` | Campos | Observação |
|---|---|---|
| `texto` | `x, y, txt, tam, anc ("meio"/"fim"), fonte ("tit"), cor` | `\n` quebra linha; `tam` 24 a 72 |
| `caixa` | `x, y, w, h, rot, tam, cor, preench` | `rot` = texto centralizado (y + h/2 + 10); `preench: true` = hachura |
| `circulo` | `x, y, d, cor, preench` | centro em x, y |
| `elipse` | `x, y, w, h, cor` | centro em x, y; bom para circular um destaque |
| `linha` | `de: [x,y], para: [x,y], cor` | |
| `seta` | `de, para, curva, rotulo, cor` | `curva` em px (sinal = lado); rótulo acima (horizontal) ou à direita (vertical) |
| `icone` | `nome, x, y, s, cor` | centro em x, y; tamanho base ~100 × `s` |
| `marca` | `x, y, w, h` | marca-texto amarelo (desenhe antes do texto que destaca, ou aceite a sobreposição) |
| `lista` | `x, y, itens, tam, cor` | marcadores; espaçamento 1,5 × `tam` |
| `barras` | `x, y, w, h, valores, rotulos, cor` | barras hachuradas; rótulos abaixo (y + h + 34); **não mostra os valores**: escreva-os com `texto` se importarem |

- **Ícones:** `pessoa, notebook, banco, nuvem, cadeado, alerta, documento, robo, chave, terminal, relogio, lupa, predio, casa, balao, grafico, check, xis`.
- **Cores:** `tinta` (padrão), `azul`, `verde`, `vermelho`, `laranja`, `cinza`. Uma cor de destaque por ideia.

## 5. O quiz

- **12 questões**, cada uma com `topico`, `secao` (id de uma seção do texto), `pergunta`, 4 `opcoes`, `correta` (índice 0 a 3) e `explicacao`.
- A maioria deve exigir conta, raciocínio ou decisão de projeto, e não decoreba.
- Varie a posição da resposta certa (no máximo 5 na mesma posição).
- O portal usa `topico` e `secao` para mandar o aluno reler o trecho certo.

## 6. As leituras

- De 5 a 8 itens `{titulo, url, idioma ("pt"/"en"), nota}`, com o **português primeiro**: `code.claude.com/docs/pt/...`, `platform.claude.com/docs/pt/...`, `learn.microsoft.com/pt-br/...`, `huggingface.co/learn/llm-course/pt/...`.
- Inglês só quando não houver equivalente (artigos originais, docs de bibliotecas), com `nota` dizendo por que vale.
- **Toda URL precisa ter sido aberta e conferida** (WebFetch) ou estar na lista da seção 9.

## 7. O lab

O lab é onde o aluno **constrói** algo de verdade. Rodar um script pronto e escrever relatório não basta.

### Estrutura (veja `labs/aula-1-1/`)

- `LAB.md`:
  - tabela de arquivos (o que é e se o aluno edita);
  - missões numeradas, com os comandos `uv run ...` a partir de `E:\Curso-IA\labs`;
  - desafio extra opcional;
  - tabela de nota: 70% testes, 30% análise do Claude;
  - 3 critérios de análise.
- **Stubs do aluno:** funções com o contrato completo no docstring e corpo `raise NotImplementedError("Implemente f()")`.
- **Scripts fornecidos:** geram dados sintéticos, chamam o Claude, gravam resultados.
- `test_aula_<id>.py`, com 12 a 25 testes:
  - mensagens de erro em português, que dizem o que fazer;
  - pelo menos um teste que pega o erro mais comum de implementação;
  - os testes **nunca chamam o LLM**: leem o que os scripts gravaram (DuckDB/arquivos);
  - abrem o banco em modo `read_only=True`;
  - são determinísticos e rodam em menos de 60 s.
- O aluno também escreve um `RELATORIO.md` com seções fixas (os testes checam as seções e o tamanho mínimo; a análise do Claude avalia a qualidade).
- No `lab` do JSON:
  - `pasta: "labs/aula-<id>"`;
  - `comando: "corrige a aula X.Y"`;
  - `missao: [{titulo, html}]`;
  - `criterios: [[parte, peso, descrição], ...]`.

### Regras técnicas

- Python 3.10+, projeto uv em `labs/` (dependências atuais: `claude-agent-sdk`, `duckdb`, `numpy`, `pytest`). Se precisar de outra biblioteca, use-a só se for leve e **declare no relatório final** (o professor adiciona ao `pyproject.toml`).
- Caminhos: `AQUI = Path(__file__).resolve().parent`; `RAIZ = AQUI.parents[1]` (= `E:\Curso-IA`); banco em `RAIZ / "dados" / "curso.duckdb"`, sempre no schema `lab` (nunca um schema com o nome do arquivo).
- Chamadas ao Claude:
  - só pelo **Agent SDK com a assinatura do aluno** (sem chave de API, nunca leia `ANTHROPIC_API_KEY`);
  - use os aliases `model="haiku"` ou `"sonnet"`;
  - no máximo ~30 chamadas por lab;
  - **isole a chamada do Claude Code pessoal do aluno** (sem isso, entram o `CLAUDE.md`, as skills, a memória automática e os conectores do claude.ai dele): `setting_sources=[]`, `strict_mcp_config=True` e `env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}`; se o lab não usa ferramentas integradas, também `tools=[]`. Se o lab precisa de configurações do projeto (`.mcp.json`, skills de projeto), use `setting_sources=["project"]` e, no lugar de `strict_mcp_config`, `env` com `ENABLE_CLAUDEAI_MCP_SERVERS=false`;
  - registre tokens e duração do `ResultMessage.usage`.
- Serviços externos (Docker, Databricks Free Edition, MLflow): o aluno usa de verdade, mas os testes conferem **artefatos offline** (arquivos, configs, resultados gravados).
- Dados sintéticos e gerados de forma determinística (`random.Random(42)`).

### Validação obrigatória antes de entregar

1. Copie o lab para uma pasta sua de rascunho com a estrutura `<rascunho>/labs/aula-<id>/` e `<rascunho>/dados/`. **Nunca rode nada contra `E:\Curso-IA\dados`.**
2. Coloque a solução de referência no lugar dos stubs. Crie no `<rascunho>/dados/curso.duckdb` as tabelas que os scripts com LLM gravariam, com valores plausíveis. **Não chame o Claude na validação.**
3. Rode na pasta `<rascunho>/labs`:
   ```
   uv run --isolated --no-project --with pytest --with duckdb --with numpy [--with <outras>] python -m pytest aula-<id> -q -p no:cacheprovider
   ```
   Tudo deve passar.
4. Volte os stubs originais e rode de novo: os testes de construção devem **falhar com mensagem clara**.
5. Salve a solução de referência em `E:\Curso-IA\_professor\solucoes\aula-<id>\`.
6. Rode `python validar_aula.py <id>` na pasta `portal`: zero ERRO, e corrija os AVISOS que puder.

## 8. Liberação (professor)

1. Marcar `"liberada": true` na aula em `curso.json`.
2. Rodar `python build.py` (gera `dist/index.html` e `docs/index.html`).
3. Publicar `dist/index.html` no claude.ai com `url` = https://claude.ai/artifact/VwwJ4rPmGg3wqEnxZz65wN.
4. GitHub (repositório público `sandropenha123/agentic-data-lab`; o Pages serve `docs/`):
   - adicionar **só** os arquivos da aula liberada (`portal/conteudo/aula-<id>.*`, `labs/aula-<id>/`, `_professor/solucoes/aula-<id>/`), mais `curso.json` e `docs/index.html`;
   - nunca use `git add -A`: o trabalho do aluno nos labs e as aulas em produção não entram;
   - fazer o commit e o `git push`.

## 9. Fatos já verificados (novembro de 2026)

### Modelos Claude

Fonte: `platform.claude.com/docs/pt/about-claude/models/overview`.

| Modelo | Preço (US$/milhão, entrada / saída) | Latência comparativa | Pensamento | Esforço padrão | Indicado para |
|---|---|---|---|---|---|
| Fable 5.2 | 8 / 40 | moderada | adaptativo, sempre ligado | `high` | raciocínio exigente e trabalho agêntico de longo horizonte |
| Opus 5.5 | 4 / 20 | moderada | adaptativo, sempre ligado | `medium` | agentes de código de longa duração e trabalho de conhecimento; a documentação recomenda começar por ele |
| Sonnet 5.5 | 2 / 10 | rápida | adaptativo | `high` | melhor combinação de velocidade e inteligência |
| Haiku 5.5 | a partir de 0,10 / 0,50 (prompts até 100 mil tokens; acima, 0,50 / 2,50) | a mais rápida | adaptativo | `medium` | alto volume e baixa latência: classificação, extração, roteamento |

- Todos: janela de 1 milhão de tokens, saída máxima de 128 mil, corte de conhecimento confiável em junho de 2026.
- Lote (Batch API): 50% de desconto.
- **Cache de prompt** (`platform.claude.com/docs/pt/build-with-claude/prompt-caching`):
  - leitura a 0,1× o preço de entrada (0,05× no Opus 5.5 e no Sonnet 5.5; 0,025× no Fable 5.2);
  - gravação a 1,25× (TTL de 5 min, renovado a cada uso) ou 2× (TTL de 1 h);
  - prefixo mínimo de 512 tokens nos modelos atuais;
  - ordem do prefixo: tools → system → messages;
  - acerto exige prefixo idêntico.
- **Tokenizador atual** (desde o Opus 4.7): 1 milhão de tokens ≈ 555 mil palavras ≈ 2,5 milhões de caracteres; o anterior comportava ≈ 750 mil palavras.
- **Janela de contexto** (`platform.claude.com/docs/pt/build-with-claude/context-windows`): inclui a resposta. *Context rot*: a precisão e a recuperação se degradam conforme os tokens crescem. Existe compactação.
- **Mudanças na API dos modelos atuais:**
  - temperatura, `top_p` e `top_k` não aceitam valores diferentes do padrão;
  - pré-preenchimento da resposta (*prefill*) não é aceito;
  - forçar ferramenta (`tool_choice` `any`/`tool`) não é aceito no Opus 5.5, Sonnet 5.5 e Fable 5.2;
  - saída estruturada por `output_config.format` (JSON Schema) e `strict: true` em ferramentas.
- **Boas práticas de prompt** (`platform.claude.com/docs/pt/build-with-claude/prompt-engineering/claude-prompting-best-practices`):
  - explique o motivo das instruções;
  - use de 3 a 5 exemplos, relevantes e diversos, em tags `<example>`;
  - use tags XML para separar instruções, contexto e entrada;
  - dê um papel no prompt de sistema;
  - coloque documentos longos no topo e a pergunta no fim (até 30% melhor em testes, segundo a página);
  - use `<document>` com `<document_content>` e `<source>`.
- **Embeddings** (`platform.claude.com/docs/pt/build-with-claude/embeddings`):
  - a Anthropic não tem modelo de embedding próprio e indica a Voyage AI (família `voyage-4`: 1024 dimensões por padrão, também 256, 512 e 2048; contexto de 32 mil tokens);
  - `input_type` "query" ou "document";
  - vetores normalizados (produto escalar = cosseno);
  - quantização int8 e binária (4× e 32× menos espaço).
- **DuckDB:** `ARRAY` de tamanho fixo (`FLOAT[n]`); funções `array_cosine_similarity`, `array_inner_product`, `array_distance` e `array_cosine_distance` (testadas no DuckDB 1.5). A extensão `vss` (experimental) cria índice HNSW e precisa de `INSTALL vss; LOAD vss;`.

### Agent SDK (Python) e assinatura

- Usado nos labs: `from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage`.
  - `ClaudeAgentOptions(model=..., max_turns=..., system_prompt=..., cwd=...)`;
  - `ResultMessage` traz `result`, `usage` (dict com `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`), `duration_ms`, `is_error`, `num_turns` e `total_cost_usd`.
- Ferramentas próprias: `@tool` + `create_sdk_mcp_server` e `allowed_tools`. Confira a assinatura exata em `code.claude.com/docs/pt/agent-sdk/python` antes de usar.
- O Agent SDK e o `claude -p` usam a assinatura Pro/Max do aluno sem custo extra (artigo de suporte da Anthropic). Uma `ANTHROPIC_API_KEY` no ambiente tem precedência e passa a cobrar por uso: por isso o curso não usa chaves.
- **Docs em português conferidas:** `code.claude.com/docs/pt/` + `overview`, `setup`, `authentication`, `skills`, `mcp`, `hooks`, `sub-agents`, `plugins`, `agent-sdk/overview`, `agent-sdk/python`.

### Outras fontes conferidas

- **Databricks em português:**
  - `learn.microsoft.com/pt-br/azure/databricks/dev-tools/cli/`;
  - `learn.microsoft.com/pt-br/azure/databricks/generative-ai/mcp/managed-mcp`.
- **Português, gerais:**
  - `learn.microsoft.com/pt-br/training/modules/fundamentals-generative-ai/`;
  - `learn.microsoft.com/pt-br/azure/search/retrieval-augmented-generation-overview`;
  - `learn.microsoft.com/pt-br/azure/search/vector-search-overview`;
  - `huggingface.co/learn/llm-course/pt/chapter2/4` (tokenizers);
  - `huggingface.co/learn/llm-course/pt/chapter5/6` (busca semântica com FAISS).
- **Inglês conferidos:**
  - `huggingface.co/learn/llm-course/chapter6/5` (BPE);
  - `jalammar.github.io/illustrated-word2vec/`;
  - arXiv 1301.3781 (word2vec), 1908.10084 (Sentence-BERT) e 1508.07909 (BPE);
  - `duckdb.org/docs/stable/sql/functions/array`;
  - `duckdb.org/docs/stable/core_extensions/vss`.
