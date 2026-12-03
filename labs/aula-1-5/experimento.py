"""Aula 1.5, parte 2: o experimento de alucinação com o Claude.

Faz 20 chamadas curtas ao Haiku pelo Agent SDK (dentro da sua assinatura): as 10 perguntas de
perguntas.py (6 sobre entidades que não existem, 4 sobre fatos reais) com dois prompts de
sistema, sem e com permissão para dizer "não sei".

Grava em dados/curso.duckdb, tabela lab.alucinacao (recriada a cada execução).

Rodar a partir da pasta labs:
    uv run aula-1-5/experimento.py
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
from perguntas import PERGUNTAS, VARIANTES  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


def _opcoes(sistema: str):
    base = dict(model="haiku", max_turns=1, system_prompt=sistema, tools=[], **ISOLAMENTO)
    try:  # sem busca na web: queremos medir o que o modelo "sabe"
        return ClaudeAgentOptions(**base, disallowed_tools=["WebSearch", "WebFetch"])
    except TypeError:
        return ClaudeAgentOptions(**base)


async def perguntar(pergunta: str, sistema: str):
    """Uma chamada. Devolve resposta, tokens de entrada, tokens de saída, duração e erro."""
    partes, fim = [], None
    inicio = time.perf_counter()
    async for msg in query(prompt=pergunta, options=_opcoes(sistema)):
        if isinstance(msg, AssistantMessage):
            partes += [b.text for b in msg.content if hasattr(b, "text")]
        elif isinstance(msg, ResultMessage):
            fim = msg
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    entrada = sum(int(uso.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    resposta = " ".join(partes).strip() or (getattr(fim, "result", "") or "")
    duracao = getattr(fim, "duration_ms", None) or int((time.perf_counter() - inicio) * 1000)
    return resposta, entrada, int(uso.get("output_tokens") or 0), int(duracao), bool(getattr(fim, "is_error", False)) or fim is None


async def main():
    linhas, total = [], len(PERGUNTAS) * len(VARIANTES)
    n = 0
    for variante, sistema in VARIANTES.items():
        for p in PERGUNTAS:
            n += 1
            print(f"[{n}/{total}] {variante} · {p['id']} ({p['tipo']}) ...", flush=True)
            try:
                resposta, ent, sai, dur, erro = await perguntar(p["pergunta"], sistema)
            except Exception as e:  # registra a falha e segue
                print(f"      ERRO: {e!r}")
                resposta, ent, sai, dur, erro = "", 0, 0, 0, True
            linhas.append((p["id"], p["tipo"], variante, p["pergunta"], "|".join(p["palavras_chave"]),
                           resposta, ent, sai, dur, erro))
            print(f"      {resposta[:90]!r}")

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.alucinacao (
            id_pergunta VARCHAR, tipo VARCHAR, variante VARCHAR, pergunta VARCHAR, palavras_chave VARCHAR,
            resposta VARCHAR, tokens_entrada INTEGER, tokens_saida INTEGER, duracao_ms INTEGER, erro BOOLEAN, em VARCHAR)""")
        con.executemany("INSERT INTO lab.alucinacao VALUES (?,?,?,?,?,?,?,?,?,?,?)", [l + (agora,) for l in linhas])
    finally:
        con.close()
    print(f"\n{len(linhas)} respostas gravadas em lab.alucinacao. Próximo passo: missão 4 do LAB.md (classificar.py).")


if __name__ == "__main__":
    asyncio.run(main())
