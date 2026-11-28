# Lab da Aula 1.3: atenção em NumPy

Você vai escrever, do zero, as peças de um bloco de transformer: softmax estável, máscara causal, atenção com escala, codificação posicional, várias cabeças, KV cache e o bloco com conexões residuais. Depois, usa as suas funções para ver o mapa de atenção de frases de brinquedo e para medir o custo quadrático. Nada aqui chama o Claude. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `atencao.py` | As oito funções, com o contrato no docstring | **Sim** (missões 1 a 4) |
| `explorar.py` | Mapa de atenção de "sentei no banco" e "paguei o boleto no banco", com embeddings feitos à mão; grava `lab.atencao_mapa` e `lab.atencao_contexto` | Não |
| `medir_custo.py` | Mede a sua `atencao` com 256 a 2048 tokens; grava `lab.atencao_custo` | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

## Missões

1. **Softmax e máscara.** Implemente `softmax` (estável, seção 6) e `mascara_causal` (seção 7).
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-3 -k "softmax or mascara"
   ```
   Os testes conferem `softmax([1, 2, 3])`, a estabilidade com `[1000, 1001, 1002]` (sem aviso de overflow) e o `-inf` virando peso zero.

2. **A atenção.** Implemente `atencao(Q, K, V, mascara)` (seções 4 e 5).
   ```powershell
   uv run pytest aula-1-3 -k atencao
   ```
   O primeiro teste é o exemplo resolvido da aula ("sentei no banco", d = 2): os pesos de "banco" têm de dar 0,576, 0,140 e 0,284. Os outros pegam a falta da divisão por √d, a máscara aplicada depois da softmax e o vazamento do futuro.

3. **Posição e várias cabeças.** Implemente `codificacao_posicional` (seção 2) e `multi_cabeca` (seção 8).
   ```powershell
   uv run pytest aula-1-3 -k "posicional or cabecas"
   ```
   Com 1 cabeça, `multi_cabeca` tem de ser idêntica à atenção simples; com 3, cada cabeça usa as suas 2 colunas.

4. **KV cache e o bloco.** Implemente `passo_com_cache` (seção 12), `normalizar_camada` e `bloco` (seção 9).
   ```powershell
   uv run pytest aula-1-3 -k "cache or bloco"
   ```
   Gerar token a token com o cache tem de dar exatamente a atenção causal completa. Com os pesos zerados, o bloco devolve a própria entrada: é a conexão residual.

5. **Explore e meça.**
   ```powershell
   uv run aula-1-3/explorar.py
   uv run aula-1-3/medir_custo.py
   ```
   O primeiro mostra, com as suas funções, para onde "banco" olha em cada frase, o que cada uma das duas cabeças faz e como o vetor de "banco" muda com o contexto. O segundo cronometra a sua atenção com 256, 512, 1024 e 2048 tokens.

6. **Relatório.** Escreva `labs/aula-1-3/RELATORIO.md` com três seções:
   - `## Mapa de atenção`: os pesos da linha de "banco" nas duas frases e o que cada cabeça de `multi_cabeca` olha;
   - `## Contexto`: os cossenos de "banco" com assento e dinheiro antes e depois da atenção, e a ligação com os embeddings contextuais da Aula 1.2;
   - `## Custo`: os tempos que você mediu, a razão entre 2048 e 256 tokens comparada com a conta quadrática (64 vezes), e uma consequência para um agente que lê resultados grandes de ferramentas.

7. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-3
   ```
   Depois, no Claude Code: **corrige a aula 1.3**.

## Desafio extra (não vale nota)

Monte uma pilha de 4 blocos com pesos aleatórios pequenos (`0.1 * rng.standard_normal(...)`) e acompanhe o cosseno entre os vetores de "banco" das duas frases a cada camada. Depois, tire a conexão residual e veja o que acontece com a norma dos vetores ao longo das camadas.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-3`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código vetorizado e fiel à fórmula:** a atenção usa produtos de matriz (sem laços por par de tokens), a escala por √d e a máscara antes da softmax estão claras, e `multi_cabeca` reaproveita `atencao`.
2. **Leitura do mapa e do contexto:** o relatório explica, com os pesos medidos, por que "banco" pende para assento numa frase e para dinheiro na outra, e o papel da conexão residual.
3. **Custo com números:** a seção de custo compara a razão medida com a conta quadrática, explica as diferenças e tira uma consequência concreta para o desenho de agentes (contexto longo, posição da informação, cache de prompt).
