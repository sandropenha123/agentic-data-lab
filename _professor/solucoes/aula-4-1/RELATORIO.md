# Relatório da Aula 4.1 (exemplo de referência do professor)

> Este exemplo foi escrito sobre um trace ilustrativo, montado para validar os testes do lab, e não sobre uma execução real do agente. No seu relatório, use os números do SEU trace (`lab.a41_execucoes` e `lab.a41_trace`) e comente o que o seu agente fez de verdade.

## Trace

As seis execuções terminaram assim: p1, p2, p3, p4 e p5 em `success`, p6 em `error_max_turns`. A p1 fez uma única chamada (`participacao_mercado` com `categoria=suco` e `regiao=Nordeste`) e respondeu no segundo turno: dois turnos para uma pergunta com uma ferramenta, porque o turno da chamada e o da resposta final contam separados. A p2 chamou `comparar_precos` duas vezes **na mesma resposta** (fevereiro e março): o resumo mostra `chamadas = 2` e `passos = 2` (a resposta com as duas chamadas e a resposta final), e não 3 passos, porque chamadas em paralelo saem com o mesmo `id_mensagem`.

A p4 (refrigerantes no Sul) é o caso mais instrutivo. Neste exemplo, a primeira chamada pediu `categoria="refrigerante"`, o resultado voltou com `is_error` e a lista de categorias aceitas (a recusa vem da validação de esquema do SDK, antes de a função rodar), e o agente chamou `catalogo` na sequência e respondeu que não há refrigerantes no banco. Foi a mensagem de erro, com os valores aceitos, que permitiu a recuperação em um passo. Outro caminho possível é o modelo ler o `enum` no esquema e responder sem chamar nada. A p5 (preço da Tropik em dezembro de 2027) terminou sem nenhuma chamada: o prompt de sistema manda não prever fora do período, e o agente obedeceu. A p6 é a p1 com `max_turns=1`: o agente fez a chamada, o SDK executou a ferramenta, e o limite estourou antes da resposta final. O `ResultMessage` veio com `error_max_turns`, `resposta` vazia, e a query levantou exceção depois dele, que o runner capturou.

## Custo

| Pergunta | Turnos | Tokens (entrada, saída) | Cache (leitura, gravação) | US$ (SDK) | US$ (estimado) |
|---|---|---|---|---|---|
| p1 | 2 | 310, 410 | 4.900, 2.600 | 0,000628 | 0,000610 |
| p2 | 2 | 520, 520 | 4.900, 2.600 | 0,000707 | 0,000686 |
| p3 | 3 | 800, 760 | 9.800, 2.600 | 0,000909 | 0,000883 |
| p4 | 3 | 900, 330 | 9.800, 2.600 | 0,000698 | 0,000678 |
| p5 | 1 | 250, 120 | 0, 2.600 | 0,000422 | 0,000410 |
| p6 | 1 | 260, 90 | 0, 2.600 | 0,000408 | 0,000396 |

As seis execuções somam US$ 0,0037 pela minha conta (US$ 0,0038 pelo campo `total_cost_usd` do SDK, 3% acima neste trace ilustrativo). Num trace real a distância pode ser maior: a minha conta usa a gravação de cache de 5 minutos (1,25x), e numa assinatura o cache pode ter prazo de 1 hora, cuja gravação custa 2x. Uma pergunta respondida custa em média US$ 0,00065 no Haiku 5.5. Com 200 perguntas por dia, são cerca de US$ 0,13 por dia ao preço de lista da API. Os mesmos tokens no Sonnet 5.5 custariam US$ 0,07 só nas seis execuções (US$ 0,0703), ou seja, 19 vezes mais, e no Opus 5.5 US$ 0,14. Como o lab roda pela assinatura, não pago esse valor: ele mede quanto do limite do plano cada pergunta consome e quanto custaria numa conta de API. A parte dominante é a gravação de cache dos 2.600 tokens fixos (prompt de sistema mais os esquemas das quatro ferramentas) na primeira chamada de cada execução: 2.600 x 1,25 x 0,10 = US$ 0,000325 de US$ 0,00061 na p1, mais da metade.

## Desenho das ferramentas

Quatro decisões fizeram diferença. (1) Os campos `categoria` e `regiao` são `enum` no esquema: o SDK recusa o valor inventado com a lista dos aceitos, e foi isso que transformou o erro da p4 em recuperação. A função valida de novo, para as regras que o esquema não expressa (o período) e para chamadas diretas. (2) A ferramenta agrega no banco: `participacao_mercado` devolve 12 linhas (cerca de 1,4 mil caracteres) em vez das 480 linhas de vendas (cerca de 45 mil caracteres em JSON), e `limitar` corta em 15 linhas com aviso. (3) Cada descrição diz o que devolve e quando usar, inclusive o aviso de `variacao_vendas` de que a receita tem sazonalidade e a fatia de mercado se pergunta a `participacao_mercado`. (4) As quatro ferramentas são somente leitura e estão anotadas com `readOnlyHint`, o que permite chamadas em paralelo, como a p2 fez.

O que eu mudaria: uma ferramenta de ranking de regiões (hoje o agente precisa de cinco linhas de `participacao_mercado` com `agrupar_por=regiao` e comparar sozinho), e um campo `mes_de_mudanca` calculado na ferramenta, porque achar o mês em que a série mudou de patamar é aritmética, e aritmética é tarefa para código, não para o modelo.
