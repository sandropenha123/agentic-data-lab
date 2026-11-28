# Relatório da Aula 1.2 (solução de referência)

## Vizinhos

Com janela 2, PPMI e SVD para k = 8, o vocabulário de 94 palavras se separou nas quatro categorias. Os 4 vizinhos de banana são goiaba, laranja, uva e pera, todos com cosseno 1,00; o mesmo acontece com notebook (monitor, teclado, tablet, celular) e com recife. sim(banana, maçã) = 1,00 e sim(banana, notebook) = 0,01. As palavras de contexto ficam perto das suas categorias, mas não colam nelas: doce tem como vizinhos madura (0,99), sobremesa e fresca (0,98). Os 8 temas guardam 65% da energia da matriz PPMI.

## Busca

Para "uva doce", as 5 primeiras frases são todas de fruta, e nenhuma delas contém uva ou doce: "Banana madura com goiaba na feira" (0,999) vem em primeiro. A frase 1, a única com "uva", nem entrou no top 5. É a generalização em ação, e também o seu preço: com 8 dimensões, todas as frutas viraram quase o mesmo ponto, e a identidade da palavra se perdeu. O top 5 do SQL (array_cosine_similarity) bateu com o do NumPy em todas as consultas que testei.

## Limites

1. Negação: "laranja não azeda" devolve as mesmas frutas que "laranja azeda", porque "não" é stopword e, mesmo que não fosse, a média dilui uma palavra só.
2. Antônimos: quente e gelado têm cosseno 0,98, porque aparecem nos mesmos contextos. "café quente" traz "Refrigerante gelado na garrafa" em segundo.
3. Fora do vocabulário: "pitaya" e "pedido 4471" viram vetor nulo, e a busca não tem o que comparar.
4. Correspondência exata: "bateria acabou" põe a frase "A bateria do celular acabou" só em quinto. Uma busca híbrida (lexical + vetorial) resolveria.
