"""Aula 4.1, missão 3: o registro (trace) de cada execução do agente (SOLUÇÃO DE REFERÊNCIA).

O Agent SDK entrega um fluxo de mensagens (SystemMessage, AssistantMessage, UserMessage, ResultMessage).
Aqui você transforma cada mensagem em eventos simples (dicts), resume uma execução e grava tudo no
DuckDB. São funções puras: os testes criam mensagens do SDK à mão, sem chamar o modelo.

Testes desta parte:  uv run pytest aula-4-1 -k registro
"""
import json

from claude_agent_sdk import (AssistantMessage, ResultMessage, SystemMessage, TextBlock, ThinkingBlock,
                              ToolResultBlock, ToolUseBlock, UserMessage)

PREFIXO = "mcp__mercado__"
# US$ por milhão de tokens, da tabela de preços da Aula 1.6 (prompts de até 100 mil tokens):
# (entrada, saída, fator da leitura de cache sobre a entrada). A gravação de cache (TTL de 5 min) custa 1,25x a entrada
# em todos os modelos; a leitura custa 0,1x no Haiku 5.5 e 0,05x no Sonnet 5.5 e no Opus 5.5.
PRECOS = {"haiku": (0.10, 0.50, 0.10), "sonnet": (2.0, 10.0, 0.05), "opus": (4.0, 20.0, 0.05)}


def nome_curto(ferramenta: str) -> str:
    """'mcp__mercado__comparar_precos' -> 'comparar_precos'. Nomes sem o prefixo voltam iguais."""
    return ferramenta[len(PREFIXO):] if ferramenta.startswith(PREFIXO) else ferramenta


def _texto_do_resultado(conteudo) -> str:
    if conteudo is None:
        return ""
    if isinstance(conteudo, str):
        return conteudo
    return "".join(b.get("text", "") for b in conteudo if isinstance(b, dict))


def eventos_da_mensagem(msg) -> list[dict]:
    """Converte UMA mensagem do SDK em zero ou mais eventos (dicts), na ordem dos blocos.

    - SystemMessage com subtype "init" -> [{"tipo": "inicio", "modelo": data.get("model"),
      "ferramentas": [nome_curto(t) for t in data.get("tools", [])]}]; outros subtypes -> [];
    - AssistantMessage -> um evento por bloco, todos com "id_mensagem": msg.message_id:
        TextBlock     -> {"tipo": "texto", "texto": bloco.text}
        ThinkingBlock -> {"tipo": "pensamento", "caracteres": len(bloco.thinking)}
        ToolUseBlock  -> {"tipo": "chamada", "id": bloco.id, "ferramenta": nome_curto(bloco.name), "entrada": bloco.input}
    - UserMessage cujo content é lista -> um evento por ToolResultBlock:
        {"tipo": "resultado", "id": bloco.tool_use_id, "erro": bool(bloco.is_error),
         "caracteres": tamanho do texto do resultado (content pode ser str, lista de blocos {"type","text"} ou None)}
      (UserMessage com content str -> [])
    - ResultMessage -> [{"tipo": "fim", "subtipo", "turnos": num_turns, "duracao_ms", "custo_usd": total_cost_usd or 0.0,
       "tokens_entrada", "tokens_saida", "cache_leitura", "cache_gravacao" (de usage; ausentes = 0),
       "resposta": result}]
    - qualquer outra coisa -> []
    """
    if isinstance(msg, SystemMessage):
        if msg.subtype != "init":
            return []
        data = msg.data or {}
        return [{"tipo": "inicio", "modelo": data.get("model"), "ferramentas": [nome_curto(t) for t in data.get("tools", [])]}]
    if isinstance(msg, AssistantMessage):
        eventos = []
        for b in msg.content:
            if isinstance(b, TextBlock):
                ev = {"tipo": "texto", "texto": b.text}
            elif isinstance(b, ThinkingBlock):
                ev = {"tipo": "pensamento", "caracteres": len(b.thinking)}
            elif isinstance(b, ToolUseBlock):
                ev = {"tipo": "chamada", "id": b.id, "ferramenta": nome_curto(b.name), "entrada": b.input}
            else:
                continue
            ev["id_mensagem"] = msg.message_id
            eventos.append(ev)
        return eventos
    if isinstance(msg, UserMessage):
        if not isinstance(msg.content, list):
            return []
        return [{"tipo": "resultado", "id": b.tool_use_id, "erro": bool(b.is_error),
                 "caracteres": len(_texto_do_resultado(b.content))}
                for b in msg.content if isinstance(b, ToolResultBlock)]
    if isinstance(msg, ResultMessage):
        uso = msg.usage or {}
        return [{"tipo": "fim", "subtipo": msg.subtype, "turnos": msg.num_turns, "duracao_ms": msg.duration_ms,
                 "custo_usd": float(msg.total_cost_usd or 0.0),
                 "tokens_entrada": int(uso.get("input_tokens") or 0), "tokens_saida": int(uso.get("output_tokens") or 0),
                 "cache_leitura": int(uso.get("cache_read_input_tokens") or 0),
                 "cache_gravacao": int(uso.get("cache_creation_input_tokens") or 0),
                 "resposta": msg.result}]
    return []


def custo_estimado(fim: dict, modelo: str = "haiku") -> float:
    """Custo em US$ de uma execução pelos tokens do evento "fim" e pela tabela PRECOS.

    custo = (entrada x pe + cache_gravacao x 1,25 x pe + cache_leitura x fl x pe + saida x ps) / 1.000.000
    com (pe, ps, fl) = PRECOS[modelo]: não escreva 0,1 fixo, o fator da leitura muda de modelo para modelo.
    Chaves ausentes em `fim` valem 0. Modelo fora de PRECOS -> ValueError.
    """
    if modelo not in PRECOS:
        raise ValueError(f"modelo {modelo!r} sem preço; use um de {sorted(PRECOS)}")
    pe, ps, fl = PRECOS[modelo]
    total = (fim.get("tokens_entrada", 0) * pe + fim.get("cache_gravacao", 0) * 1.25 * pe
             + fim.get("cache_leitura", 0) * fl * pe + fim.get("tokens_saida", 0) * ps)
    return total / 1_000_000


def resumir(eventos: list[dict]) -> dict:
    """Resumo de uma execução a partir da lista de eventos.

    Devolve {"ferramentas": [nomes das chamadas, na ordem], "chamadas": int, "erros_ferramenta": int
    (resultados com erro), "sem_resultado": int (chamadas cujo id não tem evento "resultado"),
    "passos": int (ids de mensagem distintos entre texto/pensamento/chamada), "subtipo", "turnos",
    "custo_usd", "tokens_entrada", "tokens_saida", "cache_leitura", "cache_gravacao", "resposta"}.
    Os campos do "fim" vêm do último evento "fim"; sem ele: subtipo "sem_resultado", números 0 e resposta None.
    """
    chamadas = [e for e in eventos if e["tipo"] == "chamada"]
    resultados = {e["id"]: e for e in eventos if e["tipo"] == "resultado"}
    fins = [e for e in eventos if e["tipo"] == "fim"]
    fim = fins[-1] if fins else {"subtipo": "sem_resultado", "resposta": None}
    passos = {e.get("id_mensagem") for e in eventos if e["tipo"] in ("texto", "pensamento", "chamada")}
    return {
        "ferramentas": [c["ferramenta"] for c in chamadas],
        "chamadas": len(chamadas),
        "erros_ferramenta": sum(1 for r in resultados.values() if r["erro"]),
        "sem_resultado": sum(1 for c in chamadas if c["id"] not in resultados),
        "passos": len(passos),
        "subtipo": fim["subtipo"],
        "turnos": int(fim.get("turnos") or 0),
        "custo_usd": float(fim.get("custo_usd") or 0.0),
        **{k: int(fim.get(k) or 0) for k in ("tokens_entrada", "tokens_saida", "cache_leitura", "cache_gravacao")},
        "resposta": fim.get("resposta"),
    }


def gravar_execucao(con, id_execucao: str, pergunta: str, eventos: list[dict], segundos: float, modelo: str = "haiku") -> None:
    """Grava a execução em lab.a41_execucoes (1 linha) e os eventos em lab.a41_trace (1 linha por evento).

    Cria o schema lab e as tabelas se não existirem (colunas abaixo). Rodar de novo com o mesmo
    id_execucao SUBSTITUI as linhas antigas desse id (apague antes de inserir): o lab é idempotente.

    lab.a41_execucoes(id_execucao VARCHAR, pergunta VARCHAR, subtipo VARCHAR, turnos INTEGER, chamadas INTEGER,
        ferramentas VARCHAR (nomes separados por vírgula), erros_ferramenta INTEGER, sem_resultado INTEGER,
        tokens_entrada INTEGER, tokens_saida INTEGER, cache_leitura INTEGER, cache_gravacao INTEGER,
        custo_usd DOUBLE, custo_estimado_usd DOUBLE, segundos DOUBLE, resposta VARCHAR)
    lab.a41_trace(id_execucao VARCHAR, ordem INTEGER (0, 1, 2...), tipo VARCHAR, ferramenta VARCHAR (ou NULL),
        erro BOOLEAN (ou NULL), dados VARCHAR (o evento inteiro em JSON, ensure_ascii=False))
    """
    r = resumir(eventos)
    con.execute("CREATE SCHEMA IF NOT EXISTS lab")
    con.execute("""CREATE TABLE IF NOT EXISTS lab.a41_execucoes (
        id_execucao VARCHAR, pergunta VARCHAR, subtipo VARCHAR, turnos INTEGER, chamadas INTEGER, ferramentas VARCHAR,
        erros_ferramenta INTEGER, sem_resultado INTEGER, tokens_entrada INTEGER, tokens_saida INTEGER,
        cache_leitura INTEGER, cache_gravacao INTEGER, custo_usd DOUBLE, custo_estimado_usd DOUBLE,
        segundos DOUBLE, resposta VARCHAR)""")
    con.execute("""CREATE TABLE IF NOT EXISTS lab.a41_trace (
        id_execucao VARCHAR, ordem INTEGER, tipo VARCHAR, ferramenta VARCHAR, erro BOOLEAN, dados VARCHAR)""")
    con.execute("DELETE FROM lab.a41_execucoes WHERE id_execucao = ?", [id_execucao])
    con.execute("DELETE FROM lab.a41_trace WHERE id_execucao = ?", [id_execucao])
    con.execute("INSERT INTO lab.a41_execucoes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        id_execucao, pergunta, r["subtipo"], r["turnos"], r["chamadas"], ",".join(r["ferramentas"]),
        r["erros_ferramenta"], r["sem_resultado"], r["tokens_entrada"], r["tokens_saida"], r["cache_leitura"],
        r["cache_gravacao"], r["custo_usd"], custo_estimado(r, modelo), round(segundos, 2), r["resposta"]])
    con.executemany("INSERT INTO lab.a41_trace VALUES (?,?,?,?,?,?)", [
        (id_execucao, i, e["tipo"], e.get("ferramenta"), e.get("erro"), json.dumps(e, ensure_ascii=False, default=str))
        for i, e in enumerate(eventos)])
