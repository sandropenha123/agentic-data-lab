# Lab da Aula 0 — Ambiente

## Missões

1. **Prepare as ferramentas.** Siga os passos 3.1 a 3.3 do texto da aula: uv, git, Claude Code de linha de comando, conta pessoal logada e nenhuma chave de API no ambiente.
2. **Rode o checklist.** Na pasta `E:\Curso-IA\labs`:
   ```powershell
   uv run aula-0/checklist.py
   ```
   Ele testa o ambiente, cria o banco `dados/curso.duckdb`, faz uma chamada curta ao Agent SDK e salva o resultado em `dados/checklist_aula0.json`.
3. **Desafio com o Claude Code.** Abra o Claude Code em `E:\Curso-IA` e peça, com as suas palavras, um script `labs/aula-0/desafio.py` que:
   - leia `dados/checklist_aula0.json`;
   - grave a tabela `lab.ambiente` no `dados/curso.duckdb`, com as colunas `item` (texto), `ok` (verdadeiro/falso) e `detalhe` (texto), uma linha por item;
   - possa rodar várias vezes sem duplicar linhas (idempotente);
   - imprima a tabela no terminal.

   Leia o código antes de aceitar. Depois rode `uv run aula-0/desafio.py` e confira.
4. **Entregue.** No Claude Code, escreva: **corrige a aula 0**.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-0`) | 70% | pytest: proporção de testes que passam |
| Análise do código do desafio | 30% | o Claude, com os critérios abaixo |

Você pode rodar os testes quantas vezes quiser antes de entregar. Na entrega, vale a última correção.

## Análise do Claude (30%)

Cada critério vale de 0 a 1; a soma é convertida para 0 a 3 pontos.

1. **Caminhos:** encontra `dados/` a partir da posição do próprio script, sem caminho fixo como `C:\Users\...`.
2. **Idempotência explicada:** a estratégia (recriar a tabela, `DELETE` antes de inserir, `INSERT OR REPLACE`...) é clara no código.
3. **Leitura:** nomes claros, funções pequenas e mensagens de erro úteis se o JSON não existir.
