"""Testes automáticos do lab da Aula 4.1 (Seu primeiro agente com o Agent SDK).

Nenhum teste chama o modelo: as ferramentas e o registro são testados com dados e mensagens
montadas à mão; o agente real é conferido pelo trace que o rodar_lab.py gravou no banco.

Rodar a partir da pasta labs:
    uv run pytest aula-4-1                    # tudo
    uv run pytest aula-4-1 -k ferramentas     # missão 2
    uv run pytest aula-4-1 -k registro        # missão 3
    uv run pytest aula-4-1 -k agente          # missão 4
    uv run pytest aula-4-1 -k log             # missão 5 (depois do rodar_lab.py)
"""
import asyncio
import json
import re
import sys
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import ferramentas as f  # noqa: E402
import registro  # noqa: E402
from claude_agent_sdk import (AssistantMessage, ResultMessage, SystemMessage, TextBlock, ThinkingBlock,  # noqa: E402
                              ToolResultBlock, ToolUseBlock, UserMessage)

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"


def _tem_tabelas(con, nomes):
    achadas = {t for (t,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()}
    return set(nomes) <= achadas


@pytest.fixture(scope="module")
def con():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode: uv run aula-4-1/gerar_mercado.py"
    c = duckdb.connect(str(BANCO), read_only=True)
    if not _tem_tabelas(c, ["a41_vendas", "a41_mercado", "a41_precos", "a41_produtos"]):
        c.close()
        pytest.fail("Faltam as tabelas lab.a41_*. Rode: uv run aula-4-1/gerar_mercado.py")
    yield c
    c.close()


def _dados(resultado_executar):
    return json.loads(resultado_executar["content"][0]["text"])


# ---------- missão 2: ferramentas ----------

def test_ferramentas_participacao_bate_com_sql(con):
    r = f.participacao_mercado(con, {"categoria": "suco", "regiao": "Nordeste"})
    esperado = con.execute("""
        SELECT strftime(m.mes, '%Y-%m'), sum(v.unidades), any_value(m.unidades_mercado)
        FROM lab.a41_mercado m JOIN lab.a41_vendas v ON v.mes = m.mes AND v.regiao = m.regiao
        JOIN lab.a41_produtos p ON p.id_produto = v.id_produto AND p.categoria = m.categoria
        WHERE m.regiao = 'Nordeste' AND m.categoria = 'suco' GROUP BY 1 ORDER BY 1""").fetchall()
    assert len(r["linhas"]) == 12, "Sem inicio/fim, a ferramenta deve cobrir os 12 meses (2025-07 a 2026-06)."
    for linha, (mes, nossas, mercado) in zip(r["linhas"], esperado):
        assert linha["chave"] == mes, "Por mês, a chave deve ser 'AAAA-MM', em ordem crescente."
        assert linha["unidades_vale_verde"] == nossas and linha["unidades_mercado"] == mercado
        assert linha["participacao_pct"] == round(100 * nossas / mercado, 1), (
            "participacao_pct = 100 x nossas / mercado, com 1 casa decimal.")


def test_ferramentas_participacao_soma_mercado_uma_vez_so(con):
    # Erro comum: juntar vendas por produto com o mercado e somar unidades_mercado uma vez por produto (x2).
    r = f.participacao_mercado(con, {"categoria": "agua", "agrupar_por": "regiao", "inicio": "2026-03", "fim": "2026-06"})
    assert [l["chave"] for l in r["linhas"]] == sorted(f.REGIOES)
    mercado = con.execute("""SELECT sum(unidades_mercado) FROM lab.a41_mercado
        WHERE categoria = 'agua' AND regiao = 'Sul' AND mes BETWEEN DATE '2026-03-01' AND DATE '2026-06-01'""").fetchone()[0]
    sul = next(l for l in r["linhas"] if l["chave"] == "Sul")
    assert sul["unidades_mercado"] == mercado, (
        "unidades_mercado do Sul não bate com o banco. Agregue as vendas por mês e região ANTES de juntar com "
        "lab.a41_mercado; senão o mercado é somado uma vez por produto.")
    assert r["filtros"]["inicio"] == "2026-03" and r["filtros"]["regiao"] == "todas"


def test_ferramentas_comparar_precos(con):
    r = f.comparar_precos(con, {"categoria": "suco", "regiao": "Nordeste", "mes": "2026-03"})
    precos = dict(con.execute("""SELECT marca, preco_medio FROM lab.a41_precos
        WHERE categoria = 'suco' AND regiao = 'Nordeste' AND mes = DATE '2026-03-01'""").fetchall())
    nosso = precos["Vale Verde"]
    assert r["preco_vale_verde"] == nosso
    assert [l["preco_medio"] for l in r["linhas"]] == sorted(precos.values()), "Ordene as marcas pelo preço, do menor ao maior."
    tropik = next(l for l in r["linhas"] if l["marca"] == "Tropik")
    assert tropik["diferenca_pct"] == round(100 * (precos["Tropik"] - nosso) / nosso, 1), (
        "diferenca_pct = 100 x (preço da marca - nosso preço) / nosso preço, com 1 casa.")
    padrao = f.comparar_precos(con, {"categoria": "suco", "regiao": "Nordeste"})
    assert padrao["filtros"]["mes"] == "2026-06", "Sem 'mes', use o último mês dos dados (2026-06)."


def test_ferramentas_variacao_vendas(con):
    r = f.variacao_vendas(con, {"mes_base": "2026-02", "mes_comparacao": "2026-03", "agrupar_por": "categoria",
                                "regiao": "Nordeste"})
    esperado = dict((c, (b, x)) for c, b, x in con.execute("""
        SELECT p.categoria, sum(CASE WHEN v.mes = DATE '2026-02-01' THEN v.receita END),
               sum(CASE WHEN v.mes = DATE '2026-03-01' THEN v.receita END)
        FROM lab.a41_vendas v JOIN lab.a41_produtos p USING (id_produto)
        WHERE v.regiao = 'Nordeste' GROUP BY 1""").fetchall())
    assert [l["chave"] for l in r["linhas"]] == sorted(esperado)
    for l in r["linhas"]:
        b, x = esperado[l["chave"]]
        assert l["receita_base"] == pytest.approx(round(b, 2)) and l["receita_comparacao"] == pytest.approx(round(x, 2))
        assert l["variacao_pct"] == round(100 * (x - b) / b, 1)


@pytest.mark.parametrize("nome,args,trecho", [
    ("participacao_mercado", {"categoria": "refrigerante"}, "suco"),
    ("participacao_mercado", {"categoria": "suco", "inicio": "03/2026"}, "aaaa-mm"),
    ("participacao_mercado", {"categoria": "suco", "fim": "2027-12"}, "fora do periodo"),
    ("participacao_mercado", {"categoria": "suco", "inicio": "2026-05", "fim": "2026-02"}, "anterior"),
    ("participacao_mercado", {"categoria": "suco", "pais": "Brasil"}, "desconhecido"),
    ("comparar_precos", {"categoria": "suco"}, "obrigatorio"),
    ("variacao_vendas", {"mes_base": "2026-01", "mes_comparacao": "2026-02", "agrupar_por": "marca"}, "regiao"),
])
def test_ferramentas_validam_e_explicam(con, nome, args, trecho):
    funcao = getattr(f, nome)
    with pytest.raises(f.ErroFerramenta) as erro:
        funcao(con, args)
    msg = "".join(c for c in unicodedata.normalize("NFD", str(erro.value)) if unicodedata.category(c) != "Mn").lower()
    assert trecho in msg, f"A mensagem de erro deve ajudar o modelo a corrigir a chamada (esperava '{trecho}'): {erro.value}"


def test_ferramentas_aceitam_maiusculas_e_espacos(con):
    r = f.participacao_mercado(con, {"categoria": " SUCO ", "regiao": "nordeste", "inicio": "2026-01", "fim": "2026-02"})
    assert r["filtros"]["categoria"] == "suco" and r["filtros"]["regiao"] == "Nordeste" and len(r["linhas"]) == 2


def test_ferramentas_recusam_injecao_de_sql(con):
    with pytest.raises(f.ErroFerramenta):
        f.comparar_precos(con, {"categoria": "suco", "regiao": "Sul' OR '1'='1"})


def test_ferramentas_executar_no_formato_do_sdk(con):
    ok = f.executar(con, "comparar_precos", {"categoria": "cha", "regiao": "Sul", "mes": "2026-01"})
    assert ok["is_error"] is False and ok["content"][0]["type"] == "text"
    assert _dados(ok)["filtros"]["regiao"] == "Sul", "O texto do sucesso deve ser o JSON do resultado."
    ruim = f.executar(con, "participacao_mercado", {"categoria": "refrigerante"})
    assert ruim["is_error"] is True and ruim["content"][0]["text"].startswith("Erro:")
    inexistente = f.executar(con, "prever_vendas", {})
    assert inexistente["is_error"] is True and "participacao_mercado" in inexistente["content"][0]["text"]


def test_ferramentas_executar_nunca_levanta_excecao():
    class ConQuebrada:
        def execute(self, *a, **k):
            raise RuntimeError("banco fora do ar")
    r = f.executar(ConQuebrada(), "comparar_precos", {"categoria": "suco", "regiao": "Sul"})
    assert r["is_error"] is True, "Uma exceção inesperada deve virar resultado de erro, sem quebrar o loop do agente."
    assert "Erro interno" in r["content"][0]["text"] and "fora do ar" not in r["content"][0]["text"], (
        "Não exponha detalhes internos: devolva só 'Erro interno: <TipoDaExcecao>'.")


def test_ferramentas_limitar_corta_e_avisa():
    grande = {"linhas": [{"i": i} for i in range(40)], "filtros": {}}
    r = f.limitar(grande, 15)
    assert len(r["linhas"]) == 15 and r["truncado"] is True and r["total_linhas"] == 40 and "aviso" in r
    assert len(grande["linhas"]) == 40, "limitar não deve alterar o dict recebido."
    pequeno = {"linhas": [1, 2]}
    assert f.limitar(pequeno, 15) == {"linhas": [1, 2]}, "Sem corte, devolva o resultado sem campos novos."


# ---------- missão 3: registro (trace) ----------

def _mensagens_exemplo():
    return [
        SystemMessage(subtype="init", data={"model": "claude-haiku-5-5", "tools": ["mcp__mercado__catalogo", "mcp__mercado__comparar_precos"]}),
        AssistantMessage(content=[ThinkingBlock(thinking="preciso do preço", signature="x")], model="haiku", message_id="m1"),
        AssistantMessage(content=[ToolUseBlock(id="t1", name="mcp__mercado__comparar_precos", input={"categoria": "suco", "regiao": "Sul"})],
                         model="haiku", message_id="m1"),
        AssistantMessage(content=[ToolUseBlock(id="t2", name="mcp__mercado__catalogo", input={})], model="haiku", message_id="m1"),
        UserMessage(content=[ToolResultBlock(tool_use_id="t1", content=[{"type": "text", "text": "Erro: x"}], is_error=True),
                             ToolResultBlock(tool_use_id="t2", content="abc", is_error=None)]),
        AssistantMessage(content=[TextBlock(text="Resposta final.")], model="haiku", message_id="m2"),
        ResultMessage(subtype="success", duration_ms=4200, duration_api_ms=3900, is_error=False, num_turns=2, session_id="s",
                      total_cost_usd=0.0031, result="Resposta final.",
                      usage={"input_tokens": 1200, "output_tokens": 300, "cache_read_input_tokens": 8000,
                             "cache_creation_input_tokens": 2000}),
    ]


def _eventos_exemplo():
    return [ev for m in _mensagens_exemplo() for ev in registro.eventos_da_mensagem(m)]


def test_registro_converte_cada_tipo_de_mensagem():
    ev = _eventos_exemplo()
    assert [e["tipo"] for e in ev] == ["inicio", "pensamento", "chamada", "chamada", "resultado", "resultado", "texto", "fim"]
    assert ev[0]["ferramentas"] == ["catalogo", "comparar_precos"], "Use nome_curto nos nomes de ferramenta."
    assert ev[1]["caracteres"] == len("preciso do preço")
    assert ev[2] == {"tipo": "chamada", "id": "t1", "ferramenta": "comparar_precos",
                     "entrada": {"categoria": "suco", "regiao": "Sul"}, "id_mensagem": "m1"}
    assert ev[4] == {"tipo": "resultado", "id": "t1", "erro": True, "caracteres": 7}
    assert ev[5]["erro"] is False and ev[5]["caracteres"] == 3, "is_error None vira False; content str conta os caracteres."
    assert ev[7]["subtipo"] == "success" and ev[7]["custo_usd"] == pytest.approx(0.0031)
    assert ev[7]["cache_leitura"] == 8000 and ev[7]["tokens_entrada"] == 1200 and ev[7]["turnos"] == 2


def test_registro_ignora_o_que_nao_e_evento():
    assert registro.eventos_da_mensagem(SystemMessage(subtype="informational", data={})) == []
    assert registro.eventos_da_mensagem(UserMessage(content="texto do usuário")) == []
    assert registro.eventos_da_mensagem("qualquer coisa") == []
    sem_uso = ResultMessage(subtype="error_max_turns", duration_ms=1, duration_api_ms=1, is_error=True, num_turns=1,
                            session_id="s", total_cost_usd=None, usage=None, result=None)
    fim = registro.eventos_da_mensagem(sem_uso)[0]
    assert fim["custo_usd"] == 0.0 and fim["tokens_saida"] == 0 and fim["resposta"] is None


def test_registro_resumir_conta_passos_por_mensagem():
    r = registro.resumir(_eventos_exemplo())
    assert r["ferramentas"] == ["comparar_precos", "catalogo"] and r["chamadas"] == 2
    assert r["erros_ferramenta"] == 1 and r["sem_resultado"] == 0
    assert r["passos"] == 2, ("Duas chamadas em paralelo saem na MESMA resposta (mesmo id_mensagem): "
                              "conte ids de mensagem distintos, e não eventos.")
    assert r["subtipo"] == "success" and r["turnos"] == 2 and r["resposta"] == "Resposta final."


def test_registro_resumir_sem_fim_e_chamada_sem_resultado():
    ev = [{"tipo": "chamada", "id": "t9", "ferramenta": "catalogo", "entrada": {}, "id_mensagem": "m1"}]
    r = registro.resumir(ev)
    assert r["sem_resultado"] == 1 and r["subtipo"] == "sem_resultado" and r["custo_usd"] == 0.0 and r["resposta"] is None


def test_registro_custo_estimado():
    fim = {"tokens_entrada": 1200, "tokens_saida": 300, "cache_leitura": 8000, "cache_gravacao": 2000}
    # haiku (0,10 e 0,50; leitura 0,1x): (1200 x 0,10 + 2000 x 1,25 x 0,10 + 8000 x 0,1 x 0,10 + 300 x 0,50) / 1e6 = 0,00060
    assert registro.custo_estimado(fim, "haiku") == pytest.approx(0.00060)
    # sonnet (2 e 10; leitura 0,05x): (1200 x 2 + 2000 x 1,25 x 2 + 8000 x 0,05 x 2 + 300 x 10) / 1e6 = 0,0112
    assert registro.custo_estimado(fim, "sonnet") == pytest.approx(0.0112), (
        "No Sonnet 5.5 a leitura de cache custa 0,05x a entrada (no Haiku, 0,1x): use o fator da tabela PRECOS, não um 0,1 fixo.")
    assert registro.custo_estimado(fim, "opus") == pytest.approx(0.0224)
    assert registro.custo_estimado({"tokens_saida": 1000}, "haiku") == pytest.approx(0.0005), "Chaves ausentes em fim valem 0."
    with pytest.raises(ValueError):
        registro.custo_estimado(fim, "gpt")


def test_registro_gravar_e_idempotente():
    c = duckdb.connect(":memory:")
    ev = _eventos_exemplo()
    registro.gravar_execucao(c, "x1", "pergunta?", ev, 4.5)
    registro.gravar_execucao(c, "x1", "pergunta?", ev, 4.5)
    assert c.execute("SELECT count(*) FROM lab.a41_execucoes").fetchone()[0] == 1, "Regravar o mesmo id deve substituir, e não duplicar."
    linha = c.execute("SELECT subtipo, chamadas, ferramentas, erros_ferramenta, custo_estimado_usd FROM lab.a41_execucoes").fetchone()
    assert linha[:4] == ("success", 2, "comparar_precos,catalogo", 1)
    assert linha[4] == pytest.approx(0.00060)
    trace = c.execute("SELECT ordem, tipo, ferramenta, dados FROM lab.a41_trace ORDER BY ordem").fetchall()
    assert [t[0] for t in trace] == list(range(len(ev))) and trace[2][2] == "comparar_precos"
    assert json.loads(trace[2][3])["entrada"] == {"categoria": "suco", "regiao": "Sul"}


# ---------- missão 4: o agente ----------

def _agente():
    import agente
    return agente


def _hint(anotacoes, nome):
    """Lê um hint de ToolAnnotations nas duas grafias (mcp 1.x: readOnlyHint; mcp 2.x: read_only_hint)."""
    snake = re.sub(r"(?<!^)(?=[A-Z])", "_", nome).lower()
    for n in (nome, snake):
        valor = getattr(anotacoes, n, None)
        if valor is not None:
            return valor
    return None


def test_agente_esquemas_e_descricoes_das_tools():
    agente = _agente()
    c = duckdb.connect(":memory:")
    tools = agente.definir_ferramentas(c)
    assert [t.name for t in tools] == f.FERRAMENTAS
    obrig = {"catalogo": [], "participacao_mercado": ["categoria"], "comparar_precos": ["categoria", "regiao"],
             "variacao_vendas": ["mes_base", "mes_comparacao", "agrupar_por"]}
    for t in tools:
        assert len(t.description) >= 120, f"{t.name}: a descrição deve dizer o que devolve e quando usar (>= 120 caracteres)."
        s = t.input_schema
        assert isinstance(s, dict) and s.get("type") == "object" and s.get("additionalProperties") is False, (
            f"{t.name}: use JSON Schema completo com additionalProperties False.")
        assert sorted(s.get("required", [])) == sorted(obrig[t.name]), f"{t.name}: required deve ser {obrig[t.name]}."
        props = s.get("properties", {})
        if "regiao" in props:
            assert props["regiao"].get("enum") == f.REGIOES, f"{t.name}: regiao precisa de enum com as 5 regiões."
        if "categoria" in props:
            assert props["categoria"].get("enum") == f.CATEGORIAS, f"{t.name}: categoria precisa de enum."
        for campo in ("inicio", "fim", "mes", "mes_base", "mes_comparacao"):
            if campo in props:
                assert "AAAA-MM" in props[campo].get("description", ""), f"{t.name}.{campo}: diga o formato AAAA-MM na descrição."
        assert t.annotations is not None and _hint(t.annotations, "readOnlyHint") is True, f"{t.name}: marque readOnlyHint=True."


def test_agente_handler_delega_para_executar(con):
    agente = _agente()
    tools = {t.name: t for t in agente.definir_ferramentas(con)}
    args = {"categoria": "suco", "regiao": "Nordeste", "mes": "2026-03"}
    assert asyncio.run(tools["comparar_precos"].handler(args)) == f.executar(con, "comparar_precos", args)
    erro = asyncio.run(tools["participacao_mercado"].handler({"categoria": "refrigerante"}))
    assert erro["is_error"] is True


def test_agente_opcoes():
    agente = _agente()
    o = agente.montar_opcoes(duckdb.connect(":memory:"), max_turns=5)
    assert o.model == "haiku" and o.system_prompt == agente.SISTEMA and o.max_turns == 5
    assert o.tools == [], "tools=[] tira do agente as ferramentas embutidas do Claude Code (Bash, Read, Write...)."
    assert o.allowed_tools == [f"mcp__mercado__{n}" for n in f.FERRAMENTAS], (
        "allowed_tools usa o nome completo mcp__<chave do servidor>__<ferramenta>.")
    assert o.permission_mode == "dontAsk", "Agente sem humano para aprovar: use permission_mode='dontAsk'."
    assert o.setting_sources == [], "setting_sources=[] isola o agente das configurações e do CLAUDE.md da sua máquina."
    assert o.strict_mcp_config is True, (
        "strict_mcp_config=True: sem isso, os conectores MCP da sua conta do claude.ai entram no agente.")
    assert list(o.mcp_servers) == ["mercado"] and o.env.get("ENABLE_TOOL_SEARCH") == "false"
    assert o.env.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY") == "1", (
        "env: desligue a memória automática com CLAUDE_CODE_DISABLE_AUTO_MEMORY='1' (setting_sources=[] não a controla).")


def _roda(agente, monkeypatch, mensagens, excecao=None):
    """Roda agente.rodar_pergunta com uma query() falsa: entrega `mensagens` e, se houver, levanta `excecao` no fim."""
    async def query_falsa(*, prompt, options=None):
        for m in mensagens:
            yield m
        if excecao is not None:
            raise excecao
    monkeypatch.setattr(agente, "query", query_falsa)  # o runner deve chamar o `query` importado no topo do módulo
    linhas = []
    eventos, segundos = asyncio.run(agente.rodar_pergunta("pergunta?", None, mostrar=linhas.append))
    return eventos, segundos, linhas


def test_agente_runner_mostra_e_guarda_cada_evento(monkeypatch):
    agente = _agente()
    eventos, segundos, linhas = _roda(agente, monkeypatch, _mensagens_exemplo())
    assert [e["tipo"] for e in eventos] == [e["tipo"] for e in _eventos_exemplo()]
    assert len(linhas) == len(eventos), "Mostre cada evento na hora, com mostrar(descrever(ev)): é o streaming do lab."
    assert linhas[2].startswith("  [chama] comparar_precos") and segundos >= 0


def test_agente_runner_sobrevive_a_excecao_depois_do_resultado_de_erro(monkeypatch):
    agente = _agente()
    erro = ResultMessage(subtype="error_max_turns", duration_ms=900, duration_api_ms=800, is_error=True, num_turns=1,
                         session_id="s", total_cost_usd=0.0004, usage={"input_tokens": 900, "output_tokens": 40}, result=None)
    msgs = [_mensagens_exemplo()[0], _mensagens_exemplo()[2], erro]
    eventos, _, _ = _roda(agente, monkeypatch, msgs, excecao=RuntimeError("Claude Code returned an error result: Reached maximum number of turns"))
    assert eventos[-1]["tipo"] == "fim" and eventos[-1]["subtipo"] == "error_max_turns", (
        "A query() levanta DEPOIS de entregar o resultado de erro: capture a exceção e devolva os eventos já coletados.")
    assert sum(1 for e in eventos if e["tipo"] == "fim") == 1, "Não acrescente um 'fim' de falha quando o SDK já entregou o resultado."


def test_agente_runner_falha_sem_resultado_vira_evento_de_falha(monkeypatch):
    agente = _agente()
    eventos, _, _ = _roda(agente, monkeypatch, [], excecao=ConnectionError("Claude Code não encontrado"))
    assert [e["tipo"] for e in eventos] == ["texto", "fim"]
    assert "ConnectionError" in eventos[0]["texto"] and eventos[1]["subtipo"] == "falha" and eventos[1]["custo_usd"] == 0.0
    assert registro.resumir(eventos)["subtipo"] == "falha"


# ---------- missão 5: o trace gravado pelo rodar_lab.py ----------

def _execucoes():
    assert BANCO.exists(), "O banco não existe. Rode a missão 5: uv run aula-4-1/rodar_lab.py"
    c = duckdb.connect(str(BANCO), read_only=True)
    try:
        assert _tem_tabelas(c, ["a41_execucoes", "a41_trace"]), "Falta o trace. Rode: uv run aula-4-1/rodar_lab.py"
        cols = [d[0] for d in c.execute("SELECT * FROM lab.a41_execucoes LIMIT 0").description]
        linhas = {r[0]: dict(zip(cols, r)) for r in c.execute("SELECT * FROM lab.a41_execucoes").fetchall()}
        trace = c.execute("SELECT id_execucao, ordem, tipo, ferramenta, erro FROM lab.a41_trace ORDER BY 1, 2").fetchall()
    finally:
        c.close()
    return linhas, trace


def test_log_seis_execucoes_gravadas():
    ex, _ = _execucoes()
    faltam = [p for p in ("p1", "p2", "p3", "p4", "p5", "p6") if p not in ex]
    assert not faltam, f"Faltam execuções: {faltam}. Rode: uv run aula-4-1/rodar_lab.py {' '.join(faltam)}"
    falhas = [p for p, e in ex.items() if e["subtipo"] == "falha"]
    assert not falhas, f"Execuções que nem chegaram ao modelo: {falhas}. Confira o login (claude auth status --text) e rode de novo."


def test_log_perguntas_de_dados_chamaram_a_ferramenta_certa():
    ex, _ = _execucoes()
    for p, ferramenta in (("p1", "participacao_mercado"), ("p2", "comparar_precos")):
        assert ex[p]["subtipo"] == "success", f"{p} terminou em {ex[p]['subtipo']}. Veja o trace e rode de novo."
        assert ferramenta in (ex[p]["ferramentas"] or ""), f"{p} deveria ter usado {ferramenta}: usou {ex[p]['ferramentas']!r}."
    assert ex["p3"]["subtipo"] == "success" and ex["p3"]["chamadas"] >= 1


def test_log_p6_estourou_o_limite_de_turnos():
    ex, _ = _execucoes()
    assert ex["p6"]["subtipo"] == "error_max_turns", (
        f"p6 (max_turns=1) deveria terminar em error_max_turns, terminou em {ex['p6']['subtipo']}. "
        "O rodar_pergunta precisa capturar a exceção que a query() levanta DEPOIS do resultado de erro.")
    assert ex["p6"]["resposta"] is None


def test_log_trace_coerente_com_o_resumo():
    ex, trace = _execucoes()
    for p, e in ex.items():
        eventos = [t for t in trace if t[0] == p]
        assert eventos and eventos[-1][2] == "fim", f"{p}: o último evento do trace deve ser 'fim'."
        assert sum(1 for t in eventos if t[2] == "chamada") == e["chamadas"], f"{p}: chamadas no trace e no resumo não batem."
        if e["subtipo"] == "success":
            assert e["sem_resultado"] == 0, f"{p}: há chamada de ferramenta sem resultado no trace."


def test_log_tokens_e_custo_registrados():
    ex, _ = _execucoes()
    for p in ("p1", "p2", "p3"):
        e = ex[p]
        assert e["tokens_saida"] > 0 and (e["tokens_entrada"] + e["cache_leitura"] + e["cache_gravacao"]) > 0, (
            f"{p}: tokens zerados. Leia o usage da ResultMessage.")
        assert e["custo_usd"] > 0 and e["custo_estimado_usd"] > 0 and e["segundos"] > 0


# ---------- missão 6: relatório ----------

def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-4-1/RELATORIO.md (missão 6 do LAB.md)."
    texto = "".join(c for c in unicodedata.normalize("NFD", RELATORIO.read_text(encoding="utf-8"))
                    if unicodedata.category(c) != "Mn").lower()
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("trace", "custo", "desenho das ferramentas"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 250, f"A seção '## {nome}' está curta demais. Use os números do seu trace."
    assert re.search(r"(us\$|\$)\s*\d", secoes["custo"]), "A seção ## Custo deve trazer valores em US$."
