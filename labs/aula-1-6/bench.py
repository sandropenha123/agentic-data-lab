"""Aula 1.6, missão 2: roda o mini-benchmark no Haiku e no Sonnet e grava tudo em lab.benchmark.

São 10 tarefas × 2 configurações = 20 chamadas curtas pelo Agent SDK, dentro da sua assinatura
(sem chave de API). Para cada chamada, grava a resposta, os tokens do usage (entrada, saída,
gravação e leitura de cache), as durações e o custo estimado pelo SDK.

A tabela lab.benchmark é recriada a cada execução (idempotente).

Rodar a partir da pasta labs:
    uv run aula-1-6/bench.py
"""
import asyncio
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, query

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from tarefas import TAREFAS  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
SISTEMA = ("Você é um assistente de dados da Loja Aurora. Siga exatamente o formato de resposta pedido, "
           "sem explicações e sem texto antes ou depois.")

# (modelo, esforço). Desafio extra do LAB.md: acrescente ("haiku", "low") e compare.
CONFIGS = [("haiku", "medium"), ("sonnet", "medium")]


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


def _opcoes(modelo: str, esforco: str):
    """Monta as opções. Se a sua versão do SDK não aceitar `effort`, roda no esforço padrão do modelo."""
    try:
        return ClaudeAgentOptions(model=modelo, max_turns=1, system_prompt=SISTEMA, effort=esforco, tools=[], **ISOLAMENTO), esforco
    except TypeError:
        return ClaudeAgentOptions(model=modelo, max_turns=1, system_prompt=SISTEMA, tools=[], **ISOLAMENTO), "padrao"


async def rodar(prompt: str, modelo: str, esforco: str) -> dict:
    """Uma chamada. Devolve a resposta, os tokens, as durações e o custo estimado pelo SDK."""
    opcoes, esforco_usado = _opcoes(modelo, esforco)
    partes, fim, modelo_id = [], None, ""
    inicio = time.perf_counter()
    async for msg in query(prompt=prompt, options=opcoes):
        if isinstance(msg, AssistantMessage):
            partes += [b.text for b in msg.content if hasattr(b, "text")]
            modelo_id = getattr(msg, "model", "") or modelo_id  # o ID que o apelido escolheu
        elif isinstance(msg, ResultMessage):
            fim = msg
    parede_ms = int((time.perf_counter() - inicio) * 1000)
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    detalhe = uso.get("cache_creation") or {}
    if not isinstance(detalhe, dict):
        detalhe = dict(getattr(detalhe, "__dict__", {}) or {})
    resposta = "".join(partes).strip() or (getattr(fim, "result", "") or "")
    return {
        "esforco": esforco_usado,
        "modelo_id": modelo_id,
        "resposta": resposta,
        "input_tokens": int(uso.get("input_tokens") or 0),
        "output_tokens": int(uso.get("output_tokens") or 0),
        "cache_creation_input_tokens": int(uso.get("cache_creation_input_tokens") or 0),
        # parte das gravações que foi para o cache de 1 hora (cobrada a 2x); o resto é de 5 min (1,25x)
        "cache_creation_1h_input_tokens": int(detalhe.get("ephemeral_1h_input_tokens") or 0),
        "cache_read_input_tokens": int(uso.get("cache_read_input_tokens") or 0),
        "duracao_ms": int(getattr(fim, "duration_ms", 0) or parede_ms),
        "duracao_api_ms": int(getattr(fim, "duration_api_ms", 0) or 0),
        "parede_ms": parede_ms,
        "custo_sdk_usd": float(getattr(fim, "total_cost_usd", 0) or 0),
        "erro": bool(getattr(fim, "is_error", False)) or fim is None,
    }


COLUNAS = ["config", "modelo", "esforco", "modelo_id", "tarefa", "tipo", "resposta", "input_tokens", "output_tokens",
           "cache_creation_input_tokens", "cache_creation_1h_input_tokens", "cache_read_input_tokens",
           "duracao_ms", "duracao_api_ms", "parede_ms", "custo_sdk_usd", "erro", "em"]


async def main():
    linhas = []
    total = len(CONFIGS) * len(TAREFAS)
    i = 0
    for modelo, esforco in CONFIGS:
        for t in TAREFAS:
            i += 1
            print(f"[{i}/{total}] {modelo}/{esforco} · {t['id']} ...", flush=True)
            try:
                r = await rodar(t["prompt"], modelo, esforco)
            except Exception as e:  # registra a falha e segue
                print(f"      ERRO: {e!r}")
                r = {"esforco": esforco, "modelo_id": "", "resposta": f"ERRO: {e!r}", "input_tokens": 0, "output_tokens": 0,
                     "cache_creation_input_tokens": 0, "cache_creation_1h_input_tokens": 0,
                     "cache_read_input_tokens": 0, "duracao_ms": 0, "duracao_api_ms": 0, "parede_ms": 0,
                     "custo_sdk_usd": 0.0, "erro": True}
            r.update(config=f"{modelo}/{r['esforco']}", modelo=modelo, tarefa=t["id"], tipo=t["tipo"],
                     em=datetime.now().isoformat(timespec="seconds"))
            linhas.append(tuple(r[c] for c in COLUNAS))
            print(f"      {r['resposta'][:60]!r} · entrada {r['input_tokens']} + cache {r['cache_read_input_tokens']}"
                  f"/{r['cache_creation_input_tokens']} · saída {r['output_tokens']} · {r['duracao_api_ms']} ms")

    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.benchmark (
            config VARCHAR, modelo VARCHAR, esforco VARCHAR, modelo_id VARCHAR, tarefa VARCHAR, tipo VARCHAR, resposta VARCHAR,
            input_tokens INTEGER, output_tokens INTEGER, cache_creation_input_tokens INTEGER,
            cache_creation_1h_input_tokens INTEGER, cache_read_input_tokens INTEGER,
            duracao_ms INTEGER, duracao_api_ms INTEGER, parede_ms INTEGER, custo_sdk_usd DOUBLE,
            erro BOOLEAN, em VARCHAR)""")
        con.executemany(f"INSERT INTO lab.benchmark VALUES ({', '.join('?' * len(COLUNAS))})", linhas)
    finally:
        con.close()
    print(f"\n{len(linhas)} chamadas gravadas em lab.benchmark. Próximo passo: missão 3 do LAB.md (avaliar.py).")


if __name__ == "__main__":
    asyncio.run(main())
