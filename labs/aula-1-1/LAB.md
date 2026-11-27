# Lab da Aula 1.1 — Um tokenizador BPE do zero

Você vai construir um tokenizador BPE, treiná-lo em português e comparar o que ele faz com o que o Claude faz. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `bpe.py` | O seu tokenizador: quatro funções com o contrato no docstring | **Sim** (missão 1) |
| `corpus_pt.txt` | O texto desta aula, em texto puro: o corpus de treino | Não |
| `textos.py` | Os seis textos das medições | Não |
| `treinar_corpus.py` | Treina o seu BPE no corpus e mostra o resultado | Não |
| `medir_claude.py` | Mede os tokens do Claude nos seis textos | Não |
| `comparar.py` | A comparação entre o Claude e o seu BPE | **Você cria** (missão 4) |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

## Missões

1. **Implemente o BPE.** Complete `treinar`, `codificar`, `decodificar` e `fertilidade` em `bpe.py`, seguindo o pseudocódigo da seção 6 do texto. Pode usar o Claude Code como par, mas entenda cada linha: a correção analisa o seu código. Teste só essa parte com:
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-1 -k bpe
   ```
   Os testes conferem as 6 junções do exemplo da aula, palavras novas, o caso `a a a`, a ida e volta, a fertilidade, a compressão no corpus e o tempo de treino (menos de 60 s para 300 junções).

2. **Treine no corpus em português.**
   ```powershell
   uv run aula-1-1/treinar_corpus.py
   ```
   Observe as primeiras junções (por que tantas terminam em `_`?), a compressão e a fertilidade em português e em inglês. As junções ficam em `dados/bpe_juncoes_aula11.json`.

3. **Meça os tokens do Claude.**
   ```powershell
   uv run aula-1-1/medir_claude.py
   ```
   São 7 chamadas curtas ao Haiku pela sua assinatura: uma chamada mínima (`base`) e seis textos. Os tokens de cada texto são a diferença para a chamada mínima (`tokens_conteudo`). Tudo vai para `lab.tokens_claude`.

4. **Compare (com o Claude Code).** Peça ao Claude Code um script `labs/aula-1-1/comparar.py` que leia `lab.tokens_claude` e as junções de `dados/bpe_juncoes_aula11.json` e imprima uma tabela com, para cada um dos seis textos (`prosa-pt`, `prosa-en`, `sql`, `json`, `numeros`, `codigo`):
   - palavras e caracteres;
   - tokens do Claude (`tokens_conteudo`), fertilidade do Claude (tokens ÷ palavras) e caracteres por token;
   - fertilidade do seu BPE (use `bpe.fertilidade` com as junções gravadas).

   No fim, uma linha exatamente no formato `razão pt/en (Claude): 1,23`, com `tokens_conteudo` de `prosa-pt` dividido pelo de `prosa-en`.

5. **Relatório.** Escreva `labs/aula-1-1/RELATORIO.md` com três seções:
   - `## Meu tokenizador`: o que as primeiras junções revelam sobre o corpus, a compressão e a diferença de fertilidade entre português e inglês no seu BPE;
   - `## Claude`: a razão pt/en medida, qual tipo de conteúdo gastou mais tokens por caractere e por quê, e como o Claude se compara ao seu BPE;
   - `## Custo`: refaça a conta da seção 12 (100 mil mensagens de 60 palavras, 400 tokens fixos, 15 de saída) usando a fertilidade que **você** mediu para `prosa-pt`, no Haiku 5.5 e no Opus 5.5, com os valores em US$ e a conta escrita.

6. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-1
   ```
   Depois, no Claude Code: **corrige a aula 1.1**.

## Desafio extra (não vale nota)

Transforme o seu BPE em byte-level: em vez de caracteres, comece com os bytes UTF-8 de cada palavra (`list(palavra.encode("utf-8"))`) e faça `decodificar` reconstruir os bytes antes de converter para texto. Compare a fertilidade em `ação, coração` nas duas versões.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-1`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código do BPE:** correto e legível; trabalha com palavras distintas e frequências; o desempate e a substituição sem sobreposição estão claros no código.
2. **Leitura das medições:** o relatório explica, com os números medidos, a diferença entre português e inglês e entre os tipos de conteúdo, ligando ao que o texto diz sobre corpus, bytes e pré-tokenização.
3. **Conta de custo:** a conta usa a fertilidade medida, está escrita passo a passo, e os valores batem com os preços da aula.
