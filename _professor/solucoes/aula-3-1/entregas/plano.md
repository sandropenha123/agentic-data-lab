# Plano técnico: resumo mensal de vendas

## Abordagem

Um script só, resumo_vendas.py, com biblioteca padrão (csv, decimal, argparse). Dinheiro em Decimal do começo ao fim, porque float erra o arredondamento de 1.125 (CA-02). Leitura com encoding utf-8-sig para tolerar o BOM (CA-09). Saída com lineterminator fixo e ordenação explícita, para ser determinística (CA-03, CA-08).

## Módulos e funções

- ler_vendas(caminho): confere arquivo e colunas (CA-07), pula linhas em branco (CA-10) e separa aceitas e rejeitadas.
- motivo_rejeicao(linha, ids): aplica as regras na ordem data, loja, quantidade, preço, duplicada (CA-04, CA-05).
- resumir(aceitas): agrupa por mes e loja, soma e arredonda meio para cima (CA-01, CA-02, CA-03).
- gravar(pasta, resumo, rejeitadas): escreve os dois CSV sempre do mesmo jeito (CA-08).
- main(argv): argumentos, taxa de rejeição e códigos de saída 0, 1 e 2 (CA-06, CA-07).

## Estratégia de testes

Os testes de aceitação do curso cobrem CA-01 a CA-08 rodando o script como o usuário roda (subprocess). Para CA-09 e CA-10 escrevo test_meus_criterios.py antes de implementar, vejo falhar e só então implemento. Rodo a suíte inteira a cada tarefa.

## Riscos

- Arredondamento com float passar despercebido em números redondos: o teste de CA-02 usa 1.125 de propósito.
- Número da linha errado quando há linhas em branco ou campos com aspas: CA-10 testa isso.
- Mensagem de erro com traceback em vez de texto claro: CA-07 confere o stderr.
