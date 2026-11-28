# Lab da Aula 1.8: extração validada com contexto sob orçamento

Você vai construir as duas peças que todo agente de extração precisa: um **montador de contexto** que decide o que entra no prompt sem estourar o orçamento, e um **validador de JSON Schema** que confere a saída do modelo e gera mensagens de erro boas o bastante para o próprio modelo se corrigir. Depois, liga as duas peças num extrator de pedidos com o Haiku. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `esquema.py` | O seu validador: `validar(obj, esquema)`, com o contrato no docstring | **Sim** (missão 1) |
| `contexto.py` | O seu montador: `montar_contexto(itens, orcamento, estimar_tokens)` | **Sim** (missão 2) |
| `pedidos.py` | Os 8 pedidos fictícios, o esquema do pedido, as regras de negócio, o gabarito e o orçamento | Não |
| `extrair.py` | Monta o prompt com o seu montador, chama o Haiku, valida com o seu validador e tenta de novo com os erros | Não |
| `resumo_extracoes.py` | O resumo das extrações | **Você cria** (missão 4) |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

## Missões

1. **Implemente o validador.** Complete `validar` em `esquema.py`, seguindo a seção 11 do texto. Ele devolve a lista de **todos** os erros, cada um no formato `"<caminho>: <problema>"` (por exemplo, `$.itens[1].quantidade: 0 é menor que o mínimo 1`). Cuidado com as duas armadilhas da seção 11: em Python, `True` é um `int`; e o `pattern` do JSON Schema é uma busca, não um casamento do texto inteiro.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-8 -k esquema
   ```

2. **Implemente o montador de contexto.** Complete `montar_contexto` em `contexto.py`, seguindo a seção 6 do texto: obrigatórios primeiro, depois por prioridade; inteiro, resumo, truncado com aviso ou omitido; e os blocos devolvidos na ordem original.
   ```powershell
   uv run pytest aula-1-8 -k contexto
   uv run aula-1-8/extrair.py --simular
   uv run aula-1-8/extrair.py --mostrar p05
   ```
   O `--simular` não chama o Claude: mostra, para cada pedido, quantos tokens o prompt teria e o que o seu montador fez com cada peça. O `--mostrar p05` imprime o prompt inteiro do pedido com histórico longo. Confira se o corte faz sentido.

3. **Extraia os pedidos.**
   ```powershell
   uv run aula-1-8/extrair.py
   ```
   São de 8 a 16 chamadas curtas ao Haiku pela sua assinatura: uma por pedido e, se a resposta não passar no seu validador ou nas regras de negócio, uma nova tentativa com a resposta anterior e a lista de erros. Cada tentativa vira uma linha em `lab.extracoes`. Um dos pedidos tem um erro no próprio documento: observe o que acontece com ele.

4. **Resuma (com o Claude Code).** Peça ao Claude Code um script `labs/aula-1-8/resumo_extracoes.py` que leia `lab.extracoes` (em modo somente leitura) e imprima uma linha por tentativa (pedido, tentativa, válido ou erros, tokens) e, no fim, exatamente estas três linhas:
   ```
   válidos na primeira tentativa: 5/8
   válidos no final: 7/8
   tokens de entrada: 123456
   ```
   com os números do seu banco (os tokens de entrada somam todas as tentativas).

5. **Relatório.** Escreva `labs/aula-1-8/RELATORIO.md` com três seções:
   - `## Contexto`: o que o montador fez no p05 e nas novas tentativas, se o corte tirou informação ou ruído, e a diferença entre os tokens estimados e os medidos (de onde vem?);
   - `## Extração`: quantos pedidos passaram de primeira e no final, quais erros apareceram e se a lista de erros bastou para o modelo corrigir; o que aconteceu com o pedido que tem erro no documento e para onde ele deveria ir;
   - `## Produção`: a conta de custo para 10.000 pedidos por dia no Haiku 5.5, usando a **sua** taxa de nova tentativa e os tokens médios por chamada, em US$, com a conta escrita; e o que você mudaria para produção (seções 10 a 12 do texto).

6. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-8
   ```
   Depois, no Claude Code: **corrige a aula 1.8**.

## Desafio extra (não vale nota)

Crie uma variante do `extrair.py` que use a saída estruturada do Agent SDK (`output_format={"type": "json_schema", "schema": ESQUEMA_PEDIDO}` nas opções, com o resultado em `ResultMessage.structured_output`, seção 10 do texto) e compare com o seu laço: quantas chamadas, quantos tokens e quantos pedidos válidos. Repare que a regra "itens + frete = total" continua sendo sua: nenhum esquema a expressa.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-8`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código do validador e do montador:** corretos e legíveis; o validador junta todos os erros com caminhos precisos e mensagens que dizem o esperado e o recebido; o montador separa a decisão (por prioridade) da montagem (na ordem original) e nunca estoura o orçamento.
2. **Leitura das extrações:** o relatório explica, com os números de `lab.extracoes`, que erros apareceram, se a nova tentativa resolveu, por que o pedido com erro no documento não deve ser "consertado" pelo modelo e por que os tokens medidos diferem dos estimados.
3. **Decisões de produção:** a conta de custo usa a taxa de nova tentativa medida e está escrita passo a passo; as mudanças propostas (saída estruturada da API, regras de negócio no código, fila de revisão, limites de tentativas) são coerentes com o texto.
