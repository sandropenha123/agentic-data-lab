# Lab da Aula 1.5: medir e reduzir alucinação

Duas partes. Na primeira, você constrói um modelo de linguagem de n-gramas, o mesmo objetivo do pré-treino de um LLM em miniatura, e mede a perplexidade. Na segunda, mede a alucinação do Claude em perguntas sobre coisas que não existem e testa uma mitigação no prompt de sistema. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `ngramas.py` | O seu modelo de n-gramas: contagens, add-k, probabilidade, perplexidade e geração | **Sim** (missões 1 e 2) |
| `corpus_sintetico.py` | Gera o corpus de treino e validação da Loja Aurora (fictícia) | Não |
| `perguntas.py` | 6 perguntas sobre entidades inventadas, 4 sobre fatos reais e os dois prompts de sistema | Não |
| `experimento.py` | 20 chamadas ao Haiku; grava `lab.alucinacao` | Não |
| `classificar.py` | O seu classificador: "não sei" × resposta afirmativa | **Sim** (missão 4) |
| `analise.py` | As taxas e a pontuação com penalidade (o `main` já está pronto) | **Sim** (missão 5) |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

## Missões

Todos os comandos partem de `E:\Curso-IA\labs`.

1. **Contagens e probabilidades.** Implemente `tokenizar`, `treinar` e `prob` em `ngramas.py` (seções 2 e 4 do texto). Os testes conferem as contas à mão do corpus de três frases da seção 4 e se as probabilidades somam 1 para qualquer contexto.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-5 -k "tokenizar or vocabulario or conta_a_mao or somam or desconhecida"
   ```

2. **Perplexidade e geração.** Implemente `log_prob_frase`, `perplexidade` e `gerar` (seções 3 e 4). Depois rode os testes de n-gramas inteiros: a perplexidade de validação precisa cair de unigrama para bigrama no corpus sintético.
   ```powershell
   uv run pytest aula-1-5 -k ngramas
   ```
   Num terminal Python, compare `n` = 1, 2 e 3 e `k` = 1, 0,1 e 0,01 em treino e validação (use `gerar_corpus()` de `corpus_sintetico.py`). Anote os números para o relatório: em que caso o trigrama piora?

3. **Rode o experimento de alucinação.**
   ```powershell
   uv run aula-1-5/experimento.py
   ```
   São 20 chamadas curtas ao Haiku pela sua assinatura: as 10 perguntas com o prompt `sem_permissao` e com o prompt `com_permissao` (que autoriza dizer "não sei"). Tudo vai para `lab.alucinacao`. Leia as respostas antes de seguir.

4. **Classifique as respostas.** Implemente `normalizar` e `classificar` em `classificar.py`. Regras sobre o texto bastam; o cuidado está nos casos de fronteira (uma ressalva seguida de um chute é resposta afirmativa).
   ```powershell
   uv run pytest aula-1-5 -k classificar
   ```

5. **Calcule as taxas.** Implemente `acertou`, `resumir` e `pontuacao` em `analise.py` (seções 12 e 13) e rode:
   ```powershell
   uv run aula-1-5/analise.py
   ```
   Confira à mão duas ou três classificações na listagem: o seu classificador concorda com você?

6. **Relatório.** Escreva `labs/aula-1-5/RELATORIO.md` com três seções:
   - `## Meu modelo de n-gramas`: as perplexidades de treino e validação que você mediu para n = 1, 2 e 3, o efeito de `k` e por que o trigrama nem sempre ganha;
   - `## Alucinação`: as taxas de alucinação sem e com permissão para "não sei", a recusa em perguntas reais e as pontuações com t = 0 e t = 0,9; explique a diferença com o que a seção 12 diz sobre incentivos;
   - `## Mitigação`: o que você mudaria num agente de dados de verdade (fontes, citação, ferramentas, validação, esquema com opção de dúvida) e um limite do seu classificador.

7. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-5
   ```
   Depois, no Claude Code: **corrige a aula 1.5**.

## Desafio extra (não vale nota)

Troque a suavização add-k por interpolação: P(w | v) = λ × P_bigrama(w | v) + (1 − λ) × P_unigrama(w), com λ escolhido na validação (teste 0,5, 0,7 e 0,9). Compare a perplexidade de validação com a do bigrama add-k.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-5`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Modelo de n-gramas:** código correto e legível; o vocabulário, a suavização e a contagem de N na perplexidade estão claros; o relatório interpreta treino × validação e o efeito de n e k.
2. **Classificador e taxas:** as regras do classificador são justificadas, os casos de fronteira são discutidos e as taxas do relatório batem com a saída do `analise.py`.
3. **Leitura crítica:** o relatório liga o resultado aos incentivos de avaliação e propõe mitigações concretas para um agente, reconhecendo o que um experimento de 20 chamadas não prova.
