"""Aula 1.3, missão 5: mede o custo da SUA atencao() conforme a sequência cresce.

Para n = 256, 512, 1024 e 2048 tokens (d = 64, valores aleatórios com semente 42), roda a atenção
causal 3 vezes, guarda o menor tempo e o tamanho da matriz de pesos em bytes.
Grava em dados/curso.duckdb, tabela lab.atencao_custo (recriada a cada execução).

Rodar a partir da pasta labs:
    uv run aula-1-3/medir_custo.py
"""
import sys
import time
from pathlib import Path

import duckdb
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from atencao import atencao, mascara_causal  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
TAMANHOS = [256, 512, 1024, 2048]
D = 64


def main():
    rng = np.random.default_rng(42)
    linhas = []
    print(f"{'n':>6} {'notas (n²)':>12} {'pesos (MB)':>11} {'tempo (ms)':>11}")
    for n in TAMANHOS:
        q, k, v = (rng.standard_normal((n, D)) for _ in range(3))
        m = mascara_causal(n)
        melhor = float("inf")
        for _ in range(3):
            inicio = time.perf_counter()
            _, pesos = atencao(q, k, v, m)
            melhor = min(melhor, time.perf_counter() - inicio)
        nbytes = int(np.asarray(pesos).nbytes)
        linhas.append((n, n * n, nbytes, melhor))
        print(f"{n:>6} {n * n:>12,} {nbytes / 1e6:>11.1f} {melhor * 1000:>11.1f}")
    print(f"\nde n = {TAMANHOS[0]} para n = {TAMANHOS[-1]} (8 vezes mais tokens): "
          f"{linhas[-1][1] / linhas[0][1]:.0f} vezes mais notas e {linhas[-1][3] / linhas[0][3]:.0f} vezes mais tempo")

    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("CREATE OR REPLACE TABLE lab.atencao_custo (n INTEGER, notas BIGINT, bytes_pesos BIGINT, segundos DOUBLE)")
        con.executemany("INSERT INTO lab.atencao_custo VALUES (?, ?, ?, ?)", linhas)
    finally:
        con.close()
    print("medições gravadas em lab.atencao_custo")


if __name__ == "__main__":
    main()
