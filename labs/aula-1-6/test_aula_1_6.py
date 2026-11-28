"""Testes automáticos do lab da Aula 1.6 (Modelos na prática: custo e latência).

Rodar a partir da pasta labs:
    uv run pytest aula-1-6                 # tudo
    uv run pytest aula-1-6 -k "corrigir or numero or json or normalizar or custo or resumir or escolher"
                                           # só as funções puras (missão 1)

Os testes nunca chamam o modelo: as funções puras usam números fixos, e o resto lê o que o
bench.py gravou em lab.benchmark.
"""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import avaliar  # noqa: E402
from tarefas import GABARITOS, TAREFAS  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"


# ---------- missão 1: corrigir respostas ----------

def test_normalizar_tira_acento_caixa_e_pontuacao_das_pontas():
    assert avaliar.normalizar("  Relatório. ") == "relatorio"
    assert avaliar.normalizar("**Pipeline**") == "pipeline"
    assert avaliar.normalizar("QUALIDADE!") == "qualidade"
    assert avaliar.normalizar("dado.errado") == "dado.errado", "Só tire a pontuação das pontas, não a do meio."


def test_ler_json_aceita_cercas_e_texto_em_volta():
    assert avaliar.ler_json('```json\n{"pedido": "PD-1", "valor": 10.5}\n```') == {"pedido": "PD-1", "valor": 10.5}
    assert avaliar.ler_json('Aqui está: {"a": 1} Espero ter ajudado.') == {"a": 1}


def test_ler_json_devolve_none_quando_nao_ha_objeto_valido():
    for ruim in ("", "sem json aqui", "{pedido: PD-1}", "[1, 2, 3]", None):
        assert avaliar.ler_json(ruim) is None, f"ler_json({ruim!r}) deveria devolver None, sem levantar exceção."


@pytest.mark.parametrize("texto, esperado", [
    ("1.380,50", 1380.5), ("1380,50", 1380.5), ("1.200", 1200.0), ("12.5", 12.5), ("30", 30.0),
    ("Margem de 30%.", 30.0), ("R$ 12.000,00", 12000.0), ("1.234.567", 1234567.0),
])
def test_extrair_numero_le_o_formato_brasileiro(texto, esperado):
    assert avaliar.extrair_numero(texto) == pytest.approx(esperado), (
        f"extrair_numero({texto!r}) deveria ser {esperado}. Releia as três regras de conversão no docstring.")


def test_extrair_numero_pega_o_ultimo_e_devolve_none_sem_numero():
    assert avaliar.extrair_numero("Em 2026, o ticket médio foi 150,00") == pytest.approx(150.0), (
        "Quando há vários números, vale o ÚLTIMO (o modelo costuma repetir dados antes da resposta).")
    assert avaliar.extrair_numero("não sei") is None
    assert avaliar.extrair_numero("") is None


def test_corrigir_classificacao():
    assert avaliar.corrigir("classificacao", " Pipeline.\n", "pipeline")
    assert avaliar.corrigir("classificacao", "Relatório", "relatorio")
    assert not avaliar.corrigir("classificacao", "qualidade", "pipeline")
    assert not avaliar.corrigir("classificacao", "", "pipeline")


def test_corrigir_extracao():
    g = {"pedido": "PD-2026-0412", "valor": 1380.50, "data_entrega": "2026-12-14"}
    ok = '```json\n{"pedido": "PD-2026-0412", "valor": 1380.5, "data_entrega": "2026-12-14", "obs": "x"}\n```'
    assert avaliar.corrigir("extracao", ok, g), "Chaves a mais devem ser ignoradas e as cercas ```json toleradas."
    assert avaliar.corrigir("extracao", '{"pedido": "pd-2026-0412", "valor": "1.380,50", "data_entrega": "2026-12-14"}', g), (
        "Valor numérico pode vir como texto no formato brasileiro (use extrair_numero).")
    assert not avaliar.corrigir("extracao", '{"pedido": "PD-2026-0412", "valor": 1380.5, "data_entrega": "2026-12-10"}', g)
    assert not avaliar.corrigir("extracao", '{"pedido": "PD-2026-0412", "valor": 1380.5}', g), "Chave faltando é erro."
    assert not avaliar.corrigir("extracao", "não encontrei os dados", g)


def test_corrigir_conta_e_tipo_desconhecido():
    assert avaliar.corrigir("conta", "1200", 1200.0)
    assert avaliar.corrigir("conta", "O ticket médio é 150,00.", 150.0)
    assert avaliar.corrigir("conta", "30%", 30.0)
    assert not avaliar.corrigir("conta", "1260", 1200.0)
    assert not avaliar.corrigir("conta", None, 1200.0)
    with pytest.raises(ValueError):
        avaliar.corrigir("resumo", "texto", "x")


# ---------- missão 1: custo por chamada ----------

def test_custo_chamada_sem_cache():
    assert avaliar.custo_chamada({"input_tokens": 1500, "output_tokens": 250}, "haiku") == pytest.approx(0.000275)
    assert avaliar.custo_chamada({"input_tokens": 1500, "output_tokens": 250}, "sonnet") == pytest.approx(0.0055)
    assert avaliar.custo_chamada({}, "opus") == 0


def test_custo_chamada_leitura_de_cache_depende_do_modelo():
    uso = {"input_tokens": 200, "cache_read_input_tokens": 3000, "output_tokens": 150}
    # Haiku: 200*0,10 + 3000*0,10*0,10 + 150*0,50 = 20 + 30 + 75 = 125 por milhão
    assert avaliar.custo_chamada(uso, "haiku") == pytest.approx(125e-6)
    # Sonnet: 200*2 + 3000*2*0,05 + 150*10 = 400 + 300 + 1500 = 2200 por milhão
    assert avaliar.custo_chamada(uso, "sonnet") == pytest.approx(2200e-6), (
        "No Sonnet 5.5 a leitura de cache custa 0,05x a entrada, e não 0,10x: use PRECOS[modelo]['leitura'].")


def test_custo_chamada_gravacao_de_5_minutos_e_de_1_hora():
    uso = {"cache_creation_input_tokens": 10_000, "cache_creation_1h_input_tokens": 4_000}
    # 6000 a 1,25x e 4000 a 2x, no preço de entrada do Sonnet (US$ 2/milhão): 15000 + 16000 = 31000 por milhão
    assert avaliar.custo_chamada(uso, "sonnet") == pytest.approx(0.031), (
        "cache_creation_1h_input_tokens é a parte das gravações que foi para o cache de 1 hora (2x); "
        "o resto de cache_creation_input_tokens é de 5 minutos (1,25x).")


def test_custo_chamada_haiku_acima_de_100_mil_tokens():
    uso = {"input_tokens": 30_000, "cache_read_input_tokens": 90_000, "output_tokens": 2_000}
    # o prompt tem 120 mil tokens: faixa longa (0,50 / 2,50), com leitura a 0,10x de 0,50
    assert avaliar.custo_chamada(uso, "haiku") == pytest.approx(0.0245), (
        "O limite de 100 mil tokens conta o prompt inteiro: input + leitura + gravação de cache.")
    abaixo = {"input_tokens": 30_000, "cache_read_input_tokens": 70_000, "output_tokens": 2_000}
    assert avaliar.custo_chamada(abaixo, "haiku") == pytest.approx(0.0047)


def test_custo_chamada_modelo_desconhecido():
    with pytest.raises(ValueError):
        avaliar.custo_chamada({"input_tokens": 10}, "gpt-qualquer")


# ---------- missão 1: resumo e decisão ----------

def _linha(config, tipo, resposta, gabarito, ms, entrada=1000, saida=100, erro=False):
    return {"config": config, "modelo": config.split("/")[0], "tipo": tipo, "resposta": resposta,
            "gabarito": gabarito, "erro": erro, "duracao_api_ms": ms, "input_tokens": entrada,
            "output_tokens": saida, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}


LINHAS_FIXAS = [
    _linha("haiku/medium", "classificacao", "pipeline", "pipeline", 900),
    _linha("haiku/medium", "conta", "1260", 1200.0, 1500),
    _linha("haiku/medium", "conta", "150,00", 150.0, 1200),
    _linha("sonnet/medium", "classificacao", "pipeline", "pipeline", 2100),
    _linha("sonnet/medium", "conta", "1200", 1200.0, 3000),
    _linha("sonnet/medium", "conta", "150", 150.0, 2500, erro=True),
]


def test_resumir_conta_acertos_custo_e_latencia():
    r = avaliar.resumir(LINHAS_FIXAS)
    assert set(r) == {"haiku/medium", "sonnet/medium"}, "Agrupe pela coluna config."
    h = r["haiku/medium"]
    assert (h["n"], h["acertos"]) == (3, 2)
    assert h["taxa_acerto"] == pytest.approx(2 / 3)
    assert h["custo_total"] == pytest.approx(3 * (1000 * 0.10 + 100 * 0.50) / 1e6)
    assert h["custo_por_acerto"] == pytest.approx(h["custo_total"] / 2)
    assert h["latencia_mediana_ms"] == 1200, "Use a mediana de duracao_api_ms, não a média."
    s = r["sonnet/medium"]
    assert s["acertos"] == 2, "Uma linha com erro=True conta como errada, mesmo que a resposta pareça certa."
    assert s["custo_total"] == pytest.approx(3 * (1000 * 2 + 100 * 10) / 1e6), "O custo da chamada com erro entra na conta."


def test_resumir_sem_acerto_tem_custo_por_acerto_none():
    r = avaliar.resumir([_linha("opus/low", "conta", "nada", 10.0, 800)])
    assert r["opus/low"]["acertos"] == 0
    assert r["opus/low"]["custo_por_acerto"] is None


RESUMO_FIXO = {
    "haiku/medium": {"n": 10, "acertos": 8, "taxa_acerto": 0.8, "custo_total": 0.0031,
                     "custo_por_acerto": 0.0031 / 8, "latencia_mediana_ms": 1800},
    "haiku/low": {"n": 10, "acertos": 9, "taxa_acerto": 0.9, "custo_total": 0.0027,
                  "custo_por_acerto": 0.0003, "latencia_mediana_ms": 1100},
    "sonnet/medium": {"n": 10, "acertos": 10, "taxa_acerto": 1.0, "custo_total": 0.052,
                      "custo_por_acerto": 0.0052, "latencia_mediana_ms": 4200},
    "opus/low": {"n": 10, "acertos": 0, "taxa_acerto": 0.0, "custo_total": 0.04,
                 "custo_por_acerto": None, "latencia_mediana_ms": 900},
}


def test_escolher_modelo_mais_barato_que_atende():
    assert avaliar.escolher_modelo(RESUMO_FIXO, {"taxa_minima": 0.9}) == "haiku/low"
    assert avaliar.escolher_modelo(RESUMO_FIXO, {"taxa_minima": 0.95}) == "sonnet/medium"
    assert avaliar.escolher_modelo(RESUMO_FIXO, {}) == "haiku/low", "Sem requisitos, vale o menor custo por acerto."
    assert avaliar.escolher_modelo(RESUMO_FIXO, {"taxa_minima": 0.95, "latencia_maxima_ms": 3000}) is None


def test_escolher_modelo_desempata_pela_latencia():
    empate = {
        "a/x": {"taxa_acerto": 1.0, "custo_por_acerto": 0.001, "latencia_mediana_ms": 3000},
        "b/x": {"taxa_acerto": 1.0, "custo_por_acerto": 0.001, "latencia_mediana_ms": 2000},
    }
    assert avaliar.escolher_modelo(empate, {}) == "b/x"
    assert avaliar.escolher_modelo(RESUMO_FIXO, {"custo_maximo_por_acerto": 0.0001}) is None


# ---------- missão 2: o benchmark gravado ----------

def _ler_banco():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-6/bench.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("benchmark",) in tabelas, "A tabela lab.benchmark não existe. Rode: uv run aula-1-6/bench.py"
        cur = con.execute("SELECT * FROM lab.benchmark")
        nomes = [d[0] for d in cur.description]
        linhas = [dict(zip(nomes, r)) for r in cur.fetchall()]
    finally:
        con.close()
    for l in linhas:
        l["gabarito"] = GABARITOS[l["tarefa"]][1]
    return linhas


def test_benchmark_completo_e_sem_erro():
    linhas = _ler_banco()
    ids = {t["id"] for t in TAREFAS}
    for modelo in ("haiku", "sonnet"):
        configs = {l["config"] for l in linhas if l["modelo"] == modelo}
        assert configs, f"Não há chamadas do {modelo} em lab.benchmark. Rode: uv run aula-1-6/bench.py"
        for c in configs:
            faltando = ids - {l["tarefa"] for l in linhas if l["config"] == c}
            assert not faltando, f"Faltam tarefas em {c}: {', '.join(sorted(faltando))}. Rode o bench.py de novo."
    erros = [f"{l['config']}:{l['tarefa']}" for l in linhas if l["erro"]]
    assert not erros, f"Chamadas com erro: {', '.join(erros)}. Confira o login (claude auth status) e rode de novo."


def test_benchmark_tokens_e_duracao_positivos():
    for l in _ler_banco():
        entrada = l["input_tokens"] + l["cache_read_input_tokens"] + l["cache_creation_input_tokens"]
        onde = f"{l['config']}:{l['tarefa']}"
        assert entrada > 0 and l["output_tokens"] > 0, f"{onde} sem tokens registrados."
        assert l["duracao_api_ms"] > 0, f"{onde} sem duração de API registrada."
        assert 0 <= l["cache_creation_1h_input_tokens"] <= l["cache_creation_input_tokens"], f"{onde}: gravação de 1 h inconsistente."


# ---------- missão 3: a saída do avaliar.py ----------

def _rodar_avaliar():
    r = subprocess.run([sys.executable, str(AQUI / "avaliar.py")], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "avaliar.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    return r.stdout


def _num(txt):
    return float(txt.replace(".", "").replace(",", "."))


def test_avaliar_imprime_acertos_e_custo_por_acerto_que_batem_com_o_banco():
    saida = _rodar_avaliar()
    esperado = avaliar.resumir(_ler_banco())
    for config, r in esperado.items():
        a = re.search(r"acertos \[" + re.escape(config) + r"\]:\s*(\d+)\s*/\s*(\d+)", saida)
        assert a, f"Falta a linha 'acertos [{config}]: a/n' na saída do avaliar.py."
        assert (int(a.group(1)), int(a.group(2))) == (r["acertos"], r["n"]), (
            f"Acertos de {config} na saída ({a.group(1)}/{a.group(2)}) não batem com o banco ({r['acertos']}/{r['n']}).")
        c = re.search(r"custo por acerto \[" + re.escape(config) + r"\]:\s*(?:US\$\s*([\d.,]+)|(-))", saida)
        assert c, f"Falta a linha 'custo por acerto [{config}]: US$ 0,000137' na saída."
        if r["custo_por_acerto"] is None:
            assert c.group(2) == "-", f"{config} não teve acerto: imprima '-' no custo por acerto."
        else:
            assert c.group(1), f"{config} teve acerto: imprima o custo em US$."
            assert _num(c.group(1)) == pytest.approx(r["custo_por_acerto"], rel=0.01, abs=1e-6), (
                f"Custo por acerto de {config} impresso ({c.group(1)}) não bate com o banco "
                f"({r['custo_por_acerto']:.6f}). Some o custo de TODAS as chamadas da config, inclusive as erradas.")


def test_avaliar_escolha_bate_com_a_regra():
    saida = _rodar_avaliar()
    m = re.search(r"modelo escolhido:\s*(\S+)", saida)
    assert m, "Falta a linha final 'modelo escolhido: ...'."
    esperado = avaliar.escolher_modelo(avaliar.resumir(_ler_banco()), avaliar.REQUISITOS) or "nenhum"
    assert m.group(1) == esperado, f"A saída escolheu {m.group(1)}, mas escolher_modelo com REQUISITOS dá {esperado}."


# ---------- missão 4: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-6/RELATORIO.md (missão 4 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("resultados", "custo", "escolha"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 250, f"A seção '## {nome}' está curta demais. Escreva com os números medidos."


def test_relatorio_custo_traz_a_projecao_mensal():
    custo = _secoes().get("custo", "")
    assert re.search(r"(us\$|\$)\s*\d", custo), "A seção ## Custo deve trazer valores em US$."
    assert "mes" in custo, "A seção ## Custo deve projetar o custo por mês (100 mil tarefas por mês)."
    assert "cache" in custo, "A seção ## Custo deve comentar o peso do cache nos números medidos."
