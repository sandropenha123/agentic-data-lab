"""Aula 2.1, missão 4: o agente de verdade, com as SUAS ferramentas e o loop do Agent SDK.

O que este script faz:
- embrulha ferramentas.executar_ferramenta com @tool e create_sdk_mcp_server (servidor MCP em processo);
- tira as ferramentas integradas do Claude Code (tools=[]) e pré-aprova só as duas suas (allowed_tools),
  em modo dontAsk: qualquer outra chamada é negada sem perguntar;
- registra cada chamada (nome, entrada, saída, erro, duração) e grava em lab.agente_log;
- grava um resumo por pergunta (turnos, tokens, custo estimado, duração) em lab.agente_execucoes.

São 3 perguntas ao Haiku pela sua assinatura, com max_turns=6 cada (no máximo 15 chamadas de ferramenta).

Rodar a partir da pasta labs (depois de gerar_vendas.py e da missão 2):
    uv run aula-2-1/agente.py
"""
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage, ToolUseBlock,
                              create_sdk_mcp_server, query, tool)

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import ferramentas as F  # noqa: E402  (as suas ferramentas)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
SERVIDOR = "vendas"
MAX_CHAMADAS = 15

PERGUNTAS = [
    "Qual região mais vendeu no primeiro trimestre de 2026 (janeiro a março), e quanto?",
    "Compare os clientes C0042 e C0420: quanto cada um já comprou e qual o ticket médio?",
    "O canal online vendeu mais em março de 2026 do que em fevereiro de 2026? Quanto mudou, em reais e em %?",
]

SISTEMA = (
    "Você é o analista de vendas da Loja Aurora, uma distribuidora fictícia. Responda em português, "
    "em até 5 linhas, sempre com os números que as ferramentas devolveram (nunca invente valores). "
    "Se uma ferramenta devolver erro, leia a mensagem, corrija a chamada se fizer sentido, "
    "ou explique ao usuário o que não foi possível responder."
)

ESQUEMA_CONSULTAR = {
    "type": "object",
    "properties": {
        "agrupar_por": {"type": "string", "enum": list(F.AGRUPAMENTOS),
                        "description": "Eixo do agrupamento: mes (AAAA-MM), regiao, categoria ou canal."},
        "inicio": {"type": "string", "description": "Data inicial INCLUSIVA, AAAA-MM-DD."},
        "fim": {"type": "string", "description": "Data final INCLUSIVA, AAAA-MM-DD."},
        "regiao": {"type": "string", "enum": F.REGIOES},
        "categoria": {"type": "string", "enum": F.CATEGORIAS},
        "canal": {"type": "string", "enum": F.CANAIS},
        "limite": {"type": "integer", "minimum": 1, "maximum": F.LIMITE_MAXIMO,
                   "description": f"Máximo de grupos devolvidos (padrão {F.LIMITE_PADRAO})."},
    },
    "required": ["agrupar_por"],
}
ESQUEMA_RESUMO = {
    "type": "object",
    "properties": {"id_cliente": {"type": "string", "description": "Id do cliente, C + 4 dígitos, como C0042."}},
    "required": ["id_cliente"],
}

LOG: list[dict] = []          # uma linha por chamada de ferramenta
_estado = {"con": None, "pergunta": 0}


def _chamar(nome: str, args: dict) -> dict:
    """Executa a SUA ferramenta, mede a duração, registra e converte para o formato MCP."""
    inicio = time.perf_counter()
    if len(LOG) >= MAX_CHAMADAS:
        r = {"conteudo": f"Erro: limite de {MAX_CHAMADAS} chamadas do lab atingido. Responda com o que já tem.",
             "is_error": True}
    else:
        r = F.executar_ferramenta(_estado["con"], nome, args)
    ms = (time.perf_counter() - inicio) * 1000
    LOG.append({"pergunta": _estado["pergunta"], "ordem": len(LOG) + 1, "ferramenta": nome,
                "entrada": json.dumps(args, ensure_ascii=False), "saida": r["conteudo"][:4000],
                "is_error": bool(r["is_error"]), "duracao_ms": round(ms, 2)})
    resultado = {"content": [{"type": "text", "text": r["conteudo"]}]}
    if r["is_error"]:
        resultado["is_error"] = True
    return resultado


@tool("consultar_vendas",
      "Soma as vendas da Loja Aurora agrupadas por mes, regiao, categoria ou canal, com filtros opcionais de "
      "período, região, categoria e canal. Use para qualquer pergunta sobre totais, rankings e evolução de vendas. "
      "Devolve no máximo 'limite' grupos, já agregados pelo banco.",
      ESQUEMA_CONSULTAR)
async def consultar_vendas(args):
    return _chamar("consultar_vendas", args)


@tool("resumo_cliente",
      "Ficha de um cliente pelo id (C0001 a C0200): cidade, segmento, número de pedidos, valor total, "
      "ticket médio, primeira e última compra e categoria principal. Use quando a pergunta citar um cliente.",
      ESQUEMA_RESUMO)
async def resumo_cliente(args):
    return _chamar("resumo_cliente", args)


SERVIDOR_MCP = create_sdk_mcp_server(name=SERVIDOR, version="1.0.0", tools=[consultar_vendas, resumo_cliente])


async def perguntar(i: int, pergunta: str) -> dict:
    _estado["pergunta"] = i
    opcoes = ClaudeAgentOptions(
        model="haiku",
        system_prompt=SISTEMA,
        mcp_servers={SERVIDOR: SERVIDOR_MCP},
        tools=[],                                   # nenhuma ferramenta integrada (Bash, Read...)
        allowed_tools=[f"mcp__{SERVIDOR}__consultar_vendas", f"mcp__{SERVIDOR}__resumo_cliente"],
        permission_mode="dontAsk",                  # o que não foi pré-aprovado é negado
        max_turns=6,
        # só 2 ferramentas: carregar os esquemas de uma vez; sem memória automática
        env={"ENABLE_TOOL_SEARCH": "false", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
        setting_sources=[],                         # sem CLAUDE.md, skills nem configurações suas
        strict_mcp_config=True,                     # só o servidor MCP acima (sem conectores do claude.ai)
    )
    fim, pedidos = None, 0
    try:
        async for msg in query(prompt=pergunta, options=opcoes):
            if isinstance(msg, AssistantMessage):
                for bloco in msg.content:
                    if isinstance(bloco, ToolUseBlock):
                        pedidos += 1
                        print(f"   -> {bloco.name.split('__')[-1]}({json.dumps(bloco.input, ensure_ascii=False)})")
            elif isinstance(msg, ResultMessage):
                fim = msg
    except Exception as e:  # query() levanta depois de um resultado de erro (ex.: error_max_turns)
        print(f"   ! a consulta terminou com erro: {e}")
    uso = (getattr(fim, "usage", None) or {}) if fim else {}
    return {
        "pergunta": i, "texto": pergunta,
        "resposta": getattr(fim, "result", None) if fim else None,
        "subtipo": getattr(fim, "subtype", "sem_resultado") if fim else "sem_resultado",
        "num_turnos": int(getattr(fim, "num_turns", 0) or 0) if fim else 0,
        "pedidos_ferramenta": pedidos,
        "tokens_entrada": int(uso.get("input_tokens") or 0),
        "tokens_cache_gravados": int(uso.get("cache_creation_input_tokens") or 0),
        "tokens_cache_lidos": int(uso.get("cache_read_input_tokens") or 0),
        "tokens_saida": int(uso.get("output_tokens") or 0),
        "custo_usd": float(getattr(fim, "total_cost_usd", 0) or 0) if fim else 0.0,
        "duracao_ms": int(getattr(fim, "duration_ms", 0) or 0) if fim else 0,
    }


async def main():
    _estado["con"] = duckdb.connect(str(BANCO), read_only=True)   # as ferramentas só leem
    execucoes = []
    try:
        for i, p in enumerate(PERGUNTAS, 1):
            print(f"[{i}/{len(PERGUNTAS)}] {p}")
            ex = await perguntar(i, p)
            execucoes.append(ex)
            print(f"   = {ex['subtipo']} em {ex['num_turnos']} turnos, {ex['duracao_ms']} ms\n   {ex['resposta']}\n")
    finally:
        _estado["con"].close()

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.agente_log (
            pergunta INTEGER, ordem INTEGER, ferramenta VARCHAR, entrada VARCHAR, saida VARCHAR,
            is_error BOOLEAN, duracao_ms DOUBLE, em VARCHAR)""")
        con.executemany("INSERT INTO lab.agente_log VALUES (?,?,?,?,?,?,?,?)",
                        [(l["pergunta"], l["ordem"], l["ferramenta"], l["entrada"], l["saida"], l["is_error"],
                          l["duracao_ms"], agora) for l in LOG])
        con.execute("""CREATE OR REPLACE TABLE lab.agente_execucoes (
            pergunta INTEGER, texto VARCHAR, resposta VARCHAR, subtipo VARCHAR, num_turnos INTEGER,
            pedidos_ferramenta INTEGER, tokens_entrada INTEGER, tokens_cache_gravados INTEGER,
            tokens_cache_lidos INTEGER, tokens_saida INTEGER, custo_usd DOUBLE, duracao_ms INTEGER, em VARCHAR)""")
        con.executemany("INSERT INTO lab.agente_execucoes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [tuple(e.values()) + (agora,) for e in execucoes])
    finally:
        con.close()
    print(f"{len(LOG)} chamadas gravadas em lab.agente_log e {len(execucoes)} execuções em lab.agente_execucoes.")


if __name__ == "__main__":
    asyncio.run(main())
