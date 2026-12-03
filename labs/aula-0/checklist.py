"""Aula 0: checklist do ambiente.

Testa cada peça do ambiente do curso, imprime o resultado e o salva em dados/checklist_aula0.json
(o desafio do lab lê esse arquivo). Não corrige nada: uma linha FALHA é informação, não erro seu.

Rodar a partir da pasta labs:
    uv run aula-0/checklist.py
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASTA_DADOS = Path(__file__).resolve().parents[2] / "dados"
BANCO = PASTA_DADOS / "curso.duckdb"
resultados = []


def registrar(item, ok, detalhe=""):
    detalhe = " ".join(str(detalhe).split())[:160]
    resultados.append({"item": item, "ok": bool(ok), "detalhe": detalhe})
    print(f"{'OK   ' if ok else 'FALHA'} | {item} | {detalhe}")


def comando(*args, timeout=30):
    """Roda um comando e devolve (ok, saída). Não levanta exceção."""
    exe = shutil.which(args[0])
    if not exe:
        return False, "não encontrado no PATH"
    try:
        r = subprocess.run([exe, *args[1:]], capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        saida = (r.stdout or r.stderr).strip()
        return r.returncode == 0, saida
    except Exception as e:
        return False, repr(e)


def checar_ferramentas():
    v = sys.version_info
    registrar("Python 3.10 ou superior", v >= (3, 10), f"{v.major}.{v.minor}.{v.micro}")
    for nome, args in [("uv", ["uv", "--version"]), ("git", ["git", "--version"]), ("Claude Code", ["claude", "--version"])]:
        ok, saida = comando(*args)
        registrar(nome, ok, saida.splitlines()[0] if saida else "")


def checar_credenciais():
    # Uma chave de API passa na frente da assinatura: o uso vira cobrança na API.
    chaves = [n for n in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN") if os.environ.get(n)]
    registrar("Sem chave de API no ambiente", not chaves, "definida: " + ", ".join(chaves) if chaves else "nenhuma chave definida")
    ok, saida = comando("claude", "auth", "status", "--text")
    if not ok and "não encontrado" not in saida:
        ok, saida = comando("claude", "auth", "status")
    # Não imprimimos e-mail: só o essencial do status.
    linhas = [l for l in saida.splitlines() if l.strip() and "@" not in l]
    registrar("Login do Claude Code", ok, " / ".join(linhas[:3]) or saida[:120])


def checar_duckdb():
    try:
        import duckdb
        PASTA_DADOS.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(str(BANCO))
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("CREATE OR REPLACE TABLE lab.teste AS SELECT 42 AS resposta, current_date AS dia")
        valor = con.execute("SELECT resposta FROM lab.teste").fetchone()[0]
        con.close()
        registrar("DuckDB e banco do curso", valor == 42, f"duckdb {duckdb.__version__} · {BANCO}")
    except Exception as e:
        registrar("DuckDB e banco do curso", False, repr(e))


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


async def checar_agent_sdk():
    try:
        from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, query
    except Exception as e:
        registrar("Agent SDK instalado", False, repr(e))
        return
    registrar("Agent SDK instalado", True, "claude_agent_sdk importado")
    texto, fim = [], None
    try:
        opcoes = ClaudeAgentOptions(max_turns=1, system_prompt="Responda em português, numa palavra.",
                                    tools=[], **ISOLAMENTO)
        async for msg in query(prompt="Responda apenas: OK", options=opcoes):
            if isinstance(msg, AssistantMessage):
                texto += [b.text for b in msg.content if hasattr(b, "text")]
            elif isinstance(msg, ResultMessage):
                fim = msg
        resposta = " ".join(texto).strip() or (getattr(fim, "result", "") or "")
        erro = bool(getattr(fim, "is_error", False))
        registrar("Agent SDK responde", bool(resposta) and not erro, f"resposta: {resposta[:40]} · turnos: {getattr(fim, 'num_turns', '?')}")
    except Exception as e:
        registrar("Agent SDK responde", False, repr(e))


def main():
    print("Checklist da Aula 0\n")
    checar_ferramentas()
    checar_credenciais()
    checar_duckdb()
    asyncio.run(checar_agent_sdk())
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    saida = PASTA_DADOS / "checklist_aula0.json"
    saida.write_text(json.dumps({"em": datetime.now().isoformat(timespec="seconds"), "itens": resultados}, ensure_ascii=False, indent=2), encoding="utf-8")
    falhas = [r["item"] for r in resultados if not r["ok"]]
    print(f"\n{len(resultados) - len(falhas)} de {len(resultados)} itens OK. Resultado salvo em {saida}")
    if falhas:
        print("Itens com FALHA: " + "; ".join(falhas) + ". Veja o texto da aula ou pergunte ao professor.")
    print("Próximo passo: o desafio do lab (labs/aula-0/LAB.md).")


if __name__ == "__main__":
    main()
