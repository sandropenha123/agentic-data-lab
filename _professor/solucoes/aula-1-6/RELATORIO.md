# Relatório da Aula 1.6 (exemplo de referência com dados sintéticos)

## Resultados

O Haiku acertou 8 de 10 tarefas e o Sonnet acertou 10 de 10. Os dois erros do Haiku foram numa extração
(pegou o valor sem o frete incluso, 11.850 em vez de 12.000) e na conta de margem (28,8% em vez de 30%,
calculou sobre a receita bruta). A latência mediana de API foi de 2,7 s no Haiku e de 5,9 s no Sonnet.
Os tokens de saída das contas foram bem maiores que os das classificações, porque o pensamento conta como saída.

## Custo

Custo por acerto medido: US$ 0,000928 no Haiku e US$ 0,013949 no Sonnet. Quase todo o custo do Haiku veio da
primeira chamada, que gravou 21 mil tokens no cache de 1 hora (a sobrecarga do Claude Code); as outras leram
esse prefixo do cache a 10% do preço de entrada. Projeção para 100 mil tarefas por mês: Haiku, cerca de
US$ 93 por mês (100 mil × 0,000928); Sonnet, cerca de US$ 1.395 por mês. Sem a sobrecarga do SDK, numa chamada
direta à API, os dois ficariam bem mais baratos, porque o prefixo fixo seria só o prompt da tarefa.

## Escolha

Com a regra taxa mínima de 90% e latência mediana até 20 s, a escolha foi o Sonnet, porque o Haiku ficou em 80%.
Mas 10 tarefas não bastam: 8 em 10 tem intervalo de 95% de cerca de 49% a 94%. Para classificação, o Haiku
acertou tudo e eu usaria o Haiku com esforço baixo; para extração e contas, o Sonnet, ou o Haiku com validação
e reprocessamento no Sonnet quando o validador reprovar.
