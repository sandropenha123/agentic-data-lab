"""Testes automáticos do lab da Aula 2.2 (Workflows e padrões de agentes).

Rodar a partir da pasta labs:
    uv run pytest aula-2-2                                                          # tudo
    uv run pytest aula-2-2 -k "encadear or rotear or paralelizar or votar or avaliador"   # missões 1 a 4

Os testes dos padrões usam um LLM FALSO, determinístico (nenhuma chamada ao Claude, nenhuma rede). Os testes
`real` leem o que o rodar_real.py gravou em dados/curso.duckdb (só leitura).
"""
import asyncio
import re
import sys
import time
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import padroes as P  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"


def rodar(corrotina):
    return asyncio.run(corrotina)


class LLMFalso:
    """LLM determinístico. `resposta` é uma lista (uma resposta por chamada, na ordem) ou uma função
    prompt -> resposta. `atraso` (s) é uma espera assíncrona por chamada (número ou função do prompt).
    Guarda os prompts recebidos e o pico de chamadas simultâneas. Se a resposta for uma exceção, ela é levantada."""

    def __init__(self, resposta, atraso=0.0):
        self.resposta, self.atraso = resposta, atraso
        self.prompts, self.ativas, self.pico = [], 0, 0

    async def __call__(self, prompt):
        self.prompts.append(prompt)
        self.ativas += 1
        self.pico = max(self.pico, self.ativas)
        try:
            espera = self.atraso(prompt) if callable(self.atraso) else self.atraso
            if espera:
                await asyncio.sleep(espera)
            r = self.resposta(prompt) if callable(self.resposta) else self.resposta.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        finally:
            self.ativas -= 1


# ---------- missão 1: encadear ----------

def test_encadear_passa_a_saida_de_cada_etapa_para_a_seguinte():
    etapas = [{"nome": "a", "prompt": "A: {entrada}"}, {"nome": "b", "prompt": "B: {entrada}"},
              {"nome": "c", "prompt": "C: {entrada}"}]
    llm = LLMFalso(["r1", "r2", "r3"])
    r = rodar(P.encadear("texto inicial", etapas, llm))
    assert llm.prompts == ["A: texto inicial", "B: r1", "C: r2"], (
        "O prompt de cada etapa é o modelo com {entrada} trocado pela saída da etapa anterior "
        "(na primeira, pela entrada original).")
    assert r["ok"] is True and r["saida"] == "r3" and r["chamadas"] == 3
    assert [p["etapa"] for p in r["passos"]] == ["a", "b", "c"] and r["passos"][1]["saida"] == "r2"
    assert r["parou_em"] is None and r["motivo"] is None


def test_encadear_nao_quebra_com_chaves_literais_no_prompt():
    # erro comum: usar str.format e explodir (KeyError) quando o prompt tem um exemplo de JSON
    etapa = {"nome": "extrair", "prompt": 'Responda neste formato: {"pedido": "P00000", "valor": 0.0}. Texto: {entrada}'}
    llm = LLMFalso(["ok"])
    r = rodar(P.encadear("nota do pedido P00412", [etapa], llm))
    assert r["ok"] is True
    assert llm.prompts[0] == 'Responda neste formato: {"pedido": "P00000", "valor": 0.0}. Texto: nota do pedido P00412', (
        "Troque o marcador com str.replace: as chaves literais do exemplo de JSON precisam sair intactas.")


def test_encadear_gate_reprova_e_interrompe_a_cadeia():
    chamados = []

    def gate(saida):
        chamados.append(saida)
        return None if saida.startswith("{") else "a saída não é JSON"

    etapas = [{"nome": "extrair", "prompt": "{entrada}", "gate": gate},
              {"nome": "resumir", "prompt": "{entrada}"}]
    llm = LLMFalso(["isso não é json", "nunca deveria ser chamada"])
    r = rodar(P.encadear("x", etapas, llm))
    assert chamados == ["isso não é json"], "O gate recebe a saída da própria etapa."
    assert r["ok"] is False and r["saida"] is None
    assert r["parou_em"] == "extrair" and r["motivo"] == "a saída não é JSON"
    assert r["chamadas"] == 1 and len(llm.prompts) == 1, "Gate reprovou: as etapas seguintes não podem ser chamadas."
    assert r["passos"] == [{"etapa": "extrair", "saida": "isso não é json"}]


def test_encadear_gate_aprova_e_segue_e_sem_etapas_devolve_a_entrada():
    etapas = [{"nome": "a", "prompt": "{entrada}", "gate": lambda s: None},
              {"nome": "b", "prompt": "{entrada}!", "gate": None}]
    llm = LLMFalso(["{}", "fim"])
    r = rodar(P.encadear("x", etapas, llm))
    assert r["ok"] is True and r["saida"] == "fim" and r["chamadas"] == 2
    vazio = rodar(P.encadear("só a entrada", [], LLMFalso([])))
    assert vazio["ok"] is True and vazio["saida"] == "só a entrada" and vazio["chamadas"] == 0


# ---------- missão 2: rotear ----------

ROTAS = {"financeiro": "FIN: {entrada}", "logistica": "LOG: {entrada}", "outros": "GERAL: {entrada}"}


def _classificador(resposta):
    """LLM falso: a 1ª chamada (classificação) devolve `resposta`; a 2ª devolve 'tratado'."""
    return LLMFalso([resposta, "tratado"])


def test_rotear_normaliza_a_resposta_do_classificador():
    llm = _classificador("  Logistica.\n")
    r = rodar(P.rotear("caminhão atrasou", ROTAS, llm))
    assert r["rota"] == "logistica", "Normalize a resposta (espaços, maiúsculas e pontuação) antes de comparar."
    assert llm.prompts[1] == "LOG: caminhão atrasou", "A 2ª chamada usa o prompt da rota, com {entrada} trocado."
    assert r["saida"] == "tratado" and r["chamadas"] == 2 and r["classificacao_bruta"] == "  Logistica.\n"


def test_rotear_resposta_desconhecida_cai_na_rota_padrao():
    llm = _classificador("reclamação")
    r = rodar(P.rotear("algo estranho", ROTAS, llm))
    assert r["rota"] == "outros" and llm.prompts[1] == "GERAL: algo estranho", (
        "Resposta que não é nenhuma rota deve cair na rota_padrao ('outros').")
    r = rodar(P.rotear("x", ROTAS, _classificador("financeiro"), rota_padrao="logistica"))
    assert r["rota"] == "financeiro"


def test_rotear_prompt_do_classificador_lista_as_rotas_e_a_entrada():
    llm = _classificador("outros")
    rodar(P.rotear("cobrança duplicada no pedido P01977", ROTAS, llm))
    p = llm.prompts[0]
    assert all(nome in p for nome in ROTAS), "O prompt do classificador precisa listar todas as rotas."
    assert "cobrança duplicada no pedido P01977" in p, "O prompt do classificador precisa conter a entrada."


def test_rotear_exige_rota_padrao_valida():
    with pytest.raises(ValueError):
        rodar(P.rotear("x", ROTAS, _classificador("outros"), rota_padrao="inexistente"))


# ---------- missão 3: paralelizar e votar ----------

def test_paralelizar_mantem_a_ordem_dos_itens():
    itens = ["a", "b", "c", "d", "e"]
    # os últimos itens terminam primeiro: a ordem do resultado não pode ser a ordem de término
    llm = LLMFalso(lambda p: p.upper(), atraso=lambda p: (5 - itens.index(p.lower())) * 0.03)
    r = rodar(P.paralelizar(itens, llm, limite=5))
    assert [x["item"] for x in r] == itens, "O resultado tem de seguir a ordem dos itens, e não a ordem de término."
    assert [x["saida"] for x in r] == ["A", "B", "C", "D", "E"] and all(x["ok"] and x["erro"] is None for x in r)


def test_paralelizar_roda_de_verdade_em_paralelo():
    llm = LLMFalso(lambda p: "ok", atraso=0.2)
    t0 = time.perf_counter()
    r = rodar(P.paralelizar([f"i{n}" for n in range(6)], llm, limite=6))
    tempo = time.perf_counter() - t0
    assert len(r) == 6 and llm.pico == 6, "As 6 chamadas deveriam estar ativas ao mesmo tempo (asyncio.gather)."
    assert tempo < 0.6, (f"6 chamadas de 0,2 s levaram {tempo:.2f} s: parece sequencial (seriam 1,2 s). "
                         "Use asyncio.gather em vez de await dentro de um for.")


def test_paralelizar_respeita_o_limite_de_concorrencia():
    llm = LLMFalso(lambda p: "ok", atraso=0.05)
    r = rodar(P.paralelizar([f"i{n}" for n in range(8)], llm, limite=3))
    assert len(r) == 8
    assert llm.pico == 3, f"Com limite=3, o pico de chamadas simultâneas deve ser 3 (foi {llm.pico}): use asyncio.Semaphore."


def test_paralelizar_falha_de_um_item_nao_derruba_os_outros_e_modelo_de_prompt():
    def resposta(prompt):
        if "item-b" in prompt:
            return RuntimeError("limite de taxa")
        return "resumo de " + prompt

    llm = LLMFalso(resposta)
    r = rodar(P.paralelizar(["item-a", "item-b", "item-c"], llm, modelo="Resuma: {item}"))
    assert [x["ok"] for x in r] == [True, False, True]
    assert "RuntimeError" in r[1]["erro"] and "limite de taxa" in r[1]["erro"] and r[1]["saida"] is None, (
        "A falha vira {'ok': False, 'erro': 'TipoDaExcecao: mensagem'} e não derruba as outras.")
    assert r[0]["saida"] == "resumo de Resuma: item-a", "O prompt de cada item é o modelo com {item} trocado."
    assert rodar(P.paralelizar([], LLMFalso([]))) == []


def test_votar_maioria_com_normalizacao_e_desempate_pelo_primeiro():
    r = rodar(P.votar("urgência?", LLMFalso(["Alta", " alta.", "baixa"])))
    assert r["vencedor"] == "alta" and r["votos"] == ["alta", "alta", "baixa"]
    assert r["contagem"] == {"alta": 2, "baixa": 1} and r["unanimidade"] is False and r["chamadas"] == 3
    r = rodar(P.votar("?", LLMFalso(["b", "a", "a", "b"]), n=4))
    assert r["vencedor"] == "b", "Empate: vence o voto que apareceu primeiro (na ordem das chamadas)."
    r = rodar(P.votar("?", LLMFalso(["x", "x", "x"])))
    assert r["unanimidade"] is True


def test_votar_chama_o_llm_em_paralelo():
    llm = LLMFalso(lambda p: "sim", atraso=0.2)
    t0 = time.perf_counter()
    r = rodar(P.votar("?", llm, n=5))
    assert r["vencedor"] == "sim" and llm.pico == 5
    assert time.perf_counter() - t0 < 0.6, "Os 5 votos devem ser pedidos ao mesmo tempo (asyncio.gather)."


# ---------- missão 4: avaliar_otimizar ----------

def _roteiro(rascunhos, notas, feedbacks=None):
    """LLM falso para o avaliador-otimizador: prompts de avaliação (contêm 'NOTA:') devolvem as notas em
    ordem; os demais prompts (geração) devolvem os rascunhos em ordem."""
    rascunhos, notas = list(rascunhos), list(notas)
    feedbacks = list(feedbacks or [f"melhore {i + 1}" for i in range(len(notas))])

    def responder(prompt):
        if "NOTA:" in prompt:
            n = notas.pop(0)
            return n if isinstance(n, str) else f"NOTA: {n}\nFEEDBACK: {feedbacks.pop(0)}"
        return rascunhos.pop(0)

    return LLMFalso(responder)


def test_avaliador_para_quando_a_nota_atinge_o_limiar():
    llm = _roteiro(["v1", "v2", "v3", "v4"], [4, 7, 9, 10])
    r = rodar(P.avaliar_otimizar("escreva", llm, max_iter=5, limiar=8))
    assert r["iteracoes"] == 3 and r["aprovado"] is True and r["saida"] == "v3" and r["nota"] == 9
    assert r["chamadas"] == 6 and len(llm.prompts) == 6, "Cada iteração = 1 geração + 1 avaliação; pare ao atingir o limiar."
    assert [h["nota"] for h in r["historico"]] == [4, 7, 9]


def test_avaliador_esgota_max_iter_e_devolve_o_melhor_rascunho():
    llm = _roteiro(["v1", "v2", "v3"], [3, 6, 5])
    r = rodar(P.avaliar_otimizar("escreva", llm, max_iter=3, limiar=8))
    assert r["iteracoes"] == 3 and r["aprovado"] is False and len(llm.prompts) == 6
    assert r["saida"] == "v2" and r["nota"] == 6, "Devolva o rascunho de MAIOR nota, e não o último."
    r = rodar(P.avaliar_otimizar("escreva", _roteiro(["v1", "v2", "v3"], [5, 5, 4]), max_iter=3, limiar=8))
    assert r["saida"] == "v2", "Empate de notas: fica o rascunho mais recente."


def test_avaliador_manda_o_feedback_na_geracao_seguinte():
    llm = _roteiro(["primeira versão", "segunda versão"], [5, 9], ["cite números", "ok"])
    rodar(P.avaliar_otimizar("TAREFA-X", llm, max_iter=3, limiar=8))
    assert len(llm.prompts) == 4, f"Esperava 4 chamadas (2 iterações x gerar + avaliar); houve {len(llm.prompts)}."
    gerar1, avaliar1, gerar2, avaliar2 = llm.prompts
    assert gerar1 == "TAREFA-X", "Na 1ª iteração, o prompt de geração é a própria tarefa."
    assert "TAREFA-X" in gerar2 and "primeira versão" in gerar2 and "cite números" in gerar2, (
        "A 2ª geração precisa levar a tarefa, o rascunho anterior e o feedback (use PROMPT_REFAZER).")
    assert "primeira versão" in avaliar1 and "TAREFA-X" in avaliar1 and "segunda versão" in avaliar2


def test_avaliador_avaliacao_ilegivel_vale_zero_e_o_loop_segue():
    llm = _roteiro(["v1", "v2"], ["gostei muito!", 9])
    r = rodar(P.avaliar_otimizar("t", llm, max_iter=3, limiar=8))
    assert r["historico"][0]["nota"] == 0 and r["historico"][0]["feedback"] == "avaliação ilegível"
    assert r["iteracoes"] == 2 and r["saida"] == "v2"
    r = rodar(P.avaliar_otimizar("t", _roteiro(["v1"], [9]), limiar=8))
    assert r["iteracoes"] == 1 and r["chamadas"] == 2 and r["aprovado"] is True, "Aprovou de primeira: 2 chamadas."
    r = rodar(P.avaliar_otimizar("t", _roteiro(["v1"], ["NOTA: 15\nFEEDBACK: ótimo"]), limiar=8))
    assert r["nota"] == 10 and r["historico"][0]["feedback"] == "ótimo", (
        "A nota fica entre 0 e 10 (15 vira 10) e o FEEDBACK é o texto depois de 'FEEDBACK:'.")


# ---------- missão 5: o que o rodar_real.py gravou ----------

PADROES = {"encadeamento", "roteamento", "paralelizacao", "votacao", "avaliador_otimizador"}


def _ler(sql):
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-2-2/rodar_real.py"
    c = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = {t for (t,) in c.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()}
        for t in ("padroes_execucoes", "padroes_chamadas"):
            assert t in tabelas, f"A tabela lab.{t} não existe. Rode: uv run aula-2-2/rodar_real.py"
        return c.execute(sql).fetchall()
    finally:
        c.close()


def test_real_cinco_padroes_gravados_dentro_do_limite_de_chamadas():
    linhas = _ler("SELECT padrao, chamadas FROM lab.padroes_execucoes")
    assert {p for p, _ in linhas} == PADROES, f"Esperava os 5 padrões {sorted(PADROES)}; achei {sorted(p for p, _ in linhas)}."
    total = sum(n for _, n in linhas)
    assert total <= 25, f"{total} chamadas: o limite do lab é 25."
    (n_log,) = _ler("SELECT count(*) FROM lab.padroes_chamadas")[0]
    assert n_log == total, "lab.padroes_chamadas deve ter uma linha por chamada somada em lab.padroes_execucoes."


def test_real_chamadas_por_padrao_batem_com_o_desenho_de_cada_um():
    n = dict(_ler("SELECT padrao, chamadas FROM lab.padroes_execucoes"))
    assert n["roteamento"] == 6, f"Roteamento: 3 ocorrências x 2 chamadas = 6 (achei {n['roteamento']})."
    assert n["paralelizacao"] == 5, f"Paralelização: 1 chamada por ocorrência = 5 (achei {n['paralelizacao']})."
    assert n["votacao"] == 3, f"Votação: 3 votos = 3 chamadas (achei {n['votacao']})."
    assert 1 <= n["encadeamento"] <= 3, f"Encadeamento: de 1 a 3 chamadas, conforme os gates (achei {n['encadeamento']})."
    assert n["avaliador_otimizador"] in (2, 4, 6), (
        f"Avaliador-otimizador: 2 chamadas por iteração, até 3 iterações (achei {n['avaliador_otimizador']}).")


def test_real_paralelizacao_foi_mais_rapida_que_a_soma_das_chamadas():
    (total, soma) = _ler("SELECT tempo_total_s, soma_chamadas_s FROM lab.padroes_execucoes WHERE padrao='paralelizacao'")[0]
    assert total < 0.8 * soma, (f"Tempo total {total:.1f} s contra {soma:.1f} s somando as chamadas: "
                                "a paralelização não ganhou tempo. Confira o asyncio.gather e o Semaphore.")
    intervalos = _ler("SELECT inicio_s, fim_s FROM lab.padroes_chamadas WHERE padrao='paralelizacao'")
    pico = max(sum(1 for (i2, f2) in intervalos if i2 <= i < f2) for (i, _) in intervalos)
    assert pico >= 2, "Nenhuma chamada da paralelização se sobrepôs a outra no tempo."


def test_real_nenhuma_chamada_terminou_em_erro():
    erros = _ler("SELECT padrao, erro FROM lab.padroes_chamadas WHERE erro IS NOT NULL")
    assert not erros, f"{len(erros)} chamada(s) com erro (ex.: {erros[0]}). Confira o login do Claude Code e rode de novo."


# ---------- relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_relatorio_tem_as_tres_secoes_com_numeros():
    assert RELATORIO.exists(), "Escreva labs/aula-2-2/RELATORIO.md (missão 6 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = {p.splitlines()[0].strip(): p for p in re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]}
    for nome in ("os padroes", "medicoes", "decisao"):
        assert nome in partes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(partes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais."
    assert re.search(r"\d", partes["medicoes"]), "A seção ## Medições deve trazer os números medidos."
