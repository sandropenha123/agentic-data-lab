"""Aula 1.2, missão 3: treina os embeddings com as SUAS funções e grava tudo no DuckDB.

Passos: corpus sintético (gerar_corpus.py) -> coocorrencia -> ppmi -> reduzir (SVD, k = 8)
-> vetores de palavra e de frase. Grava em dados/curso.duckdb, no schema lab (tabelas recriadas):
- lab.palavras_vetores (palavra VARCHAR, vetor FLOAT[8]);
- lab.frases_vetores   (id INTEGER, categoria VARCHAR, frase VARCHAR, vetor FLOAT[8]);
- lab.embeddings_info  (uma linha com os parâmetros do treino).

Rodar a partir da pasta labs:
    uv run aula-1-2/gravar_duckdb.py
"""
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from embeddings import coocorrencia, ppmi, reduzir, vetor_frase, vizinhos  # noqa: E402  (as suas funções)
from gerar_corpus import BASE_BUSCA, gerar_frases  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
JANELA = 2
K = 8


def main():
    inicio = time.perf_counter()
    frases = [f for f, _ in gerar_frases()]
    vocab, m = coocorrencia(frases, JANELA)
    print(f"corpus: {len(frases)} frases · vocabulário: {len(vocab)} palavras")
    print(f"matriz de coocorrência: {m.shape[0]} x {m.shape[1]}, {np.mean(m > 0):.0%} das células com contagem")

    p = ppmi(m)
    x = reduzir(p, K)
    s = np.linalg.svd(p, compute_uv=False)
    energia = float((s[:K] ** 2).sum() / (s ** 2).sum())
    print(f"SVD: de {m.shape[1]} colunas para {K} dimensões; os {K} primeiros temas guardam {energia:.0%} da energia")

    print("\nvizinhos (cosseno):")
    for palavra in ("banana", "notebook", "recife", "café", "doce", "quente"):
        viz = ", ".join(f"{w} {s_:.2f}" for w, s_ in vizinhos(palavra, vocab, x, 4))
        print(f"  {palavra:<9} -> {viz}")

    frases_vet = [(i, cat, f, vetor_frase(f, vocab, x)) for i, cat, f in BASE_BUSCA]

    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute(f"CREATE OR REPLACE TABLE lab.palavras_vetores (palavra VARCHAR, vetor FLOAT[{K}])")
        con.executemany(f"INSERT INTO lab.palavras_vetores VALUES (?, ?::FLOAT[{K}])",
                        [(w, [float(v) for v in x[i]]) for i, w in enumerate(vocab)])
        con.execute(f"""CREATE OR REPLACE TABLE lab.frases_vetores (
            id INTEGER, categoria VARCHAR, frase VARCHAR, vetor FLOAT[{K}])""")
        con.executemany(f"INSERT INTO lab.frases_vetores VALUES (?, ?, ?, ?::FLOAT[{K}])",
                        [(i, cat, f, [float(v) for v in vet]) for i, cat, f, vet in frases_vet])
        con.execute("""CREATE OR REPLACE TABLE lab.embeddings_info (
            janela INTEGER, k INTEGER, n_frases INTEGER, n_palavras INTEGER, energia DOUBLE, em VARCHAR)""")
        con.execute("INSERT INTO lab.embeddings_info VALUES (?, ?, ?, ?, ?, ?)",
                    [JANELA, K, len(frases), len(vocab), energia, datetime.now().isoformat(timespec="seconds")])
    finally:
        con.close()
    print(f"\n{len(vocab)} palavras e {len(frases_vet)} frases gravadas em lab.palavras_vetores e lab.frases_vetores "
          f"({time.perf_counter() - inicio:.1f} s).")
    print('Próximo passo: missão 4 do LAB.md (buscar.py). Teste com: uv run aula-1-2/buscar.py "uva doce"')


if __name__ == "__main__":
    main()
