"""Aula 1.1, missão 2: treina o SEU bpe.py no corpus em português e mostra o que ele aprendeu.

Grava as junções em dados/bpe_juncoes_aula11.json, para o comparar.py reaproveitar.

Rodar a partir da pasta labs:
    uv run aula-1-1/treinar_corpus.py
"""
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpe  # noqa: E402  (o seu tokenizador)
from textos import PROSA_EN, PROSA_PT  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

N_JUNCOES = 300
DADOS = AQUI.parents[1] / "dados"
SAIDA = DADOS / "bpe_juncoes_aula11.json"

corpus = (AQUI / "corpus_pt.txt").read_text(encoding="utf-8").replace("_", " ")
palavras = corpus.split()
print(f"corpus: {len(palavras)} palavras, {len(set(palavras))} distintas")

inicio = time.perf_counter()
juncoes = bpe.treinar(corpus, N_JUNCOES)
print(f"treino: {len(juncoes)} junções em {time.perf_counter() - inicio:.1f} s")

print("\nprimeiras 20 junções (por que essas?):")
for i, (a, b) in enumerate(juncoes[:20], 1):
    print(f"  {i:>2}. {a!r} + {b!r} -> {a + b!r}")
print("\núltimas 10 junções:")
for i, (a, b) in enumerate(juncoes[-10:], len(juncoes) - 9):
    print(f"  {i:>3}. {a!r} + {b!r} -> {a + b!r}")

base = sum(len(p) + 1 for p in palavras)
tokens = len(bpe.codificar(corpus, juncoes))
print(f"\ncorpus em caracteres: {base} tokens | com o seu BPE: {tokens} tokens | compressão: {1 - tokens / base:.1%}")
print(f"fertilidade prosa em português: {bpe.fertilidade(PROSA_PT, juncoes):.2f}")
print(f"fertilidade prosa em inglês:    {bpe.fertilidade(PROSA_EN, juncoes):.2f}")

DADOS.mkdir(parents=True, exist_ok=True)
SAIDA.write_text(json.dumps(juncoes, ensure_ascii=False), encoding="utf-8")
print(f"\njunções gravadas em {SAIDA}")
