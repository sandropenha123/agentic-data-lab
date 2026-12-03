"""Testes automáticos do lab da Aula 2.1 (O que é um agente: o loop e as ferramentas).

Rodar a partir da pasta labs:
    uv run pytest aula-2-1                  # tudo
    uv run pytest aula-2-1 -k ferramentas   # missão 2
    uv run pytest aula-2-1 -k loop          # missão 3

Os testes das ferramentas usam um banco em memória gerado por gerar_vendas.popular (os mesmos dados
do seu banco). Os testes do agente leem o que o agente.py gravou em dados/curso.duckdb (só leitura).
Nenhum teste chama o Claude.
"""
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import ferramentas as F  # noqa: E402
import gerar_vendas  # noqa: E402
from loop import rodar_loop  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    gerar_vendas.popular(c)
    yield c
    c.close()


def _erro(func, *args):
    with pytest.raises(F.ErroFerramenta) as e:
        func(*args)
    return str(e.value)


def _soma(con, where="", params=()):
    n, v = con.execute(f"""SELECT count(*), coalesce(sum(valor), 0) FROM lab.a21_pedidos p
                           JOIN lab.a21_clientes c USING (id_cliente) {where}""", list(params)).fetchone()
    return int(n), round(float(v), 2)


# ---------- missão 2: ferramentas ----------

def test_ferramentas_validar_normaliza_e_aplica_padroes():
    f = F.validar_filtros({"agrupar_por": "regiao", "inicio": "2026-01-01"})
    assert set(f) == F.CHAVES, "validar_filtros deve devolver todas as chaves de CHAVES (ausentes como None)."
    assert f["inicio"] == date(2026, 1, 1), "inicio deve virar um objeto date (date.fromisoformat)."
    assert f["fim"] is None and f["regiao"] is None
    assert f["limite"] == F.LIMITE_PADRAO, "Sem 'limite', use LIMITE_PADRAO."


def test_ferramentas_validar_rejeita_chave_desconhecida():
    msg = _erro(F.validar_filtros, {"agrupar_por": "mes", "estado": "CE"})
    assert "estado" in msg and "regiao" in msg, (
        "Chave desconhecida: a mensagem deve citar a chave errada e listar as aceitas, para o modelo se corrigir.")


def test_ferramentas_validar_exige_agrupar_por():
    msg = _erro(F.validar_filtros, {"regiao": "Sul"})
    assert all(a in msg for a in F.AGRUPAMENTOS), "Sem agrupar_por, a mensagem deve listar as opções válidas."
    _erro(F.validar_filtros, {"agrupar_por": "cliente"})


def test_ferramentas_validar_datas():
    msg = _erro(F.validar_filtros, {"agrupar_por": "mes", "inicio": "31/01/2026"})
    assert "AAAA-MM-DD" in msg, "Data em formato errado: diga o formato esperado (AAAA-MM-DD)."
    _erro(F.validar_filtros, {"agrupar_por": "mes", "inicio": "2026-02-30"})
    _erro(F.validar_filtros, {"agrupar_por": "mes", "inicio": "2026-03-01", "fim": "2026-02-01"})


def test_ferramentas_validar_valores_fora_da_lista():
    msg = _erro(F.validar_filtros, {"agrupar_por": "mes", "regiao": "nordeste"})
    assert "Nordeste" in msg, "Valor inválido: liste os valores válidos (aqui, as regiões) na mensagem."
    _erro(F.validar_filtros, {"agrupar_por": "mes", "categoria": "x' OR 1=1 --"})
    _erro(F.validar_filtros, {"agrupar_por": "mes", "canal": "whatsapp"})


@pytest.mark.parametrize("limite", [0, 51, True, "10", 2.5])
def test_ferramentas_validar_limite(limite):
    _erro(F.validar_filtros, {"agrupar_por": "mes", "limite": limite})


def test_ferramentas_consultar_total_bate_com_o_banco(con):
    r = F.consultar_vendas(con, {"agrupar_por": "regiao"})
    n, v = _soma(con)
    assert r["n_pedidos"] == n and r["total_valor"] == pytest.approx(v, abs=0.05), (
        "n_pedidos e total_valor devem somar todos os pedidos que passam nos filtros.")
    assert {l["grupo"] for l in r["linhas"]} == set(F.REGIOES)
    assert r["truncado"] is False


def test_ferramentas_consultar_datas_sao_inclusivas(con):
    # erro comum: usar data < fim e perder o último dia
    r = F.consultar_vendas(con, {"agrupar_por": "mes", "inicio": "2026-03-31", "fim": "2026-03-31"})
    n, v = _soma(con, "WHERE p.data = DATE '2026-03-31'")
    assert n > 0
    assert r["n_pedidos"] == n, "As datas são inclusivas: inicio=fim=2026-03-31 deve trazer os pedidos desse dia."
    r = F.consultar_vendas(con, {"agrupar_por": "mes", "inicio": "2026-01-01", "fim": "2026-03-31"})
    assert [l["grupo"] for l in r["linhas"]] == ["2026-01", "2026-02", "2026-03"], (
        "Agrupando por mês, as linhas vêm em ordem cronológica.")


def test_ferramentas_consultar_ordem_e_limite(con):
    r = F.consultar_vendas(con, {"agrupar_por": "categoria", "limite": 2})
    todas = F.consultar_vendas(con, {"agrupar_por": "categoria"})
    valores = [l["valor"] for l in todas["linhas"]]
    assert valores == sorted(valores, reverse=True), "Fora de 'mes', ordene por valor decrescente."
    assert len(r["linhas"]) == 2 and r["truncado"] is True, "Com limite 2 e 5 categorias: 2 linhas e truncado=True."
    assert r["total_valor"] == pytest.approx(todas["total_valor"], abs=0.05), (
        "total_valor soma TODOS os grupos, mesmo os cortados pelo limite.")


def test_ferramentas_consultar_filtros_combinados(con):
    r = F.consultar_vendas(con, {"agrupar_por": "canal", "regiao": "Nordeste", "categoria": "bebidas",
                                 "inicio": "2026-01-01", "fim": "2026-06-30"})
    n, v = _soma(con, "WHERE c.regiao = ? AND p.categoria = ? AND p.data BETWEEN ? AND ?",
                 ("Nordeste", "bebidas", date(2026, 1, 1), date(2026, 6, 30)))
    assert r["n_pedidos"] == n and r["total_valor"] == pytest.approx(v, abs=0.05)
    assert sum(l["n_pedidos"] for l in r["linhas"]) == n


def test_ferramentas_resumo_cliente_bate_com_o_banco(con):
    r = F.resumo_cliente(con, " c0042 ")
    n, v = con.execute("SELECT count(*), sum(valor) FROM lab.a21_pedidos WHERE id_cliente='C0042'").fetchone()
    assert r["id_cliente"] == "C0042", "Normalize o id com strip() e upper()."
    assert r["n_pedidos"] == n and r["valor_total"] == pytest.approx(float(v), abs=0.01)
    assert r["ticket_medio"] == pytest.approx(float(v) / n, abs=0.01)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["primeira_compra"] or ""), "Datas como texto AAAA-MM-DD."
    assert r["categoria_principal"] in F.CATEGORIAS


def test_ferramentas_resumo_cliente_sem_pedidos(con):
    r = F.resumo_cliente(con, "C0200")
    assert r["n_pedidos"] == 0 and r["valor_total"] == 0
    assert r["ticket_medio"] is None, "Cliente sem pedidos: ticket_medio None (cuidado com a divisão por zero)."
    assert r["ultima_compra"] is None and r["categoria_principal"] is None


def test_ferramentas_resumo_cliente_erros(con):
    msg = _erro(F.resumo_cliente, con, "42")
    assert "dígitos" in msg or "C0042" in msg, "Fora do formato: diga o formato (C + 4 dígitos, como C0042)."
    _erro(F.resumo_cliente, con, 42)
    msg = _erro(F.resumo_cliente, con, "C0420")
    assert "C0420" in msg and "C0200" in msg, "Cliente inexistente: cite o id pedido e a faixa válida (até C0200)."


def test_ferramentas_executar_converte_erros_em_resultado(con):
    r = F.executar_ferramenta(con, "apagar_tudo", {})
    assert r["is_error"] is True and "consultar_vendas" in r["conteudo"], "Ferramenta desconhecida: liste as existentes."
    r = F.executar_ferramenta(con, "resumo_cliente", {})
    assert r["is_error"] is True and "id_cliente" in r["conteudo"]
    r = F.executar_ferramenta(con, "consultar_vendas", {"agrupar_por": "mes", "regiao": "Leste"})
    assert r["is_error"] is True and r["conteudo"].startswith("Erro: "), "ErroFerramenta vira 'Erro: <mensagem>'."
    r = F.executar_ferramenta(None, "consultar_vendas", {"agrupar_por": "mes"})  # conexão quebrada
    assert r["is_error"] is True and r["conteudo"].startswith("Erro interno ("), (
        "Exceção inesperada não pode derrubar o loop: devolva 'Erro interno (TipoDaExcecao): ...'.")


def test_ferramentas_executar_sucesso_em_json(con):
    r = F.executar_ferramenta(con, "resumo_cliente", {"id_cliente": "C0001"})
    assert r["is_error"] is False
    dados = json.loads(r["conteudo"])
    assert dados["id_cliente"] == "C0001", "Sucesso: conteudo = json.dumps(resultado, ensure_ascii=False)."
    # acento tem de sair como acento (e não como ã): é mais legível e gasta menos tokens
    cid, cidade = con.execute("SELECT id_cliente, cidade FROM lab.a21_clientes "
                              "WHERE cidade LIKE '%ã%' ORDER BY id_cliente LIMIT 1").fetchone()
    r = F.executar_ferramenta(con, "resumo_cliente", {"id_cliente": cid})
    assert cidade in r["conteudo"] and "\\u" not in r["conteudo"], (
        "Use json.dumps(resultado, ensure_ascii=False): acentos como 'São Paulo' não podem virar \\u00e3.")


# ---------- missão 3: o loop ----------

def _resp(*blocos, entrada=100, saida=20):
    tem_tool = any(b["type"] == "tool_use" for b in blocos)
    return {"stop_reason": "tool_use" if tem_tool else "end_turn", "content": list(blocos),
            "usage": {"input_tokens": entrada, "output_tokens": saida}}


def _txt(t):
    return {"type": "text", "text": t}


def _uso(i, nome, entrada):
    return {"type": "tool_use", "id": i, "name": nome, "input": entrada}


class LLMFalso:
    """Devolve as respostas roteirizadas, uma por chamada, e guarda cópias do que recebeu."""

    def __init__(self, respostas):
        self.respostas, self.recebido = list(respostas), []

    def __call__(self, mensagens):
        self.recebido.append(json.loads(json.dumps(mensagens)))
        return self.respostas.pop(0)


def _exec_ok(nome, entrada):
    return {"conteudo": f"ok:{nome}:{json.dumps(entrada, sort_keys=True)}", "is_error": False}


def test_loop_resposta_direta_sem_ferramenta():
    llm = LLMFalso([_resp(_txt("Olá"), _txt(", tudo certo."))])
    r = rodar_loop(llm, _exec_ok, "oi")
    assert r["subtipo"] == "success" and r["resposta"] == "Olá, tudo certo." and r["turnos"] == 1
    assert r["chamadas"] == [] and len(r["mensagens"]) == 2


def test_loop_executa_ferramenta_e_devolve_o_resultado():
    pedido = _uso("toolu_1", "consultar_vendas", {"agrupar_por": "regiao"})
    llm = LLMFalso([_resp(_txt("Vou consultar."), pedido), _resp(_txt("Sudeste."))])
    r = rodar_loop(llm, _exec_ok, "Qual região?")
    assert r["subtipo"] == "success" and r["turnos"] == 2 and r["resposta"] == "Sudeste."
    segunda = llm.recebido[1]
    assert segunda[0] == {"role": "user", "content": "Qual região?"}
    assert segunda[1] == {"role": "assistant", "content": [_txt("Vou consultar."), pedido]}, (
        "Anexe o content da resposta do assistente sem alterar nada (texto e tool_use juntos).")
    assert segunda[2]["role"] == "user"
    bloco = segunda[2]["content"][0]
    assert bloco["type"] == "tool_result" and bloco["tool_use_id"] == "toolu_1", (
        "Cada tool_result precisa do tool_use_id do pedido que ele responde.")
    assert bloco["content"].startswith("ok:consultar_vendas") and "is_error" not in bloco
    assert r["chamadas"] == [{"nome": "consultar_vendas", "entrada": {"agrupar_por": "regiao"}, "is_error": False}]


def test_loop_varias_ferramentas_numa_unica_mensagem():
    a = _uso("t_a", "resumo_cliente", {"id_cliente": "C0042"})
    b = _uso("t_b", "resumo_cliente", {"id_cliente": "C0007"})
    llm = LLMFalso([_resp(a, b), _resp(_txt("Pronto."))])
    rodar_loop(llm, _exec_ok, "Compare")
    msgs = llm.recebido[1]
    assert len(msgs) == 3, "Os resultados de todos os pedidos do turno vão numa ÚNICA mensagem user."
    assert [x["tool_use_id"] for x in msgs[2]["content"]] == ["t_a", "t_b"], "Mantenha a ordem dos pedidos."


def test_loop_erro_de_ferramenta_vira_is_error_e_nao_derruba():
    def executar(nome, entrada):
        if entrada.get("id_cliente") == "C0420":
            return {"conteudo": "Erro: O cliente C0420 não existe.", "is_error": True}
        raise RuntimeError("banco fora do ar")

    llm = LLMFalso([_resp(_uso("t1", "resumo_cliente", {"id_cliente": "C0420"}),
                          _uso("t2", "consultar_vendas", {"agrupar_por": "mes"})),
                    _resp(_txt("Não encontrei o C0420 e o banco falhou."))])
    r = rodar_loop(llm, executar, "?")
    blocos = llm.recebido[1][2]["content"]
    assert blocos[0]["is_error"] is True and "C0420" in blocos[0]["content"]
    assert blocos[1]["is_error"] is True and "RuntimeError" in blocos[1]["content"], (
        "Se executar levantar exceção, devolva 'Erro: <Tipo>: <mensagem>' com is_error True; o loop segue.")
    assert r["subtipo"] == "success" and [c["is_error"] for c in r["chamadas"]] == [True, True]


def test_loop_para_em_max_turnos_sem_executar_o_ultimo_pedido():
    pedidos = [_resp(_uso(f"t{i}", "consultar_vendas", {"agrupar_por": "mes", "limite": i})) for i in range(1, 6)]
    executadas = []

    def executar(nome, entrada):
        executadas.append(entrada["limite"])
        return {"conteudo": "ok", "is_error": False}

    llm = LLMFalso(pedidos)
    r = rodar_loop(llm, executar, "loop infinito", max_turnos=3)
    assert r["subtipo"] == "error_max_turns" and r["resposta"] is None
    assert len(llm.recebido) == 3, "max_turnos=3: no máximo 3 chamadas ao LLM."
    assert executadas == [1, 2], "Os pedidos do último turno permitido não são executados."
    assert r["turnos"] == 3 and len(r["chamadas"]) == 2


def test_loop_soma_os_tokens_de_todos_os_turnos():
    llm = LLMFalso([_resp(_uso("t1", "consultar_vendas", {"agrupar_por": "mes"}), entrada=1326, saida=80),
                    _resp(_uso("t2", "consultar_vendas", {"agrupar_por": "canal"}), entrada=1656, saida=90),
                    _resp(_txt("fim"), entrada=2046, saida=120)])
    r = rodar_loop(llm, _exec_ok, "?")
    assert r["tokens_entrada"] == 5028 and r["tokens_saida"] == 290, (
        "Some usage.input_tokens e usage.output_tokens de todas as chamadas (como no exemplo da seção 5).")


# ---------- missão 4: o agente de verdade ----------

def _ler(sql):
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e as missões 1 e 4 do LAB.md."
    c = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = {t for (t,) in c.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()}
        for t in ("agente_log", "agente_execucoes"):
            assert t in tabelas, f"A tabela lab.{t} não existe. Rode: uv run aula-2-1/agente.py"
        return c.execute(sql).fetchall()
    finally:
        c.close()


def test_agente_log_tem_as_tres_perguntas():
    linhas = _ler("SELECT pergunta, ferramenta, entrada, saida, duracao_ms FROM lab.agente_log")
    perguntas = {p for p, *_ in linhas}
    assert perguntas == {1, 2, 3}, f"Cada uma das 3 perguntas deve ter ao menos uma chamada (achei {sorted(perguntas)})."
    assert len(linhas) <= 15, "Mais de 15 chamadas: confira o agente.py (o limite do lab é 15)."
    for p, nome, entrada, saida, ms in linhas:
        assert nome in ("consultar_vendas", "resumo_cliente")
        json.loads(entrada)
        assert saida and ms >= 0


def test_agente_execucoes_terminaram_com_sucesso():
    linhas = _ler("SELECT pergunta, subtipo, num_turnos, tokens_entrada + tokens_cache_gravados + tokens_cache_lidos,"
                  " tokens_saida, resposta FROM lab.agente_execucoes ORDER BY pergunta")
    assert [l[0] for l in linhas] == [1, 2, 3], "lab.agente_execucoes deve ter as 3 perguntas."
    for p, sub, turnos, entrada, saida, resposta in linhas:
        assert sub == "success", f"A pergunta {p} terminou em {sub}. Confira o login e as ferramentas e rode de novo."
        assert turnos >= 2, f"A pergunta {p} não passou por nenhuma ferramenta (num_turnos={turnos})."
        assert entrada > 0 and saida > 0 and resposta


def test_agente_erros_gravados_trazem_mensagem_para_o_modelo():
    erros = _ler("SELECT saida FROM lab.agente_log WHERE is_error")
    for (saida,) in erros:
        assert saida.startswith("Erro"), "Toda saída com is_error deve começar com 'Erro' e explicar o problema."


# ---------- missão 5: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_relatorio_tem_as_tres_secoes_com_numeros():
    assert RELATORIO.exists(), "Escreva labs/aula-2-1/RELATORIO.md (missão 5 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = {p.splitlines()[0].strip(): p for p in re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]}
    for nome in ("ferramentas", "o loop", "execucao real"):
        assert nome in partes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(partes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais."
    assert re.search(r"\d", partes["execucao real"]), "A seção ## Execução real deve trazer os números medidos."
