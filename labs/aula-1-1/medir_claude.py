"""Aula 1.1, missão 3: mede quantos tokens o Claude gasta em seis tipos de texto.

Faz 7 chamadas curtas ao Haiku pelo Agent SDK (dentro da sua assinatura):
- base: só "Responda apenas: OK", para medir a sobrecarga fixa (instruções, ferramentas, marcadores);
- seis textos: o mesmo pedido seguido do texto. Tokens do texto = entrada da chamada - entrada da base.

Grava em dados/curso.duckdb, tabela lab.tokens_claude (recriada a cada execução).

Rodar a partir da pasta labs:
    uv run aula-1-1/medir_claude.py
"""
import asyncio
import sys
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from textos import TEXTOS  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
PEDIDO = "Responda apenas: OK"
SISTEMA = "Você é um assistente conciso."


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


async def tokens_de_entrada(prompt: str) -> tuple[int, bool]:
    """Uma chamada ao Haiku. Devolve (tokens de entrada, houve erro)."""
    opcoes = ClaudeAgentOptions(model="haiku", max_turns=1, system_prompt=SISTEMA, **ISOLAMENTO)
    fim = None
    async for msg in query(prompt=prompt, options=opcoes):
        if isinstance(msg, ResultMessage):
            fim = msg
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    # tudo o que o modelo leu: tokens novos + gravados no cache + lidos do cache
    entrada = sum(int(uso.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return entrada, bool(getattr(fim, "is_error", False)) or fim is None


async def main():
    linhas = []
    print("[1/7] base ...", flush=True)
    base, erro_base = await tokens_de_entrada(PEDIDO)
    linhas.append(("base", "", 0, 0, base, 0, erro_base))
    print(f"      entrada {base} tokens (sobrecarga fixa)")
    for i, (variante, texto) in enumerate(TEXTOS.items(), 2):
        print(f"[{i}/7] {variante} ...", flush=True)
        try:
            entrada, erro = await tokens_de_entrada(PEDIDO + "\n\n" + texto)
        except Exception as e:  # registra a falha e segue
            print(f"      ERRO: {e!r}")
            entrada, erro = 0, True
        conteudo = entrada - base if entrada and base else 0
        linhas.append((variante, texto, len(texto.split()), len(texto), entrada, conteudo, erro))
        print(f"      entrada {entrada} tokens · texto {conteudo} tokens · {len(texto.split())} palavras")

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.tokens_claude (
            variante VARCHAR, texto VARCHAR, palavras INTEGER, caracteres INTEGER,
            tokens_entrada INTEGER, tokens_conteudo INTEGER, erro BOOLEAN, em VARCHAR)""")
        con.executemany("INSERT INTO lab.tokens_claude VALUES (?,?,?,?,?,?,?,?)", [l + (agora,) for l in linhas])
    finally:
        con.close()
    print("\n7 medições gravadas em lab.tokens_claude. Próximo passo: missão 4 do LAB.md (comparar.py).")


if __name__ == "__main__":
    asyncio.run(main())
