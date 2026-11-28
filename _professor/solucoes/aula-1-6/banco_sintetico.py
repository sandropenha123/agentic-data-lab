"""Cria lab.benchmark sintético no banco de rascunho (sem chamar o modelo)."""
import random, sys, json
from pathlib import Path
import duckdb
V = Path(sys.argv[1])
sys.path.insert(0, str(V / "labs" / "aula-1-6"))
from tarefas import TAREFAS
rng = random.Random(42)
respostas_certas = {"cls-1": "acesso", "cls-2": "qualidade", "cls-3": "pipeline", "cls-4": "relatorio",
    "ext-1": '{"pedido": "PD-2026-0412", "valor": 1380.50, "data_entrega": "2026-12-14"}',
    "ext-2": '```json\n{"pedido": "PD-2026-0977", "valor": 245.9, "data_entrega": "2027-01-04"}\n```',
    "ext-3": '{"pedido": "PD-2026-1033", "valor": 12000.00, "data_entrega": "2026-12-18"}',
    "cnt-1": "1200", "cnt-2": "150,00", "cnt-3": "30"}
erradas_haiku = {"cnt-3": "28,8", "ext-3": '{"pedido": "PD-2026-1033", "valor": 11850.00, "data_entrega": "2026-12-18"}'}
linhas = []
for modelo, base_ms, fator in (("haiku", 900, 1.0), ("sonnet", 2200, 1.6)):
    for i, t in enumerate(TAREFAS):
        resp = erradas_haiku.get(t["id"], respostas_certas[t["id"]]) if modelo == "haiku" else respostas_certas[t["id"]]
        grav = 21000 if i == 0 else rng.randint(0, 40)
        lidos = 0 if i == 0 else 21000 + rng.randint(-50, 50)
        saida = int(rng.randint(40, 260) * fator) if t["tipo"] != "conta" else int(rng.randint(200, 700) * fator)
        api = int(base_ms + saida * (8 if modelo == "haiku" else 12) + rng.randint(0, 300))
        linhas.append((f"{modelo}/medium", modelo, "medium", f"claude-{modelo}-5-5", t["id"], t["tipo"], resp, rng.randint(3, 9) + len(t["prompt"]) // 3,
                       saida, grav, grav if i == 0 else 0, lidos, api + 400, api, api + 2500, 0.0, False, "2026-11-27T10:00:00"))
con = duckdb.connect(str(V / "dados" / "curso.duckdb"))
con.execute("CREATE SCHEMA IF NOT EXISTS lab")
con.execute("""CREATE OR REPLACE TABLE lab.benchmark (
    config VARCHAR, modelo VARCHAR, esforco VARCHAR, modelo_id VARCHAR, tarefa VARCHAR, tipo VARCHAR, resposta VARCHAR,
    input_tokens INTEGER, output_tokens INTEGER, cache_creation_input_tokens INTEGER,
    cache_creation_1h_input_tokens INTEGER, cache_read_input_tokens INTEGER,
    duracao_ms INTEGER, duracao_api_ms INTEGER, parede_ms INTEGER, custo_sdk_usd DOUBLE,
    erro BOOLEAN, em VARCHAR)""")
con.executemany("INSERT INTO lab.benchmark VALUES (" + ",".join("?" * 18) + ")", linhas)
con.close()
print(len(linhas), "linhas")
