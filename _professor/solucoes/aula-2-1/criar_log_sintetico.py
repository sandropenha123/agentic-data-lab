"""Validação offline da Aula 2.1: grava no banco o que o agente.py gravaria, sem chamar o Claude.

Uso (na pasta <rascunho>/labs):  python aula-2-1/criar_log_sintetico.py
As saídas das ferramentas são as reais (executar_ferramenta da referência); turnos e tokens são plausíveis.
"""
import json
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import ferramentas as F  # noqa: E402
import gerar_vendas  # noqa: E402

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
CHAMADAS = [
    (1, "consultar_vendas", {"agrupar_por": "regiao", "inicio": "2026-01-01", "fim": "2026-03-31"}),
    (2, "resumo_cliente", {"id_cliente": "C0042"}),
    (2, "resumo_cliente", {"id_cliente": "C0420"}),
    (3, "consultar_vendas", {"agrupar_por": "mes", "canal": "online", "inicio": "2026-02-01", "fim": "2026-03-31"}),
]
EXECUCOES = [(1, 2, 1, 21500, 260), (2, 2, 2, 22800, 340), (3, 2, 1, 21900, 300)]

con = duckdb.connect(str(BANCO))
gerar_vendas.popular(con)
log = []
for ordem, (p, nome, entrada) in enumerate(CHAMADAS, 1):
    r = F.executar_ferramenta(con, nome, entrada)
    log.append((p, ordem, nome, json.dumps(entrada, ensure_ascii=False), r["conteudo"], r["is_error"], 3.2, "sintetico"))
con.execute("""CREATE OR REPLACE TABLE lab.agente_log (pergunta INTEGER, ordem INTEGER, ferramenta VARCHAR,
    entrada VARCHAR, saida VARCHAR, is_error BOOLEAN, duracao_ms DOUBLE, em VARCHAR)""")
con.executemany("INSERT INTO lab.agente_log VALUES (?,?,?,?,?,?,?,?)", log)
con.execute("""CREATE OR REPLACE TABLE lab.agente_execucoes (pergunta INTEGER, texto VARCHAR, resposta VARCHAR,
    subtipo VARCHAR, num_turnos INTEGER, pedidos_ferramenta INTEGER, tokens_entrada INTEGER,
    tokens_cache_gravados INTEGER, tokens_cache_lidos INTEGER, tokens_saida INTEGER, custo_usd DOUBLE,
    duracao_ms INTEGER, em VARCHAR)""")
con.executemany("INSERT INTO lab.agente_execucoes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [(p, f"pergunta {p}", "resposta sintética", "success", t, n, 3000, 1500, e - 4500, s, 0.004, 6000,
                  "sintetico") for p, t, n, e, s in EXECUCOES])
con.close()
print("log sintético gravado")
