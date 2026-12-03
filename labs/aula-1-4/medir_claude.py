"""Aula 1.4, missão 5: mede a variação das respostas e a latência do Claude.

Faz 10 chamadas curtas ao Haiku pelo Agent SDK (dentro da sua assinatura), com streaming
de mensagens parciais para medir o tempo até o primeiro token de texto (TTFT):
- variacao (6x): o mesmo pedido criativo, repetido, para ver quanto a resposta muda;
- classificacao (2x): uma tarefa fechada, com resposta curta e única esperada;
- longa (2x): um parágrafo de ~150 palavras, para medir tokens por segundo.

Grava em dados/curso.duckdb, tabela lab.amostragem_claude (recriada a cada execução).

Rodar a partir da pasta labs:
    uv run aula-1-4/medir_claude.py
"""
import asyncio
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, query

try:
    from claude_agent_sdk.types import StreamEvent
except ImportError:  # SDK antigo
    StreamEvent = None

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

AQUI = Path(__file__).resolve().parent
BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
SISTEMA = "Você é um assistente conciso. Responda em português do Brasil."

PEDIDOS = [
    ("variacao", "Invente um nome para uma cafeteria fictícia em Fortaleza. Responda só com o nome, sem explicação."),
    ("classificacao", "Classifique o sentimento desta avaliação de cliente: 'A entrega atrasou dois dias e ninguém "
                      "respondeu meus e-mails.' Responda só com uma palavra: positivo, neutro ou negativo."),
    ("longa", "Escreva um parágrafo de cerca de 150 palavras explicando para um gerente de loja por que conferir "
              "os dados de vendas antes de publicar um relatório evita decisões erradas."),
]
REPETICOES = {"variacao": 6, "classificacao": 2, "longa": 2}


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


def _opcoes():
    base = dict(model="haiku", max_turns=1, system_prompt=SISTEMA, tools=[], **ISOLAMENTO)
    for extra in (dict(include_partial_messages=True, effort="low"), dict(include_partial_messages=True), {}):
        try:
            return ClaudeAgentOptions(**base, **extra), extra
        except TypeError:
            continue
    raise RuntimeError("Não consegui criar ClaudeAgentOptions.")


async def medir(prompt: str):
    """Uma chamada. Devolve resposta, tokens de saída, ttft_ms, total_ms, duração da API e erro."""
    opcoes, _ = _opcoes()
    partes, fim, ttft = [], None, None
    inicio = time.perf_counter()
    async for msg in query(prompt=prompt, options=opcoes):
        if StreamEvent is not None and isinstance(msg, StreamEvent):
            ev = msg.event or {}
            if ttft is None and ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                ttft = (time.perf_counter() - inicio) * 1000  # primeiro pedaço de TEXTO da resposta
        elif isinstance(msg, AssistantMessage):
            partes += [b.text for b in msg.content if hasattr(b, "text")]
        elif isinstance(msg, ResultMessage):
            fim = msg
    total = (time.perf_counter() - inicio) * 1000
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    resposta = " ".join(partes).strip() or (getattr(fim, "result", "") or "")
    return (resposta, int(uso.get("output_tokens") or 0), None if ttft is None else int(ttft), int(total),
            int(getattr(fim, "duration_api_ms", 0) or 0), bool(getattr(fim, "is_error", False)) or fim is None)


async def main():
    _, extra = _opcoes()
    print(f"opções extras usadas: {extra or 'nenhuma (SDK antigo: sem TTFT)'}")
    linhas, n, total_chamadas = [], 0, sum(REPETICOES.values())
    for grupo, prompt in PEDIDOS:
        for rodada in range(1, REPETICOES[grupo] + 1):
            n += 1
            print(f"[{n}/{total_chamadas}] {grupo} #{rodada} ...", flush=True)
            try:
                resp, tok, ttft, total, api, erro = await medir(prompt)
            except Exception as e:  # registra a falha e segue
                print(f"      ERRO: {e!r}")
                resp, tok, ttft, total, api, erro = "", 0, None, 0, 0, True
            linhas.append((grupo, rodada, prompt, resp, tok, ttft, total, api, erro, extra.get("effort", "padrão")))
            print(f"      ttft {ttft} ms · total {total} ms · {tok} tokens de saída · {resp[:60]!r}")

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.amostragem_claude (
            grupo VARCHAR, rodada INTEGER, prompt VARCHAR, resposta VARCHAR, tokens_saida INTEGER,
            ttft_ms INTEGER, total_ms INTEGER, duracao_api_ms INTEGER, erro BOOLEAN, esforco VARCHAR, em VARCHAR)""")
        con.executemany("INSERT INTO lab.amostragem_claude VALUES (?,?,?,?,?,?,?,?,?,?,?)", [l + (agora,) for l in linhas])
    finally:
        con.close()
    print(f"\n{len(linhas)} medições gravadas em lab.amostragem_claude. Próximo passo: uv run aula-1-4/resumo_claude.py")


if __name__ == "__main__":
    asyncio.run(main())
