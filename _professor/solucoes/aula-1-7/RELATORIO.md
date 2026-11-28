# Relatório da Aula 1.7 (exemplo de referência com dados sintéticos)

## Versões

A v1 só pede para classificar, sem categorias definidas nem formato. A v2 acrescenta um papel no prompt de
sistema (analista de atendimento, com o motivo: mensagem na fila errada atrasa a resposta), as categorias
definidas em <categorias>, o formato id: categoria em <formato> e as mensagens dentro de <mensagens>.
A v3 é a v2 mais quatro exemplos novos em <exemplos>, escolhidos nas fronteiras que erraram no dev
(troca contra produto, pagamento contra entrega). Mudei uma coisa por versão para saber o efeito de cada uma.

## Resultados

No dev, a v1 teve 66,7% de acurácia e 83,3% de formato válido; a v2, 95,8% e 100%; a v3, 100% e 100%.
Escolhi a v3 pelo dev e só então olhei o teste: 87,5% (83,3% e 91,7% nas duas repetições). A v2 teve 79,2%
no teste. A queda do dev para o teste é esperada: o dev foi usado para ajustar, e com 12 mensagens o
intervalo de 95% de 10,5 em 12 vai de uns 55% a 97%. A variação entre repetições mostra que não dá para
fixar a temperatura nos modelos atuais: é preciso repetir.

## Erros

Na matriz de confusão da v3 no teste, os erros são produto previsto como troca (a mochila com garantia,
nas duas repetições) e pagamento previsto como entrega (o frete cobrado a mais, numa repetição). A
precisão de troca ficou em 0,667 e a revocação de produto em 0,667. A próxima mudança seria deixar mais
claro em <categorias> que pergunta sobre garantia sem pedido de troca é produto, testando no dev e
sem olhar o teste de novo, para não sobreajustar.
