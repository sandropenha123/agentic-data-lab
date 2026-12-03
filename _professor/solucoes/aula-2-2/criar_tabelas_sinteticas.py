"""Validação offline da Aula 2.2: grava no banco o que o rodar_real.py gravaria, sem chamar o Claude.

Uso (na pasta <rascunho>/labs):  python aula-2-2/criar_tabelas_sinteticas.py
Tempos, tokens e custos são plausíveis (inventados); os números de chamadas seguem o desenho de cada padrão.
"""
import json
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

# (padrao, etapa, inicio_s, duracao_s, tokens_entrada, tokens_saida)
CHAMADAS = []
t = 0.0
for etapa, dur, tin, tout in (("Extraia da ocorrência abaixo os dados em JSON", 1.9, 190, 62),
                             ("Abaixo há o JSON de uma ocorrência", 2.1, 215, 70),
                             ("Com base no JSON abaixo, escreva uma mensagem", 2.4, 240, 85)):
    CHAMADAS.append(("encadeamento", etapa, t, dur, tin, tout)); t += dur
t += 0.1
for _ in range(3):
    for etapa, dur, tin, tout in (("Classifique a ENTRADA em exatamente uma das categorias", 1.2, 120, 3),
                                  ("Você é do time financeiro da Loja Aurora", 1.8, 130, 40)):
        CHAMADAS.append(("roteamento", etapa, t, dur, tin, tout)); t += dur
t += 0.1
inicio = t
fins = []
for i, dur in enumerate((2.4, 2.6, 2.9, 2.5, 2.5)):
    if i < 3:
        ini = inicio
    else:
        ini = sorted(fins)[i - 3]
    CHAMADAS.append(("paralelizacao", "Resuma a ocorrência em até 12 palavras", ini, dur, 95, 22))
    fins.append(ini + dur)
t = max(fins) + 0.1
for dur in (1.7, 1.9, 1.8):
    CHAMADAS.append(("votacao", "Classifique a urgência da ocorrência", t, dur, 80, 2))
t += 2.0
for etapa, dur, tin, tout in (("Escreva um resumo executivo de no máximo 30 palavras", 3.1, 520, 48),
                             ("Você é um avaliador rigoroso. Avalie o RASCUNHO", 1.9, 640, 38),
                             ("Escreva um resumo executivo de no máximo 30 palavras", 3.4, 760, 46),
                             ("Você é um avaliador rigoroso. Avalie o RASCUNHO", 1.8, 650, 36)):
    CHAMADAS.append(("avaliador_otimizador", etapa, t, dur, tin, tout)); t += dur

con = duckdb.connect(str(BANCO))
con.execute("CREATE SCHEMA IF NOT EXISTS lab")
con.execute("""CREATE OR REPLACE TABLE lab.padroes_chamadas (
    padrao VARCHAR, ordem INTEGER, etapa VARCHAR, prompt_chars INTEGER, saida_chars INTEGER,
    tokens_entrada INTEGER, tokens_cache_gravados INTEGER, tokens_cache_lidos INTEGER, tokens_saida INTEGER,
    custo_usd DOUBLE, inicio_s DOUBLE, fim_s DOUBLE, erro VARCHAR, em VARCHAR)""")
linhas = []
for ordem, (pad, etapa, ini, dur, tin, tout) in enumerate(CHAMADAS, 1):
    linhas.append((pad, ordem, etapa[:60], tin * 4, tout * 4, 12, 0, tin, tout, round((tin * 0.1 + tout * 0.5) / 1e6, 6),
                   round(ini, 3), round(ini + dur, 3), None, "sintetico"))
con.executemany("INSERT INTO lab.padroes_chamadas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", linhas)
con.execute("""CREATE OR REPLACE TABLE lab.padroes_execucoes (
    padrao VARCHAR, chamadas INTEGER, tempo_total_s DOUBLE, soma_chamadas_s DOUBLE, tokens_entrada INTEGER,
    tokens_saida INTEGER, custo_usd DOUBLE, detalhe VARCHAR, em VARCHAR)""")
execs = []
for pad in ("encadeamento", "roteamento", "paralelizacao", "votacao", "avaliador_otimizador"):
    ls = [l for l in linhas if l[0] == pad]
    total = max(l[11] for l in ls) - min(l[10] for l in ls)
    execs.append((pad, len(ls), round(total, 3), round(sum(l[11] - l[10] for l in ls), 3),
                  sum(l[5] + l[6] + l[7] for l in ls), sum(l[8] for l in ls), round(sum(l[9] for l in ls), 6),
                  json.dumps({"nota": "resultado sintético"}, ensure_ascii=False), "sintetico"))
con.executemany("INSERT INTO lab.padroes_execucoes VALUES (?,?,?,?,?,?,?,?,?)", execs)
con.close()
print("tabelas sintéticas gravadas:", [(e[0], e[1], e[2], e[3]) for e in execs])
