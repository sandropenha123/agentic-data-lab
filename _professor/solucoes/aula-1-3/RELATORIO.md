# Relatório da Aula 1.3 (solução de referência)

## Mapa de atenção

Na cabeça de conteúdo, em "sentei no banco", a linha de banco ficou [0,46; 0,15; 0,39]: banco olha quase tanto para "sentei" quanto para si mesmo, e pouco para "no". Com a máscara causal, a primeira linha é sempre [1, 0, 0] e tudo acima da diagonal é zero. No multi_cabeca, as duas cabeças dividem o trabalho: em "paguei o boleto no banco", a cabeça 0 (conteúdo) põe 0,60 em "paguei", e a cabeça 1 (gramática) põe 0,40 em "o" e 0,40 em "no". A mesma frase, dois mapas diferentes.

## Contexto

Antes da atenção, banco tem cosseno 0,71 com assento e 0,71 com dinheiro: é ambíguo. Depois da atenção e da conexão residual, em "sentei no banco" o vetor vai para 0,82 com assento e 0,44 com dinheiro; em "paguei o boleto no banco", para 0,42 e 0,82. O token é o mesmo, a tabela é a mesma, mas o vetor final depende das palavras em volta: é o embedding contextual da Aula 1.2, agora com a conta feita.

## Custo

De 256 para 2048 tokens (8 vezes mais), as notas foram de 65.536 para 4.194.304 (64 vezes) e o tempo de 0,8 ms para 62,3 ms (cerca de 81 vezes). A matriz de pesos passou de 0,5 MB para 33,6 MB. O crescimento é quadrático: dobrar o contexto quadruplica a conta da atenção. Para um agente, isso quer dizer que despejar resultados enormes no contexto custa caro em tempo e dinheiro, e que o cache de prompt (que reaproveita as chaves e valores de um prefixo idêntico) é a maneira de não pagar duas vezes pela mesma parte.
