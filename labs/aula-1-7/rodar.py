"""Aula 1.7, missão 3: roda as três versões de prompt no Haiku, nos conjuntos dev e teste.

Para cada versão (prompts/v1.txt, v2.txt e v3.txt), cada conjunto (dev e teste, 12 mensagens cada) e cada
repetição (2), faz UMA chamada com as 12 mensagens juntas: 3 × 2 × 2 = 12 chamadas pela sua assinatura.
Grava a resposta bruta, a impressão digital do prompt e os tokens em lab.prompt_respostas.

A tabela é recriada a cada execução. Se você mudar um prompt, rode de novo: os testes conferem se as
respostas gravadas vieram da versão atual de cada arquivo.

Rodar a partir da pasta labs:
    uv run aula-1-7/rodar.py
"""
import asyncio
import sys
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, query

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from mensagens import dividir_prompt, do_conjunto, impressao, montar_lote  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
PROMPTS = AQUI / "prompts"
VERSOES = ["v1", "v2", "v3"]
CONJUNTOS = ["dev", "teste"]
REPETICOES = 2
ESFORCO = "medium"  # constante em todas as versões: só o prompt muda entre elas
SISTEMA_PADRAO = "Você é um assistente."  # usado quando o arquivo não tem a seção "### sistema"


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


def _opcoes(sistema: str):
    try:
        return ClaudeAgentOptions(model="haiku", max_turns=1, system_prompt=sistema, effort=ESFORCO, tools=[], **ISOLAMENTO)
    except TypeError:  # versão do SDK sem o campo effort
        return ClaudeAgentOptions(model="haiku", max_turns=1, system_prompt=sistema, tools=[], **ISOLAMENTO)


async def chamar(sistema: str, usuario: str) -> dict:
    partes, fim = [], None
    async for msg in query(prompt=usuario, options=_opcoes(sistema)):
        if isinstance(msg, AssistantMessage):
            partes += [b.text for b in msg.content if hasattr(b, "text")]
        elif isinstance(msg, ResultMessage):
            fim = msg
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    return {
        "resposta": "".join(partes).strip() or (getattr(fim, "result", "") or ""),
        "input_tokens": int(uso.get("input_tokens") or 0),
        "output_tokens": int(uso.get("output_tokens") or 0),
        "cache_creation_input_tokens": int(uso.get("cache_creation_input_tokens") or 0),
        "cache_read_input_tokens": int(uso.get("cache_read_input_tokens") or 0),
        "duracao_api_ms": int(getattr(fim, "duration_api_ms", 0) or 0),
        "erro": bool(getattr(fim, "is_error", False)) or fim is None,
    }


COLUNAS = ["versao", "conjunto", "repeticao", "prompt_sha", "resposta", "input_tokens", "output_tokens",
           "cache_creation_input_tokens", "cache_read_input_tokens", "duracao_api_ms", "erro", "em"]


async def main():
    linhas = []
    for versao in VERSOES:
        arquivo = PROMPTS / f"{versao}.txt"
        if not arquivo.exists():
            print(f"FALTA {arquivo}: escreva o prompt (missão 2 do LAB.md). Pulando {versao}.")
            continue
        texto = arquivo.read_text(encoding="utf-8")
        sistema, usuario = dividir_prompt(texto)
        if usuario.count("{mensagens}") != 1:
            print(f"{arquivo.name} precisa ter o marcador {{mensagens}} exatamente uma vez. Pulando {versao}.")
            continue
        for conjunto in CONJUNTOS:
            lote = montar_lote(do_conjunto(conjunto))
            for rep in range(1, REPETICOES + 1):
                print(f"{versao} · {conjunto} · repetição {rep} ...", flush=True)
                try:
                    r = await chamar(sistema or SISTEMA_PADRAO, usuario.replace("{mensagens}", lote))
                except Exception as e:  # registra a falha e segue
                    print(f"      ERRO: {e!r}")
                    r = {"resposta": f"ERRO: {e!r}", "input_tokens": 0, "output_tokens": 0,
                         "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0,
                         "duracao_api_ms": 0, "erro": True}
                r.update(versao=versao, conjunto=conjunto, repeticao=rep, prompt_sha=impressao(texto),
                         em=datetime.now().isoformat(timespec="seconds"))
                linhas.append(tuple(r[c] for c in COLUNAS))
                print(f"      saída {r['output_tokens']} tokens · {r['duracao_api_ms']} ms · "
                      f"começa com {r['resposta'][:50]!r}")

    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.prompt_respostas (
            versao VARCHAR, conjunto VARCHAR, repeticao INTEGER, prompt_sha VARCHAR, resposta VARCHAR,
            input_tokens INTEGER, output_tokens INTEGER, cache_creation_input_tokens INTEGER,
            cache_read_input_tokens INTEGER, duracao_api_ms INTEGER, erro BOOLEAN, em VARCHAR)""")
        if linhas:
            con.executemany(f"INSERT INTO lab.prompt_respostas VALUES ({', '.join('?' * len(COLUNAS))})", linhas)
    finally:
        con.close()
    print(f"\n{len(linhas)} chamadas gravadas em lab.prompt_respostas. Próximo passo: missão 4 (avaliar.py).")


if __name__ == "__main__":
    asyncio.run(main())
