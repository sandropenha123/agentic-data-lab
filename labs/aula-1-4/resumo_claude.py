"""Aula 1.4, missão 5: resume as medições do Claude usando o SEU amostrador.py (taxa_geracao).

Rodar a partir da pasta labs (depois do medir_claude.py):
    uv run aula-1-4/resumo_claude.py
"""
import sys
from collections import Counter
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import amostrador as a  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
con = duckdb.connect(str(BANCO), read_only=True)
linhas = con.execute("""SELECT grupo, rodada, resposta, tokens_saida, ttft_ms, total_ms, duracao_api_ms
                        FROM lab.amostragem_claude ORDER BY grupo, rodada""").fetchall()
con.close()

for grupo in ("variacao", "classificacao", "longa"):
    do_grupo = [l for l in linhas if l[0] == grupo]
    respostas = Counter(" ".join((l[2] or "").split()).strip(" .\"'").lower() for l in do_grupo)
    print(f"\n== {grupo}: {len(do_grupo)} chamadas, {len(respostas)} resposta(s) distinta(s)")
    if grupo != "longa":
        for r, c in respostas.most_common():
            print(f"   {c}x  {r[:70]}")
    for _, rodada, _, tok, ttft, total, api in do_grupo:
        taxa = a.taxa_geracao(tok, total, ttft) if ttft and total > ttft else float("nan")
        print(f"   #{rodada}: TTFT {ttft} ms | total {total} ms | API {api} ms | fora da API {total - api} ms | "
              f"{tok} tokens | {taxa:.1f} tokens/s depois do 1º token")
print("\nLembre: tokens_saida inclui os tokens de pensamento, e o TTFT medido aqui inclui a partida do Claude Code.")
