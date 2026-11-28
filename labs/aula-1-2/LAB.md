# Lab da Aula 1.2: busca vetorial com NumPy e DuckDB

Você vai construir, peça por peça, uma busca semântica de verdade: as contas com vetores, embeddings de palavras aprendidos por contagem (coocorrência, PPMI e SVD), vetores de frase e a busca em SQL no DuckDB. Nada de modelo pronto: cada número que sai da busca passa pelo seu código. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `vetores.py` | Norma, normalização, cosseno, matriz de cossenos e top-k | **Sim** (missão 1) |
| `embeddings.py` | Coocorrência, PPMI, SVD, vizinhos e vetor de frase (`tokenizar` já vem pronta) | **Sim** (missão 2) |
| `gerar_corpus.py` | O corpus sintético de treino (2.000 frases, `random.Random(42)`) e as 40 frases da base de busca | Não |
| `gravar_duckdb.py` | Treina os embeddings com as suas funções e grava `lab.palavras_vetores` e `lab.frases_vetores` | Não |
| `buscar.py` | A busca em SQL com `array_cosine_similarity` | **Sim** (missão 4) |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

## Missões

1. **As contas com vetores.** Complete as cinco funções de `vetores.py`, seguindo as seções 2 e 3 do texto. Os testes usam o exemplo resolvido da aula (banana, uva e notebook) e pegam os dois erros mais comuns: NaN com vetor nulo e `np.argsort` na ordem errada.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-2 -k vetores
   ```

2. **Embeddings por contagem.** Complete `coocorrencia`, `ppmi`, `reduzir`, `vizinhos` e `vetor_frase` em `embeddings.py` (seções 5 a 7 e 10). Os testes conferem a matriz 4 × 5 do exemplo da seção 6 (PPMI de banana com madura = 1,445), a fronteira entre frases, a SVD sem depender de sinais e a média normalizada. No fim, treinam com o corpus de 2.000 frases e exigem que os 5 vizinhos de banana sejam as outras frutas.
   ```powershell
   uv run pytest aula-1-2 -k embeddings
   ```

3. **Treine e grave no DuckDB.**
   ```powershell
   uv run aula-1-2/gravar_duckdb.py
   ```
   O script gera o corpus, chama as suas funções (janela 2, k = 8) e grava `lab.palavras_vetores (palavra VARCHAR, vetor FLOAT[8])`, `lab.frases_vetores (id, categoria, frase, vetor FLOAT[8])` e `lab.embeddings_info`. Leia a saída: quanto da energia os 8 temas guardam? Quem são os vizinhos de `doce` e de `quente`?

4. **A busca em SQL.** Implemente `carregar_palavras` e `buscar_sql` em `buscar.py` (seção 12). O vetor da consulta vai como parâmetro (`?::FLOAT[8]`), e a ordenação é feita pelo banco. Depois, rode consultas suas:
   ```powershell
   uv run aula-1-2/buscar.py "uva doce"
   uv run aula-1-2/buscar.py "bateria acabou"
   uv run aula-1-2/buscar.py "café quente"
   uv run aula-1-2/buscar.py "laranja não azeda"
   uv run aula-1-2/buscar.py "pitaya"
   ```
   Os testes conferem que o top 5 do SQL é igual ao do NumPy (o seu `matriz_cosseno` + `top_k`), que uma consulta sem palavra conhecida devolve lista vazia e que "uva doce" traz só frases de fruta, com pelo menos uma sem nenhuma das duas palavras.

5. **Relatório.** Escreva `labs/aula-1-2/RELATORIO.md` com três seções:
   - `## Vizinhos`: os vizinhos que você viu (com os cossenos), a separação das categorias e a energia guardada pela SVD;
   - `## Busca`: o top 5 de "uva doce" e de pelo menos mais uma consulta sua, e o que mostra a frase que não tem nenhuma palavra da consulta;
   - `## Limites`: pelo menos dois casos concretos que você testou e falharam ou enganaram (negação, antônimos, palavra fora do vocabulário, números, correspondência exata), cada um com a explicação pela seção 13 do texto.

6. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-2
   ```
   Depois, no Claude Code: **corrige a aula 1.2**.

## Desafio extra (não vale nota)

Duas opções:
- **Quantização int8.** Converta os vetores de frase para `int8` (multiplique por 127 e arredonde), refaça a busca com os inteiros e meça o *recall@5*: quantos dos 5 resultados da busca em `float` continuam no top 5. Compare com a quantização binária (só o sinal de cada coordenada).
- **Busca híbrida.** Some ao cosseno um bônus de 0,05 por palavra da consulta que aparece na frase e veja "A bateria do celular acabou" subir para o primeiro lugar em "bateria acabou".

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-2`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código vetorizado e seguro:** `matriz_cosseno` e `ppmi` usam operações de matriz do NumPy (sem laços célula a célula); o vetor nulo é tratado sem NaN; o SQL recebe o vetor como parâmetro.
2. **Leitura dos resultados:** o relatório explica, com os números medidos, por que as categorias se separam (hipótese distribucional, PPMI tirando o peso das palavras comuns, SVD juntando colunas) e por que "uva doce" traz frases sem "uva".
3. **Limites com evidência:** os casos de falha vêm com a consulta, o resultado e a causa (stopword, contexto compartilhado, vocabulário fechado, compressão), e o relatório diz o que faria num sistema real (busca híbrida, modelo de frase, filtro por metadado).
