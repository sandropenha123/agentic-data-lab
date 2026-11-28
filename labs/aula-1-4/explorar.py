"""Aula 1.4, missão 4: usa o SEU amostrador.py para mostrar, com números, o que cada botão faz.

Rodar a partir da pasta labs:
    uv run aula-1-4/explorar.py
"""
import random
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import amostrador as a  # noqa: E402  (o seu amostrador)
from formato import permitidos_status, valida_status  # noqa: E402
from modelo_bigramas import ModeloBigramas  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

m = ModeloBigramas()

print("1) Depois de 'chegou', os 5 tokens mais prováveis em três temperaturas")
z = m.logits("chegou")
ordem = sorted(range(len(z)), key=lambda i: -z[i])[:5]
print(f"   {'token':<10}" + "".join(f"{'T=' + str(t):>9}" for t in (0.5, 1.0, 2.0)))
tabelas = {t: a.softmax_temperatura(z, t) for t in (0.5, 1.0, 2.0)}
for i in ordem:
    print(f"   {m.vocab[i]:<10}" + "".join(f"{tabelas[t][i]:>9.3f}" for t in (0.5, 1.0, 2.0)))

print("\n2) A mesma geração com botões diferentes (5 sementes cada)")
for rotulo, kw in [("gulosa (T=0)", dict(temperatura=0)),
                   ("T=0.7, top_p=0.9", dict(temperatura=0.7, top_p=0.9)),
                   ("T=1.0", dict(temperatura=1.0)),
                   ("T=2.0", dict(temperatura=2.0)),
                   ("T=2.0, top_k=3", dict(temperatura=2.0, top_k=3))]:
    print(f"   {rotulo}")
    vistas = set()
    for s in range(5):
        frase = " ".join(a.gerar(m, rng=random.Random(s), **kw))
        vistas.add(frase)
        print(f"      {frase}")
    print(f"      -> {len(vistas)} frase(s) distinta(s)")

print("\n3) Formato { status : <valor> }: 200 gerações com T=1.5, a partir de '{'")
rng = random.Random(0)
livre = sum(valida_status(["{"] + a.gerar(m, inicio="{", temperatura=1.5, rng=rng)) for _ in range(200))
restrita = sum(valida_status(a.gerar(m, temperatura=1.5, rng=rng, permitidos=permitidos_status)) for _ in range(200))
print(f"   sem gramática: {livre}/200 válidas | com gramática: {restrita}/200 válidas")

print("\n4) KV cache do modelo de exemplo (32 camadas, 8 cabeças kv, dimensão 128, 2 bytes)")
for n in (1, 8_192, 32_768, 131_072, 1_000_000):
    gib = a.custo_kv_cache(32, 8, 128, n) / 2**30
    print(f"   {n:>9,} tokens -> {gib:10.4f} GiB".replace(",", "."))

print("\n5) Latência: TTFT de 0,8 s e 70 tokens/s")
for n in (20, 150, 350, 1000):
    print(f"   {n:>5} tokens de saída -> {a.tempo_resposta(0.8, n, 70):5.2f} s")
