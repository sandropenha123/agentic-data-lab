"""Aula 3.1: gera o CSV sintético de vendas da rede fictícia Loja Aurora.

Determinístico (random.Random(semente)): a mesma semente gera o mesmo arquivo, byte a byte.
Cerca de 3% das linhas vêm com problemas de propósito (data inválida, quantidade, preço,
loja vazia) e algumas vendas aparecem duplicadas, como acontece em exportações reais.

Rodar a partir da pasta labs:
    uv run aula-3-1/gerar_vendas.py            # grava dados/vendas_aula31.csv
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
DESTINO = RAIZ / "dados" / "vendas_aula31.csv"

COLUNAS = ["id_venda", "data", "loja", "produto", "quantidade", "preco_unitario"]
LOJAS = ["Centro", "Norte", "Shopping Sul", "Online"]
PRODUTOS = {"caderno": "18.90", "caneta azul": "3.50", "mochila": "149.90", "agenda 2026": "42.00",
            "marca-texto": "6.25", "estojo": "27.40", "calculadora": "89.00", "papel A4": "31.75"}


def gerar(caminho: Path, n: int = 1500, semente: int = 42) -> Path:
    """Grava n vendas (mais as duplicadas) em caminho e devolve o caminho."""
    rnd = random.Random(semente)
    inicio = date(2026, 1, 1)
    linhas = []
    for i in range(1, n + 1):
        produto = rnd.choice(sorted(PRODUTOS))
        linha = {
            "id_venda": f"V{i:05d}",
            "data": (inicio + timedelta(days=rnd.randrange(181))).isoformat(),
            "loja": rnd.choice(LOJAS),
            "produto": produto,
            "quantidade": str(rnd.choice([1, 1, 1, 2, 2, 3, 4, 5, 10])),
            "preco_unitario": PRODUTOS[produto],
        }
        sorteio = rnd.random()
        if sorteio < 0.008:
            linha["data"] = rnd.choice(["2026-02-30", "31/03/2026", "", "2026-13-01"])
        elif sorteio < 0.016:
            linha["quantidade"] = rnd.choice(["0", "-2", "1.5", "dois"])
        elif sorteio < 0.022:
            linha["preco_unitario"] = rnd.choice(["-3.50", "0", "abc", "12,90"])
        elif sorteio < 0.026:
            linha["loja"] = "  "
        linhas.append(linha)
        if rnd.random() < 0.006:  # exportação repetida: a mesma venda aparece de novo
            linhas.append(dict(linha))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)
    return caminho


if __name__ == "__main__":
    print(f"gravado: {gerar(DESTINO)}")
