"""Aula 1.8, missão 4 (SOLUÇÃO DE REFERÊNCIA): resume lab.extracoes."""
import sys
from pathlib import Path

import duckdb

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = Path(__file__).resolve().parents[2] / "dados" / "curso.duckdb"
con = duckdb.connect(str(BANCO), read_only=True)
try:
    linhas = con.execute("""SELECT doc_id, tentativa, valido, n_erros, erros, tokens_entrada, tokens_saida
                            FROM lab.extracoes ORDER BY doc_id, tentativa""").fetchall()
finally:
    con.close()

finais = {}
for doc, tent, valido, n_erros, erros, ent, sai in linhas:
    finais[doc] = valido
    print(f"{doc}  tentativa {tent}  {'válido' if valido else f'{n_erros} erro(s)'}  entrada {ent}  saída {sai}")
    for e in (erros or "").splitlines():
        print(f"      {e}")
primeira = sum(1 for _, t, v, *_ in linhas if t == 1 and v)
print(f"\nválidos na primeira tentativa: {primeira}/8")
print(f"válidos no final: {sum(finais.values())}/8")
print(f"tokens de entrada: {sum(l[5] for l in linhas)}")
print(f"tokens de saída: {sum(l[6] for l in linhas)}")
