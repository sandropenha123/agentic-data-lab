"""Aula 1.8, missão 3: extrai os 8 pedidos com o Haiku, valida com o SEU esquema.py e tenta de novo com os erros.

Para cada documento:
1. monta o prompt com o SEU montar_contexto (contexto.py), dentro do ORCAMENTO de pedidos.py;
2. chama o Haiku pelo Agent SDK (dentro da sua assinatura);
3. lê o JSON da resposta e confere com o SEU validar (esquema.py) e com as regras de negócio;
4. se houver erro, faz no máximo 1 nova tentativa, mandando a resposta anterior e a lista de erros.

São no máximo 16 chamadas (8 documentos x 2 tentativas). Grava uma linha por tentativa em
dados/curso.duckdb, tabela lab.extracoes (recriada a cada execução).

Rodar a partir da pasta labs:
    uv run aula-1-8/extrair.py --simular       # só monta os contextos, sem chamar o Claude
    uv run aula-1-8/extrair.py --mostrar p05   # imprime o prompt completo de um documento
    uv run aula-1-8/extrair.py                 # as chamadas de verdade
"""
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from contexto import estimar_tokens, montar_contexto  # noqa: E402  (o seu montador)
from esquema import validar  # noqa: E402  (o seu validador)
from pedidos import (DOCUMENTOS, ESQUEMA_PEDIDO, EXEMPLO, EXEMPLO_CURTO, INSTRUCOES,  # noqa: E402
                     MAX_TENTATIVAS, ORCAMENTO, regras_de_negocio)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
SISTEMA = "Você é um extrator de dados cuidadoso. Responda somente com o objeto JSON pedido."


def itens_do_contexto(doc: dict, anterior: tuple[str, list[str]] | None = None) -> list[dict]:
    """As peças do prompt, na ordem em que aparecem: instruções no topo, documento e correção no fim."""
    itens = [
        {"id": "instrucoes", "texto": INSTRUCOES, "prioridade": 1, "obrigatorio": True},
        {"id": "exemplo", "texto": EXEMPLO, "resumo": EXEMPLO_CURTO, "prioridade": 2},
    ]
    if doc["historico"]:
        itens.append({"id": "historico", "texto": doc["historico"], "prioridade": 3})
    itens.append({"id": "documento", "texto": doc["texto"], "prioridade": 1, "obrigatorio": True})
    if anterior is not None:
        resposta, erros = anterior
        itens.append({"id": "correcao", "prioridade": 1, "obrigatorio": True, "texto": (
            "Sua resposta anterior não passou na validação.\n"
            f"Resposta anterior:\n{resposta.strip()[:1500]}\n"
            "Erros encontrados:\n" + "\n".join(f"- {e}" for e in erros) + "\n"
            "Corrija só o que for erro de extração e devolva o JSON completo. Se o próprio documento for "
            "inconsistente (por exemplo, um total que não bate com os itens), mantenha os valores do documento.")})
    return itens


def montar_prompt(doc: dict, anterior=None) -> tuple[str, list[dict], int]:
    """Monta o prompt com o SEU montador. Cada bloco vai numa tag XML com o id do item."""
    itens = itens_do_contexto(doc, anterior)
    # as tags também custam tokens: reservamos esse espaço antes de chamar o montador
    reserva = sum(estimar_tokens(f"<{it['id']}>\n\n</{it['id']}>\n\n") for it in itens)
    blocos, relatorio = montar_contexto(itens, ORCAMENTO - reserva, estimar_tokens)
    prompt = "\n\n".join(f"<{i}>\n{texto}\n</{i}>" for i, texto in blocos)
    return prompt, relatorio, estimar_tokens(prompt)


def extrair_json(texto: str):
    """Lê o objeto JSON de uma resposta, tolerando cercas de código. Devolve (obj, erro)."""
    t = (texto or "").strip()
    inicio, fim = t.find("{"), t.rfind("}")
    if inicio < 0 or fim < inicio:
        return None, "$: a resposta não contém um objeto JSON"
    try:
        return json.loads(t[inicio:fim + 1]), None
    except json.JSONDecodeError as e:
        return None, f"$: a resposta não é um JSON válido ({e.msg}, posição {e.pos})"


def conferir(resposta: str) -> list[str]:
    """Erros da resposta: JSON inválido, violações do esquema (o SEU validar) e regras de negócio."""
    obj, erro = extrair_json(resposta)
    if erro:
        return [erro]
    erros = validar(obj, ESQUEMA_PEDIDO)
    return erros if erros else regras_de_negocio(obj)


# Isola a chamada do seu Claude Code pessoal: sem CLAUDE.md, skills, memória automática
# nem conectores do claude.ai (resultados comparáveis e menos tokens do seu limite).
ISOLAMENTO = dict(setting_sources=[], strict_mcp_config=True, env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


async def chamar_claude(prompt: str) -> tuple[str, dict, int, bool]:
    """Uma chamada ao Haiku. Devolve (texto, usage, duração em ms, houve erro)."""
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query  # importado aqui: --simular não precisa

    opcoes = ClaudeAgentOptions(model="haiku", max_turns=1, system_prompt=SISTEMA, tools=[], **ISOLAMENTO)
    inicio, fim = time.perf_counter(), None
    async for msg in query(prompt=prompt, options=opcoes):
        if isinstance(msg, ResultMessage):
            fim = msg
    uso = getattr(fim, "usage", None) or {}
    if not isinstance(uso, dict):
        uso = dict(getattr(uso, "__dict__", {}) or {})
    duracao = int(getattr(fim, "duration_ms", 0) or (time.perf_counter() - inicio) * 1000)
    erro = fim is None or bool(getattr(fim, "is_error", False))
    return (getattr(fim, "result", "") or ""), uso, duracao, erro


def _acoes(relatorio):
    return ";".join(f"{r['id']}={r['acao']}" for r in relatorio)


def simular():
    print(f"orçamento: {ORCAMENTO} tokens estimados por prompt\n")
    print(f"{'doc':<5}{'tokens':>8}  decisões do montador")
    for doc in DOCUMENTOS:
        _, relatorio, tokens = montar_prompt(doc)
        print(f"{doc['id']:<5}{tokens:>8}  {_acoes(relatorio)}")
    # uma nova tentativa simulada: a correção (obrigatória) traz a resposta anterior e os erros
    anterior = ('{"numero_pedido": "PC-10232", "data": "03/03/2026", "cliente": {"razao_social": "Restaurante '
                'Sabor do Sertão ME", "cnpj": "23.456.789/0001-01", "uf": "CE"}, "itens": [{"sku": "AUR-1010", '
                '"descricao": "Copo descartável 200 ml", "quantidade": 6, "preco_unitario": 189.0}, {"sku": '
                '"AUR-1020", "descricao": "Guardanapo", "quantidade": 12, "preco_unitario": 64.0}], "frete": 120.0, '
                '"valor_total": "2.022,00", "pagamento": "boleto"}',
                ["$.data: '03/03/2026' não segue o padrão ^\\d{4}-\\d{2}-\\d{2}$",
                 "$.valor_total: esperado number, veio string ('2.022,00')"])
    _, relatorio, tokens = montar_prompt(DOCUMENTOS[1], anterior)
    print(f"\nnova tentativa simulada de p02 (com a correção): {tokens} tokens  {_acoes(relatorio)}")


async def main():
    linhas, chamadas = [], 0
    for doc in DOCUMENTOS:
        anterior = None
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            prompt, relatorio, tokens = montar_prompt(doc, anterior)
            chamadas += 1
            print(f"[{chamadas:>2}] {doc['id']} tentativa {tentativa} ({tokens} tokens estimados) ...", flush=True)
            try:
                resposta, uso, duracao, erro = await chamar_claude(prompt)
            except Exception as e:  # registra a falha e segue para o próximo documento
                print(f"      ERRO: {e!r}")
                linhas.append((doc["id"], tentativa, tokens, _acoes(relatorio), "", False, repr(e), 1, 0, 0, 0, True))
                break
            erros = ["$: a chamada terminou com erro"] if erro else conferir(resposta)
            entrada = sum(int(uso.get(k) or 0) for k in
                          ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            linhas.append((doc["id"], tentativa, tokens, _acoes(relatorio), resposta, not erros, "\n".join(erros),
                           len(erros), entrada, int(uso.get("output_tokens") or 0), duracao, erro))
            print("      válido" if not erros else f"      {len(erros)} erro(s): {erros[0][:90]}")
            if not erros or erro:
                break
            anterior = (resposta, erros)

    agora = datetime.now().isoformat(timespec="seconds")
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.extracoes (
            doc_id VARCHAR, tentativa INTEGER, tokens_estimados INTEGER, acoes VARCHAR, resposta VARCHAR,
            valido BOOLEAN, erros VARCHAR, n_erros INTEGER, tokens_entrada INTEGER, tokens_saida INTEGER,
            duracao_ms INTEGER, erro BOOLEAN, em VARCHAR)""")
        con.executemany("INSERT INTO lab.extracoes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", [l + (agora,) for l in linhas])
    finally:
        con.close()
    finais = {}
    for l in linhas:
        finais[l[0]] = l[5]
    print(f"\n{chamadas} chamadas, {sum(finais.values())}/{len(DOCUMENTOS)} pedidos válidos no final. "
          "Tudo em lab.extracoes. Próximo passo: missão 4 do LAB.md (resumo_extracoes.py).")


if __name__ == "__main__":
    if "--simular" in sys.argv:
        simular()
    elif "--mostrar" in sys.argv:
        alvo = sys.argv[sys.argv.index("--mostrar") + 1] if len(sys.argv) > sys.argv.index("--mostrar") + 1 else "p05"
        doc = next(d for d in DOCUMENTOS if d["id"] == alvo)
        prompt, relatorio, tokens = montar_prompt(doc)
        print(prompt)
        print(f"\n--- {tokens} tokens estimados · {_acoes(relatorio)}")
    else:
        asyncio.run(main())
