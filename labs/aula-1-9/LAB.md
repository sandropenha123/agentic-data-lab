# Lab da Aula 1.9: um mini-RAG com a sua própria busca

Você vai construir a parte de recuperação de um RAG do zero (normalização, radical e BM25), ligar essa busca ao Haiku com documentos em tags XML e citação obrigatória, e medir as duas pontas: a recuperação (recall@3 e MRR) e a resposta (citação e fato certos, e "não consta" quando a base não responde). Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `base.py` | A base de conhecimento da Loja Aurora (fictícia), as perguntas e o script que grava `lab.documentos` | Não |
| `busca.py` | A sua busca: `normalizar(texto)` e `recuperar(pergunta, k)`, com o contrato no docstring | **Sim** (missão 2) |
| `rag.py` | O mini-RAG: usa a sua busca, monta o prompt e faz 10 chamadas ao Haiku | Não |
| `avaliacao.py` | A avaliação da busca e do RAG (o contrato está no docstring) | **Sim** (missão 4) |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

## Missões

1. **Grave a base.**
   ```powershell
   cd E:\Curso-IA\labs
   uv run aula-1-9/base.py
   ```
   São 9 documentos curtos com as políticas da loja (trocas, frete, pagamento, garantia, fidelidade, cancelamento, atendimento, privacidade e retirada), em `lab.documentos`.

2. **Implemente a busca.** Complete `normalizar` e `recuperar` em `busca.py`, seguindo as seções 3 e 4 do texto: minúsculas, sem acento, sem stopwords, radical de 5 letras e BM25 com `K1 = 1,2` e `B = 0,75`. A função abre o banco em modo somente leitura e fecha antes de sair.
   ```powershell
   uv run pytest aula-1-9 -k busca
   ```
   Os testes conferem a normalização, o contrato do resultado, a ordenação, o BM25 contra a conta à mão, a conexão com o banco e o recall@3 (pelo menos 8 de 9).

3. **Rode o mini-RAG.**
   ```powershell
   uv run aula-1-9/rag.py --mostrar r1
   uv run aula-1-9/rag.py
   ```
   O `--mostrar` imprime o prompt com contexto de uma pergunta, sem chamar o Claude: confira os documentos no topo, as tags `<source>` e as regras de citação. Depois, são 10 chamadas ao Haiku pela sua assinatura: 5 perguntas, cada uma sem contexto e com os 3 documentos que a **sua** busca escolheu. Tudo vai para `lab.rag`.

4. **Avalie (com o Claude Code como par).** Escreva `labs/aula-1-9/avaliacao.py` seguindo o docstring do arquivo. Ele mostra o top 3 de cada pergunta de busca, as duas respostas de cada pergunta do RAG e estas linhas exatas, com os seus números:
   ```
   recall@3: 9/9
   mrr@3: 0,94
   rag com citação: 4/4
   ```

5. **Relatório.** Escreva `labs/aula-1-9/RELATORIO.md` com três seções:
   - `## Busca`: recall@3 e MRR, o que o radical e o IDF fizeram em pelo menos uma pergunta, e por que a pergunta b10 ("Dá para dividir em prestações?") falha numa busca lexical;
   - `## RAG`: a diferença entre as respostas sem e com contexto (com exemplos), as citações, e o que aconteceu com a pergunta sem resposta na base;
   - `## Decisão`: para esta base, RAG, contexto longo ou SQL? E para três casos: (a) 40 mil documentos de contratos que mudam toda semana; (b) "qual foi a receita de março por região?"; (c) um manual de 60 mil tokens consultado o dia todo. Justifique com a tabela da seção 12 do texto.

6. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-9
   ```
   Depois, no Claude Code: **corrige a aula 1.9**.

## Desafio extra (não vale nota)

Faça uma busca híbrida: combine o seu BM25 com uma segunda lista ordenada (uma busca vetorial como a da Aula 1.2, se você a tiver, ou uma busca por uma lista de sinônimos escrita à mão, como "prestações → parcelamento") usando o Reciprocal Rank Fusion da seção 6, com `k = 60`. A pergunta b10 passa a achar o d03? O que acontece com as outras?

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-9`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código da busca:** correto e legível; a normalização é a mesma para documentos e perguntas; o BM25 segue a fórmula (IDF, saturação por `K1`, normalização por tamanho com `B`); a conexão com o banco é somente leitura e fechada.
2. **Leitura dos resultados:** o relatório explica, com os números de `lab.rag` e do `avaliacao.py`, por que as respostas sem contexto erram, como as citações permitem conferir a resposta e por que a b10 falha.
3. **Decisão de arquitetura:** a escolha entre RAG, contexto longo e SQL para cada caso usa os critérios do texto (tamanho e volatilidade da base, tipo de pergunta, custo e necessidade de conta exata).
