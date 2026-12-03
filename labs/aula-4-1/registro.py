"""Aula 4.1, missão 3: o registro (trace) de cada execução do agente.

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
    raise NotImplementedError("Implemente eventos_da_mensagem()")


def custo_estimado(fim: dict, modelo: str = "haiku") -> float:
    """Custo em US$ de uma execução pelos tokens do evento "fim" e pela tabela PRECOS.

    custo = (entrada x pe + cache_gravacao x 1,25 x pe + cache_leitura x fl x pe + saida x ps) / 1.000.000
    com (pe, ps, fl) = PRECOS[modelo]: não escreva 0,1 fixo, o fator da leitura muda de modelo para modelo.
    Chaves ausentes em `fim` valem 0. Modelo fora de PRECOS -> ValueError.
    """
    raise NotImplementedError("Implemente custo_estimado()")


def resumir(eventos: list[dict]) -> dict:
    """Resumo de uma execução a partir da lista de eventos.

    Devolve {"ferramentas": [nomes das chamadas, na ordem], "chamadas": int, "erros_ferramenta": int
    (resultados com erro), "sem_resultado": int (chamadas cujo id não tem evento "resultado"),
    "passos": int (ids de mensagem distintos entre texto/pensamento/chamada), "subtipo", "turnos",
    "custo_usd", "tokens_entrada", "tokens_saida", "cache_leitura", "cache_gravacao", "resposta"}.
    Os campos do "fim" vêm do último evento "fim"; sem ele: subtipo "sem_resultado", números 0 e resposta None.
    """
    raise NotImplementedError("Implemente resumir()")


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
    raise NotImplementedError("Implemente gravar_execucao()")
