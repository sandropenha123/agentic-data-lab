"""Aula 2.2, missão 5: roda as SUAS cinco funções de padrões com o Haiku de verdade e mede cada uma.

O que este script faz (no máximo 25 chamadas ao Haiku, pela sua assinatura):
- encadeamento: 1 ocorrência em 3 etapas (extrair, gravidade, mensagem), com gates;
- roteamento: 3 ocorrências, cada uma com 1 chamada de classificação e 1 da rota (6 chamadas);
- paralelização: as 5 ocorrências resumidas ao mesmo tempo, no máximo 3 simultâneas (5 chamadas);
- votação: a urgência de 1 ocorrência perguntada 3 vezes (3 chamadas);
- avaliador-otimizador: um resumo executivo com até 3 iterações (de 2 a 6 chamadas).
Cada chamada vai para lab.padroes_chamadas (tokens, custo, início e fim) e cada padrão para
lab.padroes_execucoes (chamadas, tempo total, soma dos tempos das chamadas, tokens e custo).

Rodar a partir da pasta labs (depois de implementar o padroes.py):
    uv run aula-2-2/rodar_real.py
"""
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import dados_aurora as D  # noqa: E402
import padroes as P  # noqa: E402  (os SEUS padrões)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
MAX_CHAMADAS = 25
SISTEMA = "Você responde em português, de forma curta e exatamente no formato pedido, sem comentários extras."

CHAMADAS: list[dict] = []                       # uma linha por chamada ao modelo
_estado = {"padrao": None, "n": 0, "t0": time.perf_counter()}


async def llm(prompt: str) -> str:
    """O LLM real, injetado nos padrões: uma chamada ao Haiku, sem ferramentas, medida e registrada."""
    _estado["n"] += 1
    ordem = _estado["n"]
    if ordem > MAX_CHAMADAS:
        raise RuntimeError(f"limite de {MAX_CHAMADAS} chamadas do lab atingido")
    opcoes = ClaudeAgentOptions(
        model="haiku", system_prompt=SISTEMA, max_turns=1,
        tools=[],                                # texto puro: nenhuma ferramenta integrada
        setting_sources=[],                      # não carrega CLAUDE.md nem configurações da pasta do curso
        strict_mcp_config=True,                  # sem conectores MCP do claude.ai
        env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
    )
    inicio = time.perf_counter()
    fim, erro = None, None
    try:
        async for msg in query(prompt=prompt, options=opcoes):
            if isinstance(msg, ResultMessage):
                fim = msg
    except Exception as e:                       # query() levanta depois de um resultado de erro
        erro = f"{type(e).__name__}: {e}"
    final = time.perf_counter()
    texto = (getattr(fim, "result", None) or "") if fim else ""
    if fim is None and erro is None:
        erro = "sem resultado"
    if fim is not None and getattr(fim, "is_error", False) and erro is None:
        erro = f"{fim.subtype}"
    uso = (getattr(fim, "usage", None) or {}) if fim else {}
    CHAMADAS.append({
        "padrao": _estado["padrao"], "ordem": ordem, "etapa": prompt.strip().splitlines()[0][:60],
        "prompt_chars": len(prompt), "saida_chars": len(texto),
        "tokens_entrada": int(uso.get("input_tokens") or 0),
        "tokens_cache_gravados": int(uso.get("cache_creation_input_tokens") or 0),
        "tokens_cache_lidos": int(uso.get("cache_read_input_tokens") or 0),
        "tokens_saida": int(uso.get("output_tokens") or 0),
        "custo_usd": float(getattr(fim, "total_cost_usd", 0) or 0) if fim else 0.0,
        "inicio_s": round(inicio - _estado["t0"], 3), "fim_s": round(final - _estado["t0"], 3), "erro": erro,
    })
    if erro:
        raise RuntimeError(erro)
    return texto


async def executar(padrao: str, fabrica) -> dict:
    """Roda um padrão (fabrica é uma função sem argumentos que devolve a corrotina) e mede o tempo total."""
    _estado["padrao"] = padrao
    inicio = time.perf_counter()
    try:
        resultado = await fabrica()
        detalhe = resultado
    except Exception as e:
        detalhe = {"falhou": f"{type(e).__name__}: {e}"}
    total = time.perf_counter() - inicio
    minhas = [c for c in CHAMADAS if c["padrao"] == padrao]
    print(f"== {padrao}: {len(minhas)} chamadas em {total:.1f} s "
          f"(soma dos tempos das chamadas: {sum(c['fim_s'] - c['inicio_s'] for c in minhas):.1f} s)")
    return {"padrao": padrao, "chamadas": len(minhas), "tempo_total_s": round(total, 3),
            "soma_chamadas_s": round(sum(c["fim_s"] - c["inicio_s"] for c in minhas), 3),
            "tokens_entrada": sum(c["tokens_entrada"] + c["tokens_cache_gravados"] + c["tokens_cache_lidos"]
                                  for c in minhas),
            "tokens_saida": sum(c["tokens_saida"] for c in minhas),
            "custo_usd": round(sum(c["custo_usd"] for c in minhas), 6),
            "detalhe": json.dumps(detalhe, ensure_ascii=False, default=str)[:3000]}


async def rotear_varias(entradas: list[str]) -> list[dict]:
    return [await P.rotear(e, D.ROTAS, llm, rota_padrao="outros") for e in entradas]


async def main():
    ocorr = {o["id"]: o["texto"] for o in D.OCORRENCIAS}
    execucoes = []
    execucoes.append(await executar("encadeamento", lambda: P.encadear(ocorr["O1"], D.ETAPAS_CADEIA, llm)))
    execucoes.append(await executar("roteamento", lambda: rotear_varias([ocorr["O2"], ocorr["O3"], ocorr["O4"]])))
    execucoes.append(await executar("paralelizacao", lambda: P.paralelizar(
        [o["texto"] for o in D.OCORRENCIAS], llm, limite=3, modelo=D.PROMPT_RESUMIR)))
    execucoes.append(await executar("votacao", lambda: P.votar(
        D.PROMPT_URGENCIA.replace("{entrada}", ocorr["O5"]), llm, n=3)))
    execucoes.append(await executar("avaliador_otimizador", lambda: P.avaliar_otimizar(
        D.TAREFA_RESUMO_EXECUTIVO, llm, max_iter=3, limiar=8)))

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.padroes_chamadas (
            padrao VARCHAR, ordem INTEGER, etapa VARCHAR, prompt_chars INTEGER, saida_chars INTEGER,
            tokens_entrada INTEGER, tokens_cache_gravados INTEGER, tokens_cache_lidos INTEGER, tokens_saida INTEGER,
            custo_usd DOUBLE, inicio_s DOUBLE, fim_s DOUBLE, erro VARCHAR, em VARCHAR)""")
        con.executemany("INSERT INTO lab.padroes_chamadas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [tuple(c.values()) + (agora,) for c in sorted(CHAMADAS, key=lambda c: c["ordem"])])
        con.execute("""CREATE OR REPLACE TABLE lab.padroes_execucoes (
            padrao VARCHAR, chamadas INTEGER, tempo_total_s DOUBLE, soma_chamadas_s DOUBLE,
            tokens_entrada INTEGER, tokens_saida INTEGER, custo_usd DOUBLE, detalhe VARCHAR, em VARCHAR)""")
        con.executemany("INSERT INTO lab.padroes_execucoes VALUES (?,?,?,?,?,?,?,?,?)",
                        [tuple(e.values()) + (agora,) for e in execucoes])
    finally:
        con.close()
    erros = [c for c in CHAMADAS if c["erro"]]
    print(f"\n{len(CHAMADAS)} chamadas gravadas em lab.padroes_chamadas ({len(erros)} com erro) "
          f"e {len(execucoes)} padrões em lab.padroes_execucoes.")
    if erros:
        print("Há chamadas com erro: confira o login do Claude Code e rode de novo.")


if __name__ == "__main__":
    asyncio.run(main())
