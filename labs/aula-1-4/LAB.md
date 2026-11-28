# Lab da Aula 1.4: um amostrador do zero

Você vai construir a peça que transforma logits em texto: softmax com temperatura, gulosa, top-k, top-p, o sorteio, a geração token a token e a decodificação restrita por gramática. Depois, vai fazer as contas de KV cache e de latência e medir a variação e o tempo até o primeiro token do Claude. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `amostrador.py` | O seu amostrador: dez funções com o contrato no docstring | **Sim** (missões 1 a 4) |
| `modelo_bigramas.py` | Um modelo de linguagem de brinquedo que devolve logits | Não |
| `formato.py` | Uma gramática mínima: `{ status : <valor> }` | Não |
| `explorar.py` | Usa o seu amostrador para mostrar o efeito de cada botão | Não |
| `medir_claude.py` | 10 chamadas ao Haiku: variação e latência | Não |
| `resumo_claude.py` | Resume as medições com a sua `taxa_geracao` | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

## Missões

Todos os comandos partem de `E:\Curso-IA\labs`.

1. **Softmax, temperatura e gulosa.** Implemente `softmax_temperatura` e `guloso` (seções 3 a 5 do texto). Cuidado com a estabilidade: subtraia o maior logit antes do `exp`.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-4 -k "softmax or temperatura or guloso"
   ```

2. **Top-k, top-p e o sorteio.** Implemente `filtrar_top_k`, `filtrar_top_p` e `amostrar` (seções 4 e 6). O sorteio usa a acumulada: um único `rng.random()` por chamada, índices em ordem crescente. Os testes conferem as contas da aula, o corte do top-p no lugar certo e as frequências em 20 mil sorteios com semente fixa.
   ```powershell
   uv run pytest aula-1-4 -k "top or amostrar"
   ```

3. **Geração e decodificação restrita.** Implemente `mascara_permitidos` e `gerar` (seções 9 e 12). Com a gramática de `formato.py`, toda saída precisa sair no formato `{ status : <valor> }`, mesmo com temperatura alta.
   ```powershell
   uv run pytest aula-1-4 -k "gerar or mascara or restrita"
   ```

4. **KV cache e latência.** Implemente `custo_kv_cache`, `tempo_resposta` e `taxa_geracao` (seções 10 e 11). Depois rode a exploração e observe as tabelas:
   ```powershell
   uv run aula-1-4/explorar.py
   ```
   Repare em quantas frases distintas cada configuração produz, em quantas saídas válidas a gramática garante e em quanto o KV cache cresce com o contexto.

5. **Meça o Claude.**
   ```powershell
   uv run aula-1-4/medir_claude.py
   uv run aula-1-4/resumo_claude.py
   ```
   São 10 chamadas curtas ao Haiku pela sua assinatura: o mesmo pedido criativo 6 vezes, uma classificação 2 vezes e um parágrafo longo 2 vezes. O script mede o tempo até o primeiro token de texto (TTFT) com streaming de mensagens parciais. Tudo vai para `lab.amostragem_claude`.

6. **Relatório.** Escreva `labs/aula-1-4/RELATORIO.md` com três seções:
   - `## Meu amostrador`: o que a tabela de temperatura e as gerações do `explorar.py` mostraram (cite números), e por que a gramática acerta 100% do formato;
   - `## Variação no Claude`: quantas respostas distintas saíram nos 6 pedidos iguais e nos 2 de classificação, por que isso acontece sem você mexer em temperatura e o que você faria num agente que precisa de saída estável;
   - `## Latência`: o TTFT e os tokens por segundo medidos na resposta longa, a parte do tempo que ficou fora da API e uma estimativa, com a conta, do tempo de um agente que faz 5 chamadas seguidas com respostas de 300 tokens.

7. **Teste e entregue.**
   ```powershell
   uv run pytest aula-1-4
   ```
   Depois, no Claude Code: **corrige a aula 1.4**.

## Desafio extra (não vale nota)

Implemente `busca_em_feixe(modelo, largura, n_max)` sobre o `ModeloBigramas`, somando log-probabilidades, e compare a frase que ela encontra com a da gulosa. Depois, acrescente uma penalidade de repetição a `gerar` (divida por 1,2 os logits positivos dos tokens já gerados) e veja o efeito com T = 1.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-4`) | 70% | pytest |
| Análise do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Código do amostrador:** correto e legível; a softmax é estável; a ordem temperatura, top-k e top-p está explícita; o sorteio pela acumulada e os desempates estão claros no código.
2. **Leitura dos experimentos:** o relatório explica, com os números do `explorar.py`, o efeito da temperatura e dos filtros, e por que a máscara garante o formato e a gulosa não garante qualidade.
3. **Claude e latência:** o relatório interpreta a variação medida sem os botões de amostragem, separa TTFT e tokens por segundo e faz a conta do agente de 5 chamadas de forma coerente com o que mediu.
