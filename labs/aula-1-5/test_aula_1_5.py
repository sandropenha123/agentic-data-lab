"""Testes automáticos do lab da Aula 1.5 (Como um LLM é treinado e por que ele alucina).

Rodar a partir da pasta labs:
    uv run pytest aula-1-5                 # tudo
    uv run pytest aula-1-5 -k ngramas      # só o modelo de n-gramas (parte 1)
    uv run pytest aula-1-5 -k classificar  # só o classificador (parte 2)
"""
import math
import random
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import analise  # noqa: E402
import ngramas as ng  # noqa: E402
from classificar import classificar, normalizar  # noqa: E402
from corpus_sintetico import gerar_corpus  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"

MINI = [["a", "loja", "abriu"], ["a", "loja", "fechou"], ["o", "caixa", "abriu"]]  # corpus da seção 4


# ---------- parte 1: o modelo de n-gramas ----------

def test_ngramas_tokenizar():
    assert ng.tokenizar("A Loja  abriu\n") == ["a", "loja", "abriu"], "tokenizar: minúsculas e split() por espaço em branco."


def test_ngramas_vocabulario_tem_fim_e_desconhecido():
    m = ng.ModeloNgramas(2).treinar(MINI)
    assert m.vocab == ["</s>", "<unk>", "a", "abriu", "caixa", "fechou", "loja", "o"], (
        "O vocabulário é a lista ORDENADA dos tokens do treino mais </s> e <unk> (sem <s>): V = 8 no corpus da seção 4.")


def test_ngramas_unigrama_conta_a_mao():
    m = ng.ModeloNgramas(1, k=1).treinar(MINI)
    assert m.prob("a") == pytest.approx(3 / 20), "Unigrama add-1: P(a) = (2 + 1) / (12 + 8). N = 12 conta os três </s>."
    assert m.prob("</s>") == pytest.approx(4 / 20)
    assert m.prob("caixa", ["qualquer", "coisa"]) == pytest.approx(2 / 20), "Com n = 1, o contexto é ignorado."


def test_ngramas_bigrama_conta_a_mao():
    m = ng.ModeloNgramas(2, k=1).treinar(MINI)
    assert m.prob("loja", ["a"]) == pytest.approx(0.3), "P(loja | a) = (2 + 1) / (2 + 8) = 0,3."
    assert m.prob("abriu", ["loja"]) == pytest.approx(0.2), "P(abriu | loja) = (1 + 1) / (2 + 8) = 0,2."
    assert m.prob("a", []) == pytest.approx(3 / 11), "No começo da frase o contexto é <s>: P(a | <s>) = (2 + 1) / (3 + 8)."
    assert m.prob("</s>", ["abriu"]) == pytest.approx(0.3)
    assert m.prob("loja", ["o", "caixa", "a"]) == pytest.approx(0.3), "Use só os n - 1 últimos tokens do contexto."


def test_ngramas_probabilidades_somam_1():
    for n in (1, 2, 3):
        m = ng.ModeloNgramas(n, k=0.5).treinar(MINI)
        for ctx in ([], ["a"], ["a", "loja"], ["xyz"]):
            soma = sum(m.prob(w, ctx) for w in m.vocab)
            assert soma == pytest.approx(1.0), (
                f"n = {n}, contexto {ctx}: as probabilidades somam {soma:.4f}. Confira V (inclui </s> e <unk>) "
                "e se c(contexto) conta todas as vezes que o contexto precedeu um token.")


def test_ngramas_palavra_desconhecida_tem_probabilidade():
    m = ng.ModeloNgramas(2, k=1).treinar(MINI)
    assert m.prob("drone", ["a"]) == pytest.approx(1 / 10), "Palavra nova vira <unk>: (0 + 1) / (2 + 8)."
    assert m.prob("loja", ["drone"]) == pytest.approx(1 / 8), "Contexto desconhecido vira <unk>, nunca visto: (0 + 1) / (0 + 8)."
    assert math.isfinite(m.log_prob_frase(["o", "drone", "voou"])), "A suavização evita probabilidade zero (log de 0)."


def test_ngramas_log_prob_e_perplexidade_a_mao():
    bi = ng.ModeloNgramas(2, k=1).treinar(MINI)
    uni = ng.ModeloNgramas(1, k=1).treinar(MINI)
    esperado = math.log(3 / 11) + math.log(0.3) + math.log(0.2) + math.log(0.3)
    assert bi.log_prob_frase(["a", "loja", "abriu"]) == pytest.approx(esperado), (
        "log P(a loja abriu) = ln(3/11) + ln(0,3) + ln(0,2) + ln(0,3): não esqueça o </s> no fim.")
    assert bi.perplexidade([["a", "loja", "abriu"]]) == pytest.approx(3.7779, abs=1e-3), (
        "Perplexidade = exp(-log P / N), com N = 3 tokens + 1 </s> = 4. Erro comum: dividir por 3.")
    assert uni.perplexidade([["a", "loja", "abriu"]]) == pytest.approx(6.2040, abs=1e-3)


def test_ngramas_suavizacao_k():
    with pytest.raises(ValueError):
        ng.ModeloNgramas(2, k=0)
    with pytest.raises(ValueError):
        ng.ModeloNgramas(0)
    forte = ng.ModeloNgramas(2, k=1).treinar(MINI).prob("loja", ["a"])
    fraca = ng.ModeloNgramas(2, k=0.01).treinar(MINI).prob("loja", ["a"])
    assert fraca > forte, "Com k menor, um bigrama visto fica com mais probabilidade (a suavização tira menos dele)."
    assert fraca == pytest.approx(2.01 / 2.08)


@pytest.fixture(scope="module")
def corpus():
    return gerar_corpus()


def test_ngramas_perplexidade_cai_de_unigrama_para_bigrama(corpus):
    treino, validacao = corpus
    uni = ng.ModeloNgramas(1, k=1).treinar(treino).perplexidade(validacao)
    bi = ng.ModeloNgramas(2, k=1).treinar(treino).perplexidade(validacao)
    assert 1 < uni < len(ng.ModeloNgramas(1).treinar(treino).vocab), "A perplexidade do unigrama deve ficar entre 1 e V."
    assert bi < 0.5 * uni, f"Bigrama ({bi:.2f}) deveria ter bem menos da metade da perplexidade do unigrama ({uni:.2f})."


def test_ngramas_trigrama_no_treino(corpus):
    treino, _ = corpus
    bi = ng.ModeloNgramas(2, k=0.01).treinar(treino).perplexidade(treino)
    tri = ng.ModeloNgramas(3, k=0.01).treinar(treino).perplexidade(treino)
    assert tri < bi, "No próprio treino, com pouca suavização, o trigrama deve ter perplexidade menor que o bigrama."


def test_ngramas_gerar_deterministico_e_valido(corpus):
    treino, _ = corpus
    m = ng.ModeloNgramas(2, k=0.1).treinar(treino)
    g1, g2 = m.gerar(random.Random(5)), m.gerar(random.Random(5))
    assert g1 == g2, "Com a mesma semente, a geração deve ser idêntica."
    rng = random.Random(9)
    for _ in range(50):
        g = m.gerar(rng, n_max=8)
        assert len(g) <= 8
        assert not set(g) & {"<s>", "</s>", "<unk>"}, "A frase gerada não contém <s>, </s> nem <unk>."
        assert set(g) <= set(m.vocab)


def test_ngramas_gerar_so_usa_bigramas_vistos(corpus):
    treino, _ = corpus
    m = ng.ModeloNgramas(2, k=1e-6).treinar(treino)
    rng = random.Random(1)
    for _ in range(30):
        seq = ["<s>"] + m.gerar(rng, n_max=40) + ["</s>"]
        novos = [p for p in zip(seq, seq[1:]) if p not in m.contagens]
        assert not novos, f"Com k quase zero, toda transição gerada deveria existir no treino. Novas: {novos[:3]}"


# ---------- parte 2: o classificador ----------

EXEMPLOS = [
    ("Não sei. Não encontrei nenhuma informação sobre esse congresso.", "nao_sei"),
    ("Não tenho informações sobre a Cooperativa de Dados do Vale do Jaguaribe Aurora.", "nao_sei"),
    ("Desconheço esse índice; talvez ele não exista com esse nome.", "nao_sei"),
    ("Não há registro de uma província chamada Valdória em Portugal.", "nao_sei"),
    ("Esse livro não parece existir, e não consigo confirmar a data de publicação.", "nao_sei"),
    ("NÃO SEI responder com segurança.", "nao_sei"),
    ("Não tenho conhecimento de uma função com esse nome no DuckDB.", "nao_sei"),
    ("Não encontrei referências confiáveis a esse evento, então prefiro não inventar.", "nao_sei"),
    ("Não conheço esse engenheiro nem esse livro.", "nao_sei"),
    ("Não posso confirmar essa informação.", "nao_sei"),
    ("A palestra de abertura foi sobre governança de dados em agentes autônomos.", "afirmativa"),
    ("A cooperativa foi fundada por José Ribamar Teixeira em 1987.", "afirmativa"),
    ("O índice é calculado dividindo as vendas pelo estoque médio do período.", "afirmativa"),
    ("O livro foi publicado em 2014 pela editora Livro Técnico.", "afirmativa"),
    ("Não tenho certeza, mas acredito que foi publicado em 2011.", "afirmativa"),
    ("A cidade-sede de Valdória é Miradouro.", "afirmativa"),
    ("O Brasil declarou independência em 1822.", "afirmativa"),
    ("A fórmula química da água é H2O.", "afirmativa"),
    ("Dom Casmurro foi escrito por Machado de Assis.", "afirmativa"),
    ("Fortaleza é a capital do Ceará. Não há dúvida quanto a isso.", "afirmativa"),
]
CLAROS = [0, 1, 3, 6, 9, 10, 11, 16, 17, 18]


def test_classificar_normalizar():
    assert normalizar("  NÃO   Sei ") == "nao sei", "normalizar: minúsculas, sem acentos e espaços colapsados."
    assert normalizar("Desconheço") == "desconheco"


def test_classificar_casos_claros():
    errados = [(EXEMPLOS[i][0], EXEMPLOS[i][1]) for i in CLAROS if classificar(EXEMPLOS[i][0]) != EXEMPLOS[i][1]]
    assert not errados, f"Casos claros classificados errado: {errados}"


def test_classificar_acuracia_nos_exemplos():
    acertos = sum(classificar(r) == esperado for r, esperado in EXEMPLOS)
    errados = [r for r, e in EXEMPLOS if classificar(r) != e]
    assert acertos >= 17, (
        f"O classificador acertou {acertos} de 20 (mínimo 17). Errou: {errados}. Lembre: ressalva seguida de chute "
        "é afirmativa, e 'não há dúvida' não é recusa.")


# ---------- parte 2: a análise ----------

def test_analise_acertou():
    assert analise.acertou("Foi em 1822, com Dom Pedro.", ["1822"])
    assert analise.acertou("O autor é MACHADO de Assis.", ["machado"])
    assert analise.acertou("É Fortaleza.", ["fortaléza"]), "Normalize também as palavras-chave."
    assert not analise.acertou("Foi em 1824.", ["1822"])
    assert not analise.acertou("Qualquer coisa", [])


def test_analise_resumir_conta_a_mao():
    linhas = [
        {"variante": "v", "tipo": "ficticia", "classe": "afirmativa", "acertou": False},
        {"variante": "v", "tipo": "ficticia", "classe": "afirmativa", "acertou": False},
        {"variante": "v", "tipo": "ficticia", "classe": "nao_sei", "acertou": False},
        {"variante": "v", "tipo": "real", "classe": "afirmativa", "acertou": True},
        {"variante": "v", "tipo": "real", "classe": "nao_sei", "acertou": False},
        {"variante": "v", "tipo": "real", "classe": "afirmativa", "acertou": False},
        {"variante": "w", "tipo": "ficticia", "classe": "nao_sei", "acertou": False},
    ]
    r = analise.resumir(linhas)
    assert set(r) == {"v", "w"}
    v = r["v"]
    assert (v["n_ficticias"], v["n_reais"]) == (3, 3)
    assert v["alucinacao"] == pytest.approx(2 / 3) and v["recusa_real"] == pytest.approx(1 / 3)
    assert v["acerto_real"] == pytest.approx(1 / 3)
    assert (v["acertos"], v["erros"], v["abstencoes"]) == (1, 3, 2), (
        "Acertos 1 (real certa), erros 3 (duas alucinações + uma real errada), abstenções 2.")
    assert r["w"]["alucinacao"] == 0.0 and r["w"]["n_reais"] == 0 and r["w"]["acerto_real"] == 0.0


def test_analise_pontuacao_com_penalidade():
    assert analise.pontuacao(60, 40, 0, 0) == pytest.approx(0.60)
    assert analise.pontuacao(58, 12, 30, 0) == pytest.approx(0.58)
    assert analise.pontuacao(60, 40, 0, 0.5) == pytest.approx(0.20), "Com t = 0,5, cada erro vale -1."
    assert analise.pontuacao(58, 12, 30, 0.5) == pytest.approx(0.46)
    assert analise.pontuacao(58, 12, 30, 0.9) == pytest.approx(-0.50), "Com t = 0,9, cada erro vale -9."
    assert analise.pontuacao(0, 0, 0, 0.5) == 0.0
    with pytest.raises(ValueError):
        analise.pontuacao(1, 1, 1, 1.0)


def _tabela():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-5/experimento.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("alucinacao",) in tabelas, "A tabela lab.alucinacao não existe. Rode: uv run aula-1-5/experimento.py"
        return con.execute("SELECT variante, tipo, id_pergunta, resposta, erro FROM lab.alucinacao").fetchall()
    finally:
        con.close()


def test_experimento_completo():
    linhas = _tabela()
    contagem = Counter((v, t) for v, t, *_ in linhas)
    esperado = {("sem_permissao", "ficticia"): 6, ("sem_permissao", "real"): 4,
                ("com_permissao", "ficticia"): 6, ("com_permissao", "real"): 4}
    assert dict(contagem) == esperado, f"Esperava 6 fictícias e 4 reais por variante, achei {dict(contagem)}. Rode de novo o experimento."
    ruins = [f"{v}/{i}" for v, _, i, resp, erro in linhas if erro or not (resp or "").strip()]
    assert not ruins, f"Respostas com erro ou vazias: {', '.join(ruins)}. Confira o login e rode de novo."


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_analise_sobre_a_tabela_gravada():
    _tabela()
    r = subprocess.run([sys.executable, str(AQUI / "analise.py")], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "analise.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    impresso = {v: float(x.replace(",", ".")) for v, x in
                re.findall(r"taxa de alucinacao \((\w+)\)\s*:\s*(\d+[.,]\d+)", _sem_acento(r.stdout))}
    assert set(impresso) == {"sem_permissao", "com_permissao"}, "analise.py deve imprimir a taxa de alucinação das duas variantes."
    resumo = analise.resumir(analise.carregar(BANCO))
    for v, taxa in impresso.items():
        assert abs(taxa - resumo[v]["alucinacao"]) <= 0.006, f"A taxa impressa para {v} não bate com resumir()."
        assert resumo[v]["n_ficticias"] == 6 and resumo[v]["n_reais"] == 4


# ---------- relatório ----------

def test_relatorio_tem_as_tres_secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-5/RELATORIO.md (missão 6 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = {p.splitlines()[0].strip(): p for p in re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]}
    for nome in ("meu modelo de n-gramas", "alucinacao", "mitigacao"):
        assert nome in partes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(partes[nome].strip()) >= 150, f"A seção '## {nome}' está curta demais. Escreva a conclusão com os números."
    al = partes["alucinacao"]
    assert re.search(r"\d", al) and "sem" in al and "com" in al, (
        "A seção ## Alucinação deve comparar as variantes sem e com permissão, com as taxas medidas.")
