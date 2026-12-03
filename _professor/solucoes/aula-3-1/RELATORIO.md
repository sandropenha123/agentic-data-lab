# Relatório da Aula 3.1

## Spec

Escrevi a spec antes de abrir o resumo_vendas.py. Transformar o pedido em dado-quando-então revelou duas perguntas que o pedido não respondia: preço zero conta como venda (decidi que não) e o que fazer com uma linha que tem dois problemas (vale o primeiro, na ordem data, loja, quantidade, preço, duplicada). Acrescentei CA-09 (BOM do Excel) e CA-10 (linhas em branco) porque já vi as duas coisas quebrarem fechamentos.

## Implementação

Usei o modo de planejamento do Claude Code com a spec e o plano referenciados com @. Implementei tarefa por tarefa, com um commit por tarefa (feat: e test:). Na T04 o Claude propôs somar com float e arredondar com round(); o teste do CA-02 falhou com 1.12 no lugar de 1.13 e a correção foi passar tudo para Decimal com ROUND_HALF_UP. Para CA-09 e CA-10 escrevi os testes primeiro e vi falharem.

## Revisão

Rodei /code-review no fim de cada tarefa e li o diff antes de cada commit. A revisão apontou que a contagem de linha começava em 1 e não em 2 (o cabeçalho é a linha 1) e que o número da linha ficaria errado com campos de várias linhas entre aspas; aceitei o primeiro achado e registrei o segundo como fora de escopo. Recusei uma sugestão de transformar o script em pacote com classes: não estava na spec.
