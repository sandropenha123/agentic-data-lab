"""Testes automáticos do lab da Aula 1.1 (Tokens e tokenização).

Rodar a partir da pasta labs:
    uv run pytest aula-1-1            # tudo
    uv run pytest aula-1-1 -k bpe     # só o seu tokenizador (missão 1)
"""
import functools
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpe  # noqa: E402
from textos import PROSA_EN, PROSA_PT, TEXTOS  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
CORPUS = (AQUI / "corpus_pt.txt").read_text(encoding="utf-8").replace("_", " ")
COMPARAR = AQUI / "comparar.py"
RELATORIO = AQUI / "RELATORIO.md"

CORPUS_AULA = "caixa " * 6 + "baixo " * 5 + "baixa " * 4 + "faixa " * 3 + "caixote " * 2
JUNCOES_AULA = [("a", "i"), ("ai", "x"), ("a", "_"), ("aix", "a_"), ("aix", "o"), ("c", "aixa_")]


@functools.lru_cache(maxsize=1)
def _treino_corpus():
    inicio = time.perf_counter()
    juncoes = bpe.treinar(CORPUS, 300)
    return juncoes, time.perf_counter() - inicio


# ---------- missão 1: o seu BPE ----------

def test_bpe_aprende_as_juncoes_do_exemplo_da_aula():
    assert bpe.treinar(CORPUS_AULA, 6) == JUNCOES_AULA, (
        "As 6 junções devem ser exatamente as da seção 5 do texto. Confira a contagem ponderada pela frequência "
        "e o desempate (menor par na comparação de tuplas).")


def test_bpe_desempata_pelo_menor_par():
    # Todos os pares valem 1. O primeiro encontrado é ("x", "y"), mas o menor é ("a", "b").
    assert bpe.treinar("xy ab", 1) == [("a", "b")], (
        "Em empate, vence o menor par na comparação de tuplas, e não o primeiro encontrado "
        "(cuidado com Counter.most_common).")


def test_bpe_codifica_palavras_novas_como_na_aula():
    assert bpe.codificar("faixote eixo taxa", JUNCOES_AULA) == [
        "f", "aixo", "t", "e", "_", "e", "i", "x", "o", "_", "t", "a", "x", "a_"]
    assert bpe.codificar("caixa baixa", JUNCOES_AULA) == ["caixa_", "b", "aixa_"]


def test_bpe_aceita_caractere_nunca_visto():
    assert bpe.codificar("caixão", JUNCOES_AULA) == ["c", "aix", "ã", "o", "_"]


def test_bpe_substitui_sem_sobreposicao():
    assert bpe.treinar("aaa", 1) == [("a", "a")]
    assert bpe.codificar("aaa", [("a", "a")]) == ["aa", "a", "_"]


def test_bpe_para_quando_acabam_os_pares():
    assert bpe.treinar("ab", 10) == [("a", "b"), ("ab", "_")], "O treino deve parar quando não houver mais pares."


@pytest.mark.parametrize("texto", [PROSA_PT, PROSA_EN, "Olá,   mundo!\n\nOs dados chegaram.", "ação, coração; €100 e 📊"])
def test_bpe_ida_e_volta(texto):
    juncoes, _ = _treino_corpus()
    assert bpe.decodificar(bpe.codificar(texto, juncoes)) == " ".join(texto.split()), (
        "decodificar(codificar(t)) deve devolver o texto com os espaços normalizados.")


def test_bpe_fertilidade():
    assert bpe.fertilidade("caixa baixa", JUNCOES_AULA) == pytest.approx(1.5)
    assert bpe.fertilidade("", JUNCOES_AULA) == 0.0


def test_bpe_comprime_o_corpus_e_treina_rapido():
    juncoes, segundos = _treino_corpus()
    assert len(juncoes) == 300
    assert segundos < 60, f"O treino de 300 junções levou {segundos:.0f} s. Trabalhe com palavras distintas e frequências."
    base = sum(len(p) + 1 for p in CORPUS.split())
    tokens = len(bpe.codificar(CORPUS, juncoes))
    assert 1 - tokens / base >= 0.45, f"Compressão de {1 - tokens / base:.0%}; com 300 junções, esperava pelo menos 45%."


def test_bpe_treinado_em_portugues_favorece_o_portugues():
    juncoes, _ = _treino_corpus()
    assert bpe.fertilidade(PROSA_PT, juncoes) < bpe.fertilidade(PROSA_EN, juncoes), (
        "Treinado em português, o seu BPE deveria gastar menos tokens por palavra em português do que em inglês.")


# ---------- missão 3: medições do Claude ----------

def _medicoes():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-1/medir_claude.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("tokens_claude",) in tabelas, "A tabela lab.tokens_claude não existe. Rode: uv run aula-1-1/medir_claude.py"
        linhas = con.execute("SELECT variante, tokens_entrada, tokens_conteudo, erro FROM lab.tokens_claude").fetchall()
    finally:
        con.close()
    return {v: (e, c, err) for v, e, c, err in linhas}


def test_claude_medicoes_completas_e_sem_erro():
    m = _medicoes()
    faltando = ({"base"} | set(TEXTOS)) - set(m)
    assert not faltando, f"Faltam medições: {', '.join(sorted(faltando))}. Rode de novo: uv run aula-1-1/medir_claude.py"
    erros = [v for v, (_, _, err) in m.items() if err]
    assert not erros, f"Medições com erro: {', '.join(erros)}. Confira o login (claude auth status --text) e rode de novo."


def test_claude_tokens_de_conteudo_positivos():
    m = _medicoes()
    assert m["base"][0] > 0, "A chamada base não registrou tokens de entrada."
    ruins = [v for v in TEXTOS if not (m.get(v, (0, 0, True))[1] or 0) > 0]
    assert not ruins, f"Tokens do texto (entrada - base) devem ser positivos: {', '.join(ruins)}."


# ---------- missão 4: comparar.py ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def _rodar_comparar():
    assert COMPARAR.exists(), "Crie labs/aula-1-1/comparar.py com o Claude Code (missão 4 do LAB.md)."
    r = subprocess.run([sys.executable, str(COMPARAR)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=180, cwd=str(AQUI))
    assert r.returncode == 0, "comparar.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    return r.stdout


def test_comparar_mostra_os_seis_textos():
    saida = _rodar_comparar().lower()
    faltando = [v for v in TEXTOS if v not in saida]
    assert not faltando, f"comparar.py deve mostrar uma linha para cada texto. Faltam: {', '.join(faltando)}."


def test_comparar_razao_pt_en_bate_com_o_banco():
    saida = _sem_acento(_rodar_comparar())
    achado = re.search(r"razao\s*pt/en\s*\(claude\)\s*:\s*(\d+[.,]\d+)", saida)
    assert achado, "comparar.py deve imprimir uma linha exatamente no formato 'razão pt/en (Claude): 1,23'."
    razao = float(achado.group(1).replace(",", "."))
    m = _medicoes()
    esperado = m["prosa-pt"][1] / m["prosa-en"][1]
    assert abs(razao - esperado) <= 0.011, (
        f"A razão impressa ({razao:.2f}) não bate com o banco ({esperado:.2f}): use tokens_conteudo de prosa-pt ÷ prosa-en.")


# ---------- missão 5: relatório ----------

def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-1/RELATORIO.md (missão 5 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("meu tokenizador", "claude", "custo"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 150, f"A seção '## {nome}' está curta demais. Escreva a conclusão com os números."


def test_relatorio_custo_tem_valores_dos_dois_modelos():
    custo = _secoes().get("custo", "")
    assert "haiku" in custo and "opus" in custo, "A seção ## Custo deve trazer a conta no Haiku 5.5 e no Opus 5.5."
    assert re.search(r"(us\$|\$)\s*\d", custo), "A seção ## Custo deve trazer os valores em US$."
