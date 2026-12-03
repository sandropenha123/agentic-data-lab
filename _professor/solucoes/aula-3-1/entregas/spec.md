# Spec: resumo mensal de vendas

## Problema

A controladoria da Loja Aurora fecha o mês somando à mão a exportação de vendas do PDV numa planilha. A exportação traz linhas com data errada, quantidades zeradas e vendas repetidas, e cada analista trata isso de um jeito. O resultado muda conforme quem fecha o mês.

## Escopo

- Ler o CSV exportado do PDV.
- Validar cada linha e separar as rejeitadas, com o motivo.
- Gerar um resumo por mês e loja: pedidos, itens, receita e ticket médio.
- Avisar quando a taxa de rejeição passar de um limite.

## Entradas e saídas

- Entrada: CSV UTF-8 com id_venda, data (AAAA-MM-DD), loja, produto, quantidade e preco_unitario (ponto decimal).
- Saída: resumo_mensal.csv (mes, loja, pedidos, itens, receita, ticket_medio) e rejeitadas.csv (linha, id_venda, motivo), na pasta de --saida.
- Códigos: 0 sucesso; 1 rejeição acima do limite (arquivos gravados); 2 erro de entrada (nada gravado).

## Critérios de aceitação

- **CA-01**: Dado um CSV com V1 (2026-01-05, Centro, 2 × 18.90), V2 (2026-01-20, Centro, 10 × 3.50) e V3 (2026-01-21, Norte, 1 × 149.90), quando rodo o resumo, então resumo_mensal.csv tem 2026-01/Centro com 2 pedidos, 12 itens e receita 72.80, e 2026-01/Norte com 1 pedido, 1 item e receita 149.90.
- **CA-02**: Dado um mês e loja com receita 2.25 em 2 pedidos, quando rodo o resumo, então ticket_medio é 1.13 (meio para cima, com Decimal).
- **CA-03**: Dado vendas de vários meses e lojas fora de ordem, quando rodo o resumo, então as linhas saem ordenadas por mes e depois por loja.
- **CA-04**: Dado uma linha com data 2026-02-30, loja em branco, quantidade 0 ou 1.5, ou preço -3.50 ou "12,90", quando rodo o resumo, então ela não entra no resumo e aparece em rejeitadas.csv com o número da linha e o motivo (data_invalida, loja_vazia, quantidade_invalida ou preco_invalido, o primeiro que falhar nessa ordem).
- **CA-05**: Dado um id_venda que já apareceu numa linha aceita, quando rodo o resumo, então a nova ocorrência é rejeitada com motivo duplicada e não soma na receita.
- **CA-06**: Dado 1 linha rejeitada em 5 (20%) e o limite padrão de 5%, quando rodo o resumo, então os arquivos são gravados, o stderr avisa da taxa de rejeição e o código de saída é 1; com --max-rejeicao 0.25, o código é 0.
- **CA-07**: Dado um arquivo que não existe ou um CSV sem a coluna preco_unitario, quando rodo o resumo, então o código de saída é 2, o stderr diz o problema (o arquivo ou a coluna que falta), sem traceback, e nenhum arquivo de saída é gravado.
- **CA-08**: Dado o mesmo arquivo de entrada, quando rodo o resumo duas vezes, então os dois arquivos de saída são idênticos byte a byte.
- **CA-09**: Dado um CSV salvo pelo Excel com BOM no início, quando rodo o resumo, então o cabeçalho é reconhecido e o resumo sai igual ao do mesmo arquivo sem BOM.
- **CA-10**: Dado um CSV com linhas em branco no meio, quando rodo o resumo, então as linhas em branco são ignoradas: não viram venda nem rejeição, e os números de linha das demais continuam os do arquivo.

## Fora de escopo

- Conversão de moeda e vírgula decimal (o PDV exporta com ponto).
- Ler Excel (.xlsx) ou vários arquivos de uma vez.
- Gravar no DuckDB ou enviar o resumo por e-mail.

## Perguntas em aberto

- Preço zero (brinde) é venda? Assumi que não: preço precisa ser maior que zero.
