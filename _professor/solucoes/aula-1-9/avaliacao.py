"""Aula 1.9, missão 4 (SOLUÇÃO DE REFERÊNCIA): avalia a busca e o mini-RAG."""
import re
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from base import BANCO, PERGUNTAS_BUSCA, PERGUNTAS_RAG  # noqa: E402
from busca import recuperar  # noqa: E402


def main():
    acertos, rr, n = 0, 0.0, 0
    print("== busca ==")
    for pid, pergunta, esperado, sem_sobreposicao in PERGUNTAS_BUSCA:
        top = [d for d, _ in recuperar(pergunta, 3)]
        achou = esperado in top
        nota = " (fora da conta: sem sobreposição)" if sem_sobreposicao else ""
        print(f"{pid:<4} {pergunta}\n     esperado {esperado} · top 3 {top} · {'acertou' if achou else 'errou'}{nota}")
        if sem_sobreposicao:
            continue
        n += 1
        acertos += achou
        rr += 1 / (top.index(esperado) + 1) if achou else 0.0
    print(f"\nrecall@3: {acertos}/{n}")
    print(f"mrr@3: {rr / n:.2f}".replace(".", ","))

    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        linhas = con.execute("SELECT pergunta_id, variante, docs, resposta FROM lab.rag").fetchall()
    finally:
        con.close()
    respostas = {(p, v): (d, r) for p, v, d, r in linhas}

    print("\n== rag ==")
    certas, com_resposta = 0, 0
    for pid, pergunta, esperado, fato in PERGUNTAS_RAG:
        docs, com = respostas[(pid, "com_contexto")]
        sem = respostas[(pid, "sem_contexto")][1]
        print(f"{pid} {pergunta}  (docs: {docs})")
        print(f"   sem contexto: {' '.join(sem.split())}")
        print(f"   com contexto: {' '.join(com.split())}")
        if esperado is None:
            continue
        com_resposta += 1
        if f"[{esperado}]" in com.lower() and re.search(fato, com, re.IGNORECASE):
            certas += 1
    print(f"\nrag com citação: {certas}/{com_resposta}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
