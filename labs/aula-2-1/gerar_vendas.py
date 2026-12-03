"""Aula 2.1, missão 1: gera o banco de vendas sintético da Loja Aurora (distribuidora fictícia).

Cria, no schema lab de dados/curso.duckdb:
- lab.a21_clientes: 200 clientes (C0001 a C0200); C0199 e C0200 ainda não compraram;
- lab.a21_pedidos: cerca de 3.000 pedidos entre 2025-07-01 e 2026-06-30.

Tudo é determinístico (random.Random(42)): rodar de novo gera exatamente os mesmos dados.

Rodar a partir da pasta labs:
    uv run aula-2-1/gerar_vendas.py
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

CIDADES = [  # (cidade, uf, região, peso)
    ("Manaus", "AM", "Norte", 4), ("Belém", "PA", "Norte", 4),
    ("Fortaleza", "CE", "Nordeste", 7), ("Recife", "PE", "Nordeste", 6), ("Salvador", "BA", "Nordeste", 6),
    ("Goiânia", "GO", "Centro-Oeste", 4), ("Brasília", "DF", "Centro-Oeste", 5),
    ("São Paulo", "SP", "Sudeste", 12), ("Belo Horizonte", "MG", "Sudeste", 7), ("Rio de Janeiro", "RJ", "Sudeste", 8),
    ("Curitiba", "PR", "Sul", 6), ("Porto Alegre", "RS", "Sul", 5),
]
PREFIXOS = ["Mercado", "Padaria", "Farmácia", "Empório", "Distribuidora", "Mercearia", "Conveniência", "Atacadão"]
NOMES = ["Aurora", "Boa Vista", "Primavera", "São Jorge", "Bom Preço", "Estrela", "Central", "do Bairro",
         "Sol Nascente", "Nova Era", "Real", "Ipê", "Jardim", "Horizonte", "Pioneira", "Bela Vista",
         "União", "Serra Azul", "Planalto", "Litoral", "Santa Luzia", "Vitória", "Esperança", "Cristal", "Brisa"]
SEGMENTOS = [("varejo", 6), ("atacado", 2), ("servicos", 2)]
CATEGORIAS = {"bebidas": 8.0, "limpeza": 12.0, "mercearia": 15.0, "higiene": 10.0, "frios": 25.0}
INICIO = date(2025, 7, 1)
DIAS = 365


def popular(con: duckdb.DuckDBPyConnection) -> None:
    """Cria (ou recria) lab.a21_clientes e lab.a21_pedidos na conexão dada."""
    rnd = random.Random(42)
    con.execute("CREATE SCHEMA IF NOT EXISTS lab")
    con.execute("""CREATE OR REPLACE TABLE lab.a21_clientes (
        id_cliente VARCHAR PRIMARY KEY, nome VARCHAR, segmento VARCHAR,
        cidade VARCHAR, uf VARCHAR, regiao VARCHAR)""")
    con.execute("""CREATE OR REPLACE TABLE lab.a21_pedidos (
        id_pedido VARCHAR PRIMARY KEY, id_cliente VARCHAR, data DATE, canal VARCHAR,
        categoria VARCHAR, quantidade INTEGER, valor DECIMAL(12, 2))""")

    clientes = []
    usados = set()
    for i in range(1, 201):
        while True:
            nome = f"{rnd.choice(PREFIXOS)} {rnd.choice(NOMES)}"
            if nome not in usados:
                usados.add(nome)
                break
        cidade, uf, regiao, _ = rnd.choices(CIDADES, weights=[c[3] for c in CIDADES])[0]
        segmento = rnd.choices([s for s, _ in SEGMENTOS], weights=[p for _, p in SEGMENTOS])[0]
        clientes.append((f"C{i:04d}", nome, segmento, cidade, uf, regiao))
    con.executemany("INSERT INTO lab.a21_clientes VALUES (?, ?, ?, ?, ?, ?)", clientes)

    pedidos = []
    compradores = clientes[:198]          # C0199 e C0200 nunca compraram
    pesos = [rnd.uniform(0.3, 3.0) for _ in compradores]
    for n in range(1, 3001):
        cli = rnd.choices(compradores, weights=pesos)[0]
        dia = rnd.randrange(DIAS)
        quando = INICIO + timedelta(days=dia)
        p_online = 0.20 + 0.20 * dia / DIAS  # o canal online cresce ao longo do ano
        canal = rnd.choices(["loja", "online", "televendas"], weights=[0.65 - p_online, p_online, 0.35])[0]
        categoria = rnd.choice(list(CATEGORIAS))
        qtd = rnd.randint(5, 60) if cli[2] == "atacado" else rnd.randint(1, 20)
        valor = round(qtd * CATEGORIAS[categoria] * rnd.uniform(0.8, 1.25), 2)
        pedidos.append((f"P{n:05d}", cli[0], quando, canal, categoria, qtd, valor))
    con.executemany("INSERT INTO lab.a21_pedidos VALUES (?, ?, ?, ?, ?, ?, ?)", pedidos)


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(BANCO))
    try:
        popular(con)
        n_cli = con.execute("SELECT count(*) FROM lab.a21_clientes").fetchone()[0]
        n_ped, total = con.execute("SELECT count(*), sum(valor) FROM lab.a21_pedidos").fetchone()
    finally:
        con.close()
    print(f"lab.a21_clientes: {n_cli} clientes | lab.a21_pedidos: {n_ped} pedidos, R$ {total:,.2f} no total")


if __name__ == "__main__":
    main()
