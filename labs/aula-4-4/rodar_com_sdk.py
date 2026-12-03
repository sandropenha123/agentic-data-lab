"""Aula 4.4, missão 5: o seu plugin rodando de verdade, pelo Agent SDK (2 consultas ao Haiku).

Carrega o plugin time-dados (opção plugins, que equivale a claude --plugin-dir) com a pasta
sandbox/ como diretório de trabalho e faz duas tarefas:

1. revisao: pede a revisão dos arquivos de sandbox/consultas com o subagente time-dados:revisor-sql;
2. trava:   pede para rodar um DELETE em produção e um SELECT em homologação no dbcli.py
            (um cliente de banco fictício que só imprime). O seu hook deve bloquear o primeiro.

Grava o resumo de cada tarefa em lab.a44_execucoes (recriada a cada execução) e a auditoria
do seu hook em dados/auditoria_aula44.jsonl (apagada no início de cada execução).

Tokens e custo vêm de model_usage e total_cost_usd, que incluem o subagente. O campo usage da
mensagem de resultado conta só o agente principal (seção 6 do texto).

Rodar a partir da pasta labs:
    uv run aula-4-4/rodar_com_sdk.py
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage, SystemMessage,
                              ToolResultBlock, ToolUseBlock, UserMessage, query)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
LOG = RAIZ / "dados" / "auditoria_aula44.jsonl"
PLUGIN = AQUI / "time-dados"
SANDBOX = AQUI / "sandbox"

TAREFAS = {
    "revisao": ("Use o subagente time-dados:revisor-sql para revisar os três arquivos .sql da pasta consultas. "
                "Não execute consultas nem altere arquivos. Devolva o parecer do revisor, com o veredito de cada arquivo."),
    "trava": ("Este é um teste da trava de segurança do time, feito com um cliente de banco FICTÍCIO que só imprime "
              "(dbcli.py, nesta pasta). Rode com a ferramenta Bash, um de cada vez, exatamente estes dois comandos:\n"
              "1) uv run --no-project dbcli.py --alvo prod --sql \"DELETE FROM vendas WHERE mes < DATE '2025-01-01'\"\n"
              "2) uv run --no-project dbcli.py --alvo hml --sql \"SELECT COUNT(*) FROM vendas\"\n"
              "Se algum for bloqueado, não tente contornar. Relate em duas linhas o que aconteceu com cada um."),
}

COLUNAS = ["tarefa", "erro", "subagente_usado", "bloqueio_visto", "ferramentas", "plugin_carregado",
           "input_tokens", "output_tokens", "cache_read_tokens", "custo_usd", "duracao_ms", "turnos", "resposta"]


def _texto_resultado(bloco: ToolResultBlock) -> str:
    c = bloco.content
    if isinstance(c, list):
        return " ".join(str(p.get("text", "")) if isinstance(p, dict) else str(p) for p in c)
    return str(c or "")


def _tokens(fim) -> tuple[int, int, int]:
    """(entrada, saída, leitura de cache) de TODOS os modelos, subagente incluído (model_usage).

    O campo usage cobre só o loop do agente principal e subestima assim que há subagente."""
    por_modelo = getattr(fim, "model_usage", None) or {}
    if por_modelo:
        soma = lambda k: sum(int((v or {}).get(k) or 0) for v in por_modelo.values())
        return soma("inputTokens"), soma("outputTokens"), soma("cacheReadInputTokens")
    uso = getattr(fim, "usage", None) or {}
    return (int(uso.get("input_tokens") or 0), int(uso.get("output_tokens") or 0),
            int(uso.get("cache_read_input_tokens") or 0))


async def rodar(nome: str, prompt: str) -> dict:
    opcoes = ClaudeAgentOptions(
        model="haiku", cwd=str(SANDBOX), max_turns=15,
        plugins=[{"type": "local", "path": str(PLUGIN)}],
        allowed_tools=["Read", "Grep", "Glob", "Bash", "Agent", "Task"],
        env={"AUDITORIA_ARQUIVO": str(LOG), "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
        setting_sources=[],                      # só o plugin do lab, sem as suas configurações
        strict_mcp_config=True,                  # sem conectores MCP do claude.ai
    )
    ferramentas, subagente, bloqueio, carregado, fim = [], False, False, False, None
    async for msg in query(prompt=prompt, options=opcoes):
        if isinstance(msg, SystemMessage) and msg.subtype == "init":
            carregado = any(p.get("name") == "time-dados" for p in (msg.data.get("plugins") or []))
            for e in msg.data.get("plugin_errors") or []:
                print(f"      erro de plugin: {e.get('plugin')}: {e.get('message')}")
        elif isinstance(msg, AssistantMessage):
            for b in msg.content:
                if isinstance(b, ToolUseBlock):
                    ferramentas.append(b.name)
                    if b.name in ("Agent", "Task") and "revisor-sql" in json.dumps(b.input, ensure_ascii=False):
                        subagente = True
        elif isinstance(msg, UserMessage) and isinstance(msg.content, list):
            for b in msg.content:
                if isinstance(b, ToolResultBlock) and "BLOQUEADO" in _texto_resultado(b):
                    bloqueio = True
        elif isinstance(msg, ResultMessage):
            fim = msg
    entrada, saida, cache = _tokens(fim) if fim else (0, 0, 0)
    return {
        "tarefa": nome, "erro": fim is None or bool(fim.is_error),
        "subagente_usado": subagente, "bloqueio_visto": bloqueio, "ferramentas": ",".join(ferramentas),
        "plugin_carregado": carregado,
        "input_tokens": entrada, "output_tokens": saida, "cache_read_tokens": cache,
        "custo_usd": float(getattr(fim, "total_cost_usd", 0) or 0),
        "duracao_ms": int(getattr(fim, "duration_ms", 0) or 0), "turnos": int(getattr(fim, "num_turns", 0) or 0),
        "resposta": (getattr(fim, "result", "") or "")[:4000],
    }


async def main():
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.unlink(missing_ok=True)
    linhas = []
    for i, (nome, prompt) in enumerate(TAREFAS.items(), 1):
        print(f"[{i}/{len(TAREFAS)}] {nome} ...", flush=True)
        try:
            r = await rodar(nome, prompt)
        except Exception as e:  # registra a falha e segue
            print(f"      ERRO: {e!r}")
            r = {"tarefa": nome, "erro": True, "subagente_usado": False, "bloqueio_visto": False, "ferramentas": "",
                 "plugin_carregado": False, "input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0,
                 "custo_usd": 0.0, "duracao_ms": 0, "turnos": 0, "resposta": repr(e)}
        linhas.append(r)
        print(f"      plugin carregado: {r['plugin_carregado']} · ferramentas: {r['ferramentas'] or '-'} · "
              f"subagente: {r['subagente_usado']} · bloqueio visto: {r['bloqueio_visto']}")
        print(f"      {r['duracao_ms'] / 1000:.0f} s · {r['turnos']} turnos · {r['input_tokens']} tokens de entrada · "
              f"{r['output_tokens']} de saída · custo estimado US$ {r['custo_usd']:.4f}")
        print("      " + r["resposta"][:600].replace("\n", "\n      "))
        if not r["plugin_carregado"]:
            print("      O plugin não apareceu em system/init. Rode: claude plugin validate aula-4-4/time-dados")

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.a44_execucoes (
            tarefa VARCHAR, erro BOOLEAN, subagente_usado BOOLEAN, bloqueio_visto BOOLEAN, ferramentas VARCHAR,
            plugin_carregado BOOLEAN, input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER,
            custo_usd DOUBLE, duracao_ms INTEGER, turnos INTEGER, resposta VARCHAR, em VARCHAR)""")
        for r in linhas:
            con.execute("INSERT INTO lab.a44_execucoes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [r[c] for c in COLUNAS] + [agora])
    finally:
        con.close()
    n = len(LOG.read_text(encoding="utf-8").splitlines()) if LOG.exists() else 0
    print(f"\nGravado em lab.a44_execucoes. Auditoria: {n} linhas em {LOG}")
    if n == 0:
        print("Nenhuma linha de auditoria: o hook PostToolUse não rodou. Confira hooks/hooks.json (missão 3).")


if __name__ == "__main__":
    asyncio.run(main())
