# Lab da Aula 1.7: um classificador com conjunto de avaliação

Você vai escrever três versões de um prompt que classifica mensagens de clientes, medir cada uma num conjunto rotulado e decidir com números qual fica. O lab tem as duas metades do trabalho real: escrever o prompt e construir o avaliador que diz se ele melhorou. Tempo estimado: 1h30.

Arquivos da pasta:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `mensagens.py` | As 24 mensagens rotuladas (12 de dev, 12 de teste), as 5 categorias e utilitários | Não |
| `prompts/v1.txt`, `v2.txt`, `v3.txt` | As três versões do seu prompt | **Você cria** (missão 2) |
| `rodar.py` | Roda as três versões no Haiku, nos dois conjuntos, duas vezes cada (12 chamadas) | Não |
| `avaliar.py` | O seu avaliador: funções com o contrato no docstring e o `main()` | **Sim** (missões 1 e 4) |
| `test_aula_1_7.py` | Os testes automáticos | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 5) |

As categorias são `entrega`, `pagamento`, `troca`, `produto` e `cadastro`. O `rodar.py` troca o marcador `{mensagens}` do seu prompt por 12 linhas assim: `<mensagem id="m01">texto da mensagem</mensagem>`. A resposta que o avaliador sabe ler é uma linha por mensagem no formato `m01: entrega`.

## Missões

1. **Implemente as funções de medida de `avaliar.py`**: `ler_resposta` (lê a resposta do modelo, tolerando marcadores, negrito e acentos, e marca como inválido o que fugir do formato), `acuracia`, `taxa_formato_valido`, `matriz_confusao`, `precisao_revocacao`, `resumir` (média das repetições por versão e conjunto) e `melhor_versao` (escolhe pelo dev).
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-1-7 -k "ler or acuracia or formato or matriz or precisao or resumir or melhor"
   ```

2. **Escreva as três versões do prompt** em `labs/aula-1-7/prompts/`. Mude uma coisa por versão, para saber o efeito de cada mudança.
   - `v1.txt`, a versão vaga: uma frase pedindo para classificar, e o marcador `{mensagens}`. Sem lista de categorias;
   - `v2.txt`, a versão estruturada (seções 2 a 7 do texto): começa com uma linha `### sistema`, seguida do papel ("Você é ...") e do motivo da tarefa; depois uma linha `### usuario` e os blocos `<instrucoes>`, `<categorias>` (as cinco, cada uma definida), `<formato>` (o formato `id: categoria`) e `<mensagens>{mensagens}</mensagens>`;
   - `v3.txt`: a v2 mais um bloco `<exemplos>` com 3 a 5 `<exemplo>`, cada um com `<mensagem>` e `<categoria>`, cobrindo pelo menos 3 categorias. **Escreva exemplos novos**: copiar mensagens do dev ou do teste infla a medida (seção 13), e um teste confere isso.
   ```powershell
   uv run pytest aula-1-7 -k prompts
   ```
   Antes de rodar, mostre a v2 para alguém (ou para o Claude Code, sem contexto) e pergunte se daria para classificar só com ela. É o teste do colega novo da seção 1.

3. **Rode as três versões.**
   ```powershell
   uv run aula-1-7/rodar.py
   ```
   São 12 chamadas ao Haiku pela sua assinatura (3 versões × 2 conjuntos × 2 repetições), cada uma com as 12 mensagens de um conjunto. A tabela `lab.prompt_respostas` guarda a resposta bruta e a impressão digital de cada prompt: se você mudar um arquivo depois, os testes pedem para rodar de novo.

4. **Imprima as métricas.** Implemente `carregar_linhas()` e `main()` no formato do docstring e rode:
   ```powershell
   uv run aula-1-7/avaliar.py
   ```
   Escolha a versão pelo **dev** e só então olhe o resultado dela no **teste**. Abra as respostas brutas no banco das mensagens que erraram.

5. **Relatório.** Escreva `labs/aula-1-7/RELATORIO.md` com três seções:
   - `## Versões`: o que cada versão mudou e por quê;
   - `## Resultados`: acurácia e formato válido de cada versão no dev e no teste, a variação entre as repetições e o que o tamanho do conjunto permite concluir;
   - `## Erros`: a matriz de confusão da versão escolhida no teste, quais fronteiras confundem o modelo e qual seria a próxima mudança, sem sobreajustar ao teste.
   ```powershell
   uv run pytest aula-1-7
   ```
   Depois, no Claude Code: **corrige a aula 1.7**.

## Desafio extra (não vale nota)

Crie uma `v4.txt` com as mensagens no topo e as instruções depois (seção 6) e acrescente `"v4"` a `VERSOES` em `rodar.py` (mais 4 chamadas). A ordem mudou alguma coisa com entradas tão curtas? Depois, troque o esforço do `rodar.py` para `low` e compare a v3 nos dois esforços: acurácia, tokens de saída e duração.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-1-7`) | 70% | pytest |
| Análise dos prompts, do código e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Prompts:** a v2 explica o motivo da tarefa e define cada categoria pelo que o cliente quer resolver; os exemplos da v3 são novos, diversos e ficam nas fronteiras difíceis; cada versão muda uma coisa só.
2. **Avaliador:** leitura tolerante ao formato sem aceitar categoria inventada; a acurácia conta o inválido como erro; o código é curto e legível.
3. **Leitura dos resultados:** a escolha é feita no dev e reportada no teste; o relatório usa a matriz de confusão e a variação entre repetições, reconhece o tamanho do conjunto e propõe a próxima mudança sem olhar o teste de novo.
