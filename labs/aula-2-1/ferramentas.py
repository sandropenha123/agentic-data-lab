"""Aula 2.1, missão 2: as duas ferramentas do agente de vendas da Loja Aurora.

São funções Python comuns, testáveis sem o modelo. O agente.py só as embrulha com @tool.
Regra de ouro: a ferramenta nunca confia na entrada. Ela valida tudo e, quando algo está errado,
levanta ErroFerramenta com uma mensagem que diga ao modelo O QUE corrigir (seção 6 do texto).

Tabelas (crie com: uv run aula-2-1/gerar_vendas.py):
- lab.a21_clientes(id_cliente, nome, segmento, cidade, uf, regiao)
- lab.a21_pedidos(id_pedido, id_cliente, data DATE, canal, categoria, quantidade, valor)

Testes desta parte:  uv run pytest aula-2-1 -k ferramentas
"""
import json  # noqa: F401  (você vai usar em executar_ferramenta)
import re  # noqa: F401
from datetime import date  # noqa: F401

REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
CATEGORIAS = ["bebidas", "limpeza", "mercearia", "higiene", "frios"]
CANAIS = ["loja", "online", "televendas"]
# agrupamento aceito -> expressão SQL (lista branca: nunca monte SQL com texto vindo do modelo)
AGRUPAMENTOS = {
    "mes": "strftime(p.data, '%Y-%m')",
    "regiao": "c.regiao",
    "categoria": "p.categoria",
    "canal": "p.canal",
}
CHAVES = {"inicio", "fim", "regiao", "categoria", "canal", "agrupar_por", "limite"}
LIMITE_PADRAO = 20
LIMITE_MAXIMO = 50


class ErroFerramenta(Exception):
    """Erro de entrada que o modelo consegue corrigir. A mensagem vai, como está, para o modelo."""


def validar_filtros(filtros: dict) -> dict:
    """Valida e normaliza os filtros de consultar_vendas. Levanta ErroFerramenta se algo estiver errado.

    Regras, nesta ordem:
    - filtros precisa ser um dict; chaves fora de CHAVES -> erro que lista as chaves aceitas;
    - "agrupar_por" é obrigatório e precisa ser uma chave de AGRUPAMENTOS -> senão, erro com as opções;
    - "inicio" e "fim" (opcionais) são textos AAAA-MM-DD convertidos com date.fromisoformat;
      formato inválido -> erro com um exemplo; fim < inicio -> erro;
    - "regiao", "categoria" e "canal" (opcionais) precisam estar em REGIOES, CATEGORIAS e CANAIS;
      valor inválido -> erro que lista os valores válidos;
    - "limite" (opcional, padrão LIMITE_PADRAO) é int de 1 a LIMITE_MAXIMO (bool não vale).

    Devolve um dict com TODAS as chaves de CHAVES: as ausentes como None (limite = LIMITE_PADRAO),
    e inicio/fim como objetos date.
    """
    raise NotImplementedError("Implemente validar_filtros()")


def consultar_vendas(con, filtros: dict) -> dict:
    """Vendas agregadas por um eixo, com filtros. Valide com validar_filtros antes de tudo.

    SQL: lab.a21_pedidos p JOIN lab.a21_clientes c USING (id_cliente); filtros com parâmetros (?),
    datas INCLUSIVAS (p.data >= inicio e p.data <= fim); GROUP BY a expressão de AGRUPAMENTOS.
    Ordem: por grupo (crescente) quando agrupar_por == "mes"; senão por valor decrescente.

    Devolve:
        {"agrupar_por": str,
         "linhas": [{"grupo": str, "n_pedidos": int, "valor": float (2 casas)}, ...]  (no máximo `limite`),
         "n_pedidos": int, "total_valor": float  (somas de TODOS os grupos, não só das linhas devolvidas),
         "truncado": bool  (True se havia mais grupos que o limite)}
    """
    raise NotImplementedError("Implemente consultar_vendas()")


def resumo_cliente(con, id_cliente: str) -> dict:
    """Ficha de um cliente. Aceita espaços e minúsculas (" c0042 " vale C0042).

    Erros (ErroFerramenta): id que não é texto; fora do formato C + 4 dígitos (diga o formato);
    cliente inexistente (diga o id e a faixa válida, de C0001 ao último id da tabela).

    Devolve:
        {"id_cliente", "nome", "segmento", "cidade", "uf", "regiao",
         "n_pedidos": int, "valor_total": float (2 casas),
         "ticket_medio": float (2 casas) ou None se não houver pedidos,
         "primeira_compra" e "ultima_compra": "AAAA-MM-DD" ou None,
         "categoria_principal": categoria de maior valor (empate: ordem alfabética) ou None}
    """
    raise NotImplementedError("Implemente resumo_cliente()")


def executar_ferramenta(con, nome: str, entrada: dict) -> dict:
    """Despacha uma chamada do modelo e NUNCA levanta exceção: todo erro vira resultado.

    - "consultar_vendas": entrada é o dict de filtros;
    - "resumo_cliente": entrada é {"id_cliente": ...}; sem a chave -> erro que diz o parâmetro ausente;
    - outro nome -> erro que lista as ferramentas disponíveis.

    Devolve {"conteudo": str, "is_error": bool}:
    - sucesso: conteudo = json.dumps(resultado, ensure_ascii=False), is_error False;
    - ErroFerramenta: conteudo = "Erro: " + mensagem, is_error True;
    - qualquer outra exceção: conteudo começa com "Erro interno (NomeDaExcecao)", is_error True.
    """
    raise NotImplementedError("Implemente executar_ferramenta()")
