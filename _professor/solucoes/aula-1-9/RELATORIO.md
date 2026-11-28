# Relatório da Aula 1.9 (referência do professor, com dados sintéticos)

## Busca
O BM25 com radical de 5 letras acertou 9 de 9 perguntas no top 3, e o documento certo veio em primeiro em todas (MRR 1,00). O radical por corte ajudou: "devolver" e "devoluções" viram "devol", "parcelada" e "parcelamento" viram "parce". A pergunta b10 ("Dá para dividir em prestações?") devolveu lista vazia: nenhuma palavra dela aparece na base, que fala em "parcelar". É o limite da busca lexical; uma busca semântica (Aula 1.2) ou uma lista de sinônimos resolveria.

## RAG
Sem contexto, o modelo não conhece a Loja Aurora e respondeu com regras genéricas (7 dias do CDC, 10x no cartão), todas erradas para esta base. Com os 3 documentos da minha busca, as 4 perguntas com resposta citaram o documento certo e trouxeram o fato (45 dias, 8x, 300 pontos, 21h30): rag com citação 4/4. Na pergunta do cartão-presente, a busca trouxe d05, d09 e d03 por causa de "Aurora" e "cartão", e o modelo respondeu "Não consta nos documentos.", sem citar nada.

## Decisão
Para esta base (9 documentos, cerca de 1.000 tokens), RAG é exagero: caberia tudo no prompt, com cache. RAG passa a valer quando a base cresce para centenas de milhares de tokens ou muda todo dia. Para "quanto vendemos em março", nem RAG nem contexto longo: SQL, por uma ferramenta, porque a resposta é uma conta exata sobre linhas.
