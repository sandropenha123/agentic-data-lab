"""Aula 4.1, missão 2: as quatro ferramentas do agente de inteligência de mercado.

Cada ferramenta é uma função Python pura: recebe uma conexão DuckDB e um dict de argumentos
(o que o modelo mandou) e devolve um dict. Nada aqui conhece o Agent SDK: o agente.py só embrulha
estas funções com @tool. Por isso tudo pode ser testado sem chamar o modelo.

Regras de desenho (seção 5 do texto):
- a ferramenta nunca confia na entrada: valida tudo e, se algo estiver errado, levanta ErroFerramenta
  com uma mensagem que diga ao modelo O QUE corrigir (valores aceitos, um exemplo);
- o SQL é montado só com valores validados e parâmetros (?), nunca com texto vindo do modelo;
- o resultado é agregado no banco e tem tamanho limitado (MAX_LINHAS), com aviso quando corta.

Tabelas (crie com: uv run aula-4-1/gerar_mercado.py): lab.a41_produtos, lab.a41_vendas,
lab.a41_mercado, lab.a41_precos.

Testes desta parte:  uv run pytest aula-4-1 -k ferramentas
"""
import json
import re
from datetime import date

REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
CATEGORIAS = ["suco", "agua", "isotonico", "cha"]
MARCA_PROPRIA = "Vale Verde"
MES_INICIAL = date(2025, 7, 1)
MES_FINAL = date(2026, 6, 1)
MAX_LINHAS = 15
FERRAMENTAS = ["catalogo", "participacao_mercado", "comparar_precos", "variacao_vendas"]


class ErroFerramenta(Exception):
    """Erro de entrada que o modelo consegue corrigir. A mensagem vai, como está, para o modelo."""


# ---------------------------------------------------------------- validação

def validar_mes(valor, campo: str) -> date:
    """Converte "AAAA-MM" em date(ano, mes, 1).

    Erros (ErroFerramenta), com o nome do campo na mensagem:
    - não é str no formato AAAA-MM -> mensagem com "formato AAAA-MM" e um exemplo (2026-03);
    - mês fora de 01..12 -> mês inválido;
    - fora de MES_INICIAL..MES_FINAL -> mensagem com "fora do período dos dados (2025-07 a 2026-06)".
    """
    raise NotImplementedError("Implemente validar_mes()")


def validar_opcao(valor, opcoes: list[str], campo: str) -> str:
    """Devolve a opção canônica de `opcoes` que bate com `valor` sem diferenciar maiúsculas e espaços nas
    pontas (" SUCO " -> "suco", "nordeste" -> "Nordeste"). Se não bater (ou não for str), ErroFerramenta
    com o campo e a lista de valores aceitos. Isso também barra injeção de SQL: só valores da lista passam.
    """
    raise NotImplementedError("Implemente validar_opcao()")


def _checar_chaves(args, aceitas: set[str], obrigatorias: set[str]) -> dict:
    if not isinstance(args, dict):
        raise ErroFerramenta("Os argumentos devem ser um objeto JSON.")
    extras = set(args) - aceitas
    if extras:
        raise ErroFerramenta(f"Argumentos desconhecidos: {', '.join(sorted(extras))}. Aceitos: {', '.join(sorted(aceitas))}.")
    faltando = [k for k in sorted(obrigatorias) if args.get(k) in (None, "")]
    if faltando:
        raise ErroFerramenta(f"Faltam argumentos obrigatórios: {', '.join(faltando)}.")
    return args


def _pct(parte, todo):
    return None if not todo else round(100 * parte / todo, 1)


# ---------------------------------------------------------------- ferramentas

def catalogo(con, args=None) -> dict:
    """O que existe no banco: regiões, categorias, marcas, período e produtos da Vale Verde."""
    _checar_chaves(args or {}, set(), set())
    produtos = con.execute("SELECT id_produto, nome, categoria FROM lab.a41_produtos ORDER BY id_produto").fetchall()
    marcas = [m for (m,) in con.execute("SELECT DISTINCT marca FROM lab.a41_precos ORDER BY marca").fetchall()]
    return {
        "regioes": REGIOES,
        "categorias": CATEGORIAS,
        "marcas": marcas,
        "marca_propria": MARCA_PROPRIA,
        "periodo": {"inicio": "2025-07", "fim": "2026-06"},
        "produtos": [{"id": i, "nome": n, "categoria": c} for i, n, c in produtos],
    }


def participacao_mercado(con, args) -> dict:
    """Participação da Vale Verde em unidades = nossas unidades / unidades do mercado, em %.

    args: categoria (obrigatória), regiao (opcional; sem ela, soma as 5), inicio e fim (AAAA-MM, opcionais;
    padrão: período inteiro; fim < inicio -> erro com a palavra "anterior"), agrupar_por ("mes" ou "regiao";
    padrão "mes"). Chaves fora dessas -> erro "Argumentos desconhecidos". Use _checar_chaves.

    Atenção: lab.a41_vendas tem uma linha por PRODUTO; agregue as vendas por (mes, regiao) da categoria
    antes de juntar com lab.a41_mercado, senão unidades_mercado é somada uma vez por produto.

    Devolve {"metrica": str, "filtros": {"categoria", "regiao" (ou "todas"), "inicio", "fim" (AAAA-MM),
    "agrupar_por"}, "linhas": [{"chave": "AAAA-MM" ou região, "unidades_vale_verde": int,
    "unidades_mercado": int, "participacao_pct": float com 1 casa}, ...] em ordem crescente de chave}.
    """
    raise NotImplementedError("Implemente participacao_mercado()")


def comparar_precos(con, args) -> dict:
    """Preço médio de prateleira de cada marca numa categoria, região e mês, comparado ao nosso.

    args: categoria e regiao (obrigatórias), mes (AAAA-MM, opcional; padrão: MES_FINAL).
    Devolve {"filtros": {"categoria", "regiao", "mes"}, "preco_vale_verde": float,
    "linhas": [{"marca", "preco_medio", "diferenca_pct": 100 x (preço - nosso) / nosso, 1 casa}, ...]}
    com as marcas em ordem crescente de preço.
    """
    raise NotImplementedError("Implemente comparar_precos()")


def variacao_vendas(con, args) -> dict:
    """Receita da Vale Verde em dois meses e a variação percentual, agrupada por região ou categoria.

    args: mes_base, mes_comparacao (AAAA-MM) e agrupar_por ("regiao" ou "categoria"), obrigatórios;
    regiao e categoria, filtros opcionais.
    Devolve {"metrica": str, "filtros": {..., "regiao"/"categoria" = "todas" sem filtro},
    "linhas": [{"chave", "receita_base", "receita_comparacao" (2 casas), "variacao_pct" (1 casa;
    None se a base for 0)}, ...] em ordem crescente de chave}.
    """
    raise NotImplementedError("Implemente variacao_vendas()")


# ---------------------------------------------------------------- despacho

def limitar(resultado: dict, max_linhas: int = MAX_LINHAS) -> dict:
    """Se resultado["linhas"] passar de max_linhas, devolve uma CÓPIA com as primeiras max_linhas e os campos
    "truncado": True, "total_linhas": <total original> e "aviso": <texto sugerindo filtros>.
    Sem corte, devolve o resultado como veio (sem campos novos). Nunca altere o dict recebido.
    """
    raise NotImplementedError("Implemente limitar()")


def executar(con, nome: str, args) -> dict:
    """Roda a ferramenta `nome` e devolve o resultado no formato do @tool do Agent SDK.

    Sucesso: {"content": [{"type": "text", "text": <JSON compacto, ensure_ascii=False>}], "is_error": False}
    ErroFerramenta: o mesmo formato, com text = "Erro: <mensagem>" e "is_error": True.
    Ferramenta desconhecida: is_error True, citando as ferramentas existentes.
    Qualquer outra exceção: is_error True com "Erro interno: <TipoDaExcecao>" (sem expor detalhes do banco).
    """
    raise NotImplementedError("Implemente executar()")


def _texto(texto: str, erro: bool) -> dict:
    return {"content": [{"type": "text", "text": texto}], "is_error": erro}
