"""Aula 4.1, missão 1: gera o banco sintético de inteligência de mercado da Vale Verde Bebidas.

A Vale Verde Bebidas é uma fabricante fictícia de sucos, água, isotônicos e chás. Concorrentes
(também fictícios): Fonte Clara, NutriSuco e Tropik. Cria, no schema lab de dados/curso.duckdb:

- lab.a41_produtos(id_produto, nome, categoria, preco_lista)          8 produtos da Vale Verde
- lab.a41_vendas(mes, regiao, id_produto, unidades, receita)          nossas vendas mensais
- lab.a41_mercado(mes, regiao, categoria, unidades_mercado)           tamanho do mercado (todas as marcas)
- lab.a41_precos(mes, regiao, categoria, marca, preco_medio)          preço médio de prateleira por marca

Período: julho de 2025 a junho de 2026 (12 meses), 5 regiões, 4 categorias.
Há duas histórias escondidas nos dados, que o agente deve encontrar com as ferramentas:
1. a partir de março de 2026, a Tropik baixa o preço do suco no Nordeste e a nossa participação cai;
2. no Sul, a participação em isotônicos cresce mês a mês.

Tudo é determinístico (random.Random(42)): rodar de novo gera exatamente os mesmos dados.

Rodar a partir da pasta labs:
    uv run aula-4-1/gerar_mercado.py
"""
import random
import sys
from datetime import date
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

REGIOES = {"Norte": 0.7, "Nordeste": 1.4, "Centro-Oeste": 0.8, "Sudeste": 2.2, "Sul": 1.1}
CATEGORIAS = {  # (unidades de mercado por mês na região de peso 1, preço base da Vale Verde)
    "suco": (52000, 7.90), "agua": (90000, 2.40), "isotonico": (30000, 5.60), "cha": (21000, 6.20)}
CONCORRENTES = {"Fonte Clara": 0.96, "NutriSuco": 1.05, "Tropik": 0.93}  # preço relativo ao nosso
PRODUTOS = [  # (id, nome, categoria, fator de preço, fatia das nossas unidades na categoria)
    ("P01", "Suco Vale Verde Uva 1 L", "suco", 1.10, 0.55), ("P02", "Suco Vale Verde Laranja 1 L", "suco", 0.88, 0.45),
    ("P03", "Água Vale Verde 500 ml", "agua", 0.85, 0.65), ("P04", "Água Vale Verde com gás 500 ml", "agua", 1.28, 0.35),
    ("P05", "Isotônico Vale Verde Limão", "isotonico", 1.00, 0.50), ("P06", "Isotônico Vale Verde Tangerina", "isotonico", 1.00, 0.50),
    ("P07", "Chá Vale Verde Mate", "cha", 0.95, 0.60), ("P08", "Chá Vale Verde Hibisco", "cha", 1.08, 0.40),
]
MESES = [date(2025 + (6 + i) // 12, (6 + i) % 12 + 1, 1) for i in range(12)]  # 2025-07 ... 2026-06
SAZONAL = {7: 0.90, 8: 0.92, 9: 0.97, 10: 1.02, 11: 1.06, 12: 1.15, 1: 1.18, 2: 1.12, 3: 1.04, 4: 0.98, 5: 0.93, 6: 0.88}
PARTICIPACAO_BASE = {"suco": 0.18, "agua": 0.11, "isotonico": 0.14, "cha": 0.21}


def participacao(regiao: str, categoria: str, i_mes: int, rnd: random.Random) -> float:
    """Nossa fatia do mercado num mês (0 a 1), com as duas histórias da aula."""
    p = PARTICIPACAO_BASE[categoria] * {"Norte": 0.9, "Nordeste": 1.0, "Centro-Oeste": 1.05, "Sudeste": 0.95, "Sul": 1.0}[regiao]
    if regiao == "Nordeste" and categoria == "suco" and MESES[i_mes] >= date(2026, 3, 1):
        p *= 0.66  # a Tropik baixou o preço: perdemos um terço da fatia
    if regiao == "Sul" and categoria == "isotonico":
        p = 0.09 + 0.005 * i_mes  # cresce meio ponto percentual por mês
    return p * rnd.uniform(0.97, 1.03)


def precos_do_mes(regiao: str, categoria: str, mes: date, rnd: random.Random) -> dict[str, float]:
    base = CATEGORIAS[categoria][1] * {"Norte": 1.06, "Nordeste": 0.97, "Centro-Oeste": 1.0, "Sudeste": 1.03, "Sul": 1.01}[regiao]
    precos = {"Vale Verde": base * rnd.uniform(0.99, 1.01)}
    for marca, rel in CONCORRENTES.items():
        fator = rel
        if marca == "Tropik" and regiao == "Nordeste" and categoria == "suco" and mes >= date(2026, 3, 1):
            fator = rel * 0.85  # o corte de preço que explica a história 1
        precos[marca] = base * fator * rnd.uniform(0.98, 1.02)
    return {m: round(p, 2) for m, p in precos.items()}


def popular(con: duckdb.DuckDBPyConnection) -> None:
    """Cria (ou recria) as quatro tabelas lab.a41_* na conexão dada."""
    rnd = random.Random(42)
    con.execute("CREATE SCHEMA IF NOT EXISTS lab")
    con.execute("CREATE OR REPLACE TABLE lab.a41_produtos (id_produto VARCHAR PRIMARY KEY, nome VARCHAR, categoria VARCHAR, preco_lista DOUBLE)")
    con.executemany("INSERT INTO lab.a41_produtos VALUES (?,?,?,?)",
                    [(i, n, c, round(CATEGORIAS[c][1] * f, 2)) for i, n, c, f, _ in PRODUTOS])
    vendas, mercado, precos = [], [], []
    for i_mes, mes in enumerate(MESES):
        for regiao, peso in REGIOES.items():
            for categoria, (volume, _) in CATEGORIAS.items():
                total = round(volume * peso * SAZONAL[mes.month] * rnd.uniform(0.95, 1.05))
                mercado.append((mes, regiao, categoria, total))
                p_marca = precos_do_mes(regiao, categoria, mes, rnd)
                precos += [(mes, regiao, categoria, m, p) for m, p in p_marca.items()]
                nossas = round(total * participacao(regiao, categoria, i_mes, rnd))
                prods = [p for p in PRODUTOS if p[2] == categoria]
                restante = nossas
                for k, (id_p, _, _, fator, fatia) in enumerate(prods):
                    u = restante if k == len(prods) - 1 else round(nossas * fatia)
                    restante -= u
                    vendas.append((mes, regiao, id_p, u, round(u * p_marca["Vale Verde"] * fator, 2)))
    con.execute("CREATE OR REPLACE TABLE lab.a41_vendas (mes DATE, regiao VARCHAR, id_produto VARCHAR, unidades INTEGER, receita DOUBLE)")
    con.executemany("INSERT INTO lab.a41_vendas VALUES (?,?,?,?,?)", vendas)
    con.execute("CREATE OR REPLACE TABLE lab.a41_mercado (mes DATE, regiao VARCHAR, categoria VARCHAR, unidades_mercado INTEGER)")
    con.executemany("INSERT INTO lab.a41_mercado VALUES (?,?,?,?)", mercado)
    con.execute("CREATE OR REPLACE TABLE lab.a41_precos (mes DATE, regiao VARCHAR, categoria VARCHAR, marca VARCHAR, preco_medio DOUBLE)")
    con.executemany("INSERT INTO lab.a41_precos VALUES (?,?,?,?,?)", precos)


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(BANCO))
    try:
        popular(con)
        for t in ("a41_produtos", "a41_vendas", "a41_mercado", "a41_precos"):
            n = con.execute(f"SELECT count(*) FROM lab.{t}").fetchone()[0]
            print(f"lab.{t:<14} {n:>5} linhas")
    finally:
        con.close()
    print("Banco pronto. Próximo passo: missão 2 do LAB.md (ferramentas.py).")


if __name__ == "__main__":
    main()
