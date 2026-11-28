# Relatório da Aula 1.8 (referência do professor, com dados sintéticos)

## Contexto
Com orçamento de 1.100 tokens estimados, sete documentos couberam inteiros (cerca de 800 tokens). No p05, o histórico de 805 tokens foi truncado e entrou só o começo, com o aviso; o pedido válido está no documento, então o corte tirou ruído (a versão cancelada) em vez de informação. Nas novas tentativas, a correção obrigatória empurrou o exemplo para o resumo. A estimativa de 2,5 caracteres por token ficou longe do uso real porque o Agent SDK soma cerca de 14 mil tokens fixos por chamada.

## Extração
5 de 8 pedidos saíram válidos na primeira tentativa; com a nova tentativa, 7 de 8. Os erros foram de formato (data em dd/mm/aaaa, total como texto, CNPJ sem pontuação, campo a mais) e todos se corrigiram com a lista de erros. O p07 continuou inválido porque o próprio documento soma 600,00 e diz 620,00: o modelo manteve o valor do documento, e o pedido deve ir para revisão humana.

## Produção
Taxa de nova tentativa medida: 3 de 8 (37,5%). Para 10.000 pedidos por dia no Haiku 5.5, com 1.000 tokens de entrada e 220 de saída por chamada: 13.750 chamadas, 13,75 milhões de tokens de entrada (US$ 1,38) e 3,0 milhões de saída (US$ 1,51), cerca de US$ 2,89 por dia. Em produção eu usaria output_config.format para garantir a forma, manteria a regra de negócio no código e mandaria os inválidos para uma fila de revisão.
