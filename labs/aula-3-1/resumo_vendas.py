"""Aula 3.1: resumo mensal de vendas da Loja Aurora (você implementa, com o Claude Code).

NÃO comece por aqui. A ordem do lab é: spec (entregas/spec.md) -> plano -> tarefas -> este arquivo.
O contrato da interface abaixo veio do "cliente" e é o que os testes de aceitação conferem.
Os detalhes de cada regra são os critérios CA-01 a CA-08 que você escreve na spec.

Uso:
    python resumo_vendas.py ENTRADA --saida PASTA [--max-rejeicao 0.05]

Entrada: CSV UTF-8 com as colunas id_venda,data,loja,produto,quantidade,preco_unitario
    data no formato AAAA-MM-DD; quantidade inteira > 0; preco_unitario com ponto decimal e > 0.

Saída (na PASTA, criada se não existir):
    resumo_mensal.csv  -> mes,loja,pedidos,itens,receita,ticket_medio
                          (uma linha por mês AAAA-MM e loja, ordenadas por mes e loja;
                           valores com 2 casas, ponto decimal, arredondamento meio para cima)
    rejeitadas.csv     -> linha,id_venda,motivo
                          (linha = número da linha no arquivo, o cabeçalho é a linha 1;
                           motivo: data_invalida, loja_vazia, quantidade_invalida, preco_invalido, duplicada)

Códigos de saída:
    0 = tudo certo;
    1 = arquivos gravados, mas a taxa de rejeição passou de --max-rejeicao (aviso no stderr);
    2 = erro de entrada (arquivo inexistente, coluna obrigatória ausente): mensagem clara no stderr,
        sem traceback e sem gravar nenhum arquivo de saída.
"""
import sys


def main(argv=None) -> int:
    raise NotImplementedError("Implemente resumo_vendas.py seguindo a sua spec (missão 4 do LAB.md)")


if __name__ == "__main__":
    sys.exit(main())
