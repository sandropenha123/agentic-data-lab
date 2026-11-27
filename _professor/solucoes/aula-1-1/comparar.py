import json, sys
from pathlib import Path
import duckdb
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import bpe
from textos import TEXTOS
sys.stdout.reconfigure(encoding="utf-8")
RAIZ = AQUI.parents[1]
j = [tuple(x) for x in json.loads((RAIZ / "dados" / "bpe_juncoes_aula11.json").read_text(encoding="utf-8"))]
con = duckdb.connect(str(RAIZ / "dados" / "curso.duckdb"), read_only=True)
m = {v: c for v, c in con.execute("SELECT variante, tokens_conteudo FROM lab.tokens_claude").fetchall()}
con.close()
print(f"{'texto':<10}{'palavras':>9}{'chars':>7}{'claude':>8}{'fert':>6}{'ch/tok':>7}{'meu bpe':>8}")
for v, t in TEXTOS.items():
    p = len(t.split()); c = len(t); tk = m[v]
    print(f"{v:<10}{p:>9}{c:>7}{tk:>8}{tk/p:>6.2f}{c/tk:>7.2f}{bpe.fertilidade(t.replace('_',' '), j):>8.2f}")
print(f"razão pt/en (Claude): {m['prosa-pt']/m['prosa-en']:.2f}".replace(".", ","))
