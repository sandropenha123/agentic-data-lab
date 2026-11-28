"""Aula 1.2, missão 4: busca semântica em SQL, direto no DuckDB.

Você implementa carregar_palavras() e buscar_sql(). O main() no fim já está pronto: ele monta o
vetor da consulta com o SEU vetor_frase() e chama a SUA buscar_sql().

Rodar a partir da pasta labs (depois de gravar_duckdb.py):
    uv run aula-1-2/buscar.py "uva doce"
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from embeddings import vetor_frase  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"


def carregar_palavras(con: duckdb.DuckDBPyConnection) -> tuple[list[str], np.ndarray]:
    """Lê lab.palavras_vetores e devolve (vocab, vetores).

    - vocab: lista das palavras em ordem alfabética (ORDER BY palavra);
    - vetores: np.ndarray de float com uma linha por palavra, na mesma ordem.
    Dica: a coluna vetor (FLOAT[k]) chega no Python como tupla; np.array(lista_de_tuplas) resolve.
    """
    linhas = con.execute("SELECT palavra, vetor FROM lab.palavras_vetores ORDER BY palavra").fetchall()
    vocab = [p for p, _ in linhas]
    vetores = np.array([v for _, v in linhas], dtype=float)
    return vocab, vetores


def buscar_sql(con: duckdb.DuckDBPyConnection, vetor, k: int = 5) -> list[tuple[int, str, float]]:
    """As k frases de lab.frases_vetores mais parecidas com `vetor`, calculadas em SQL.

    - Use array_cosine_similarity(vetor, ?::FLOAT[d]) no SELECT, com d = len(vetor),
      passando o vetor como parâmetro (uma lista de float). A dimensão d pode entrar no texto
      do SQL, porque é um inteiro calculado por você; o vetor, nunca.
    - Ordene pela similaridade, da maior para a menor; em empate, pelo menor id. Use LIMIT k.
    - Devolva uma lista de tuplas (id, frase, similaridade), com int, str e float do Python.
    - Se o vetor for todo zero (nenhuma palavra da consulta está no vocabulário), devolva []
      sem consultar o banco: o cosseno com um vetor nulo não tem sentido.
    """
    vetor = [float(v) for v in vetor]
    if not any(vetor):
        return []
    d = len(vetor)
    linhas = con.execute(
        f"""SELECT id, frase, array_cosine_similarity(vetor, ?::FLOAT[{d}]) AS sim
            FROM lab.frases_vetores
            ORDER BY sim DESC, id
            LIMIT ?""",
        [vetor, k],
    ).fetchall()
    return [(int(i), str(f), float(s)) for i, f, s in linhas]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    consulta = " ".join(sys.argv[1:]) or "uva doce"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        vocab, vetores = carregar_palavras(con)
        q = vetor_frase(consulta, vocab, vetores)
        resultados = buscar_sql(con, q, 5)
    finally:
        con.close()
    print(f'consulta: "{consulta}"')
    if not resultados:
        print("nenhuma palavra da consulta está no vocabulário: a busca semântica não tem o que comparar")
        return
    for pos, (id_, frase, sim) in enumerate(resultados, 1):
        print(f"  {pos}. [{id_:>2}] {sim:.3f}  {frase}")


if __name__ == "__main__":
    main()
