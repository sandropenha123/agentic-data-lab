"""Testes automáticos do lab da Aula 1.2 (Embeddings: significado como coordenadas).

Rodar a partir da pasta labs:
    uv run pytest aula-1-2                  # tudo
    uv run pytest aula-1-2 -k vetores       # só a missão 1
    uv run pytest aula-1-2 -k embeddings    # só a missão 2
"""
import functools
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import duckdb
import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import buscar  # noqa: E402
import embeddings  # noqa: E402
import vetores  # noqa: E402
from gerar_corpus import BASE_BUSCA, CATEGORIAS, gerar_frases  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"
JANELA, K = 2, 8
CATEGORIA_DE = {p: c for c, ps in CATEGORIAS.items() for p in ps}
CATEGORIA_FRASE = {i: c for i, c, _ in BASE_BUSCA}
FRASE = {i: f for i, _, f in BASE_BUSCA}

# A matriz de contagens do exemplo resolvido da seção 6 (linhas: banana, uva, notebook, celular;
# colunas: madura, doce, bateria, tela, comprei).
CONTAGENS_AULA = np.array([[4, 3, 0, 0, 5],
                           [2, 4, 0, 0, 4],
                           [0, 0, 5, 3, 6],
                           [0, 0, 4, 4, 5]], dtype=float)


@functools.lru_cache(maxsize=1)
def _treino():
    """Treina com as funções do aluno, como o gravar_duckdb.py faz."""
    frases = [f for f, _ in gerar_frases()]
    vocab, m = embeddings.coocorrencia(frases, JANELA)
    x = embeddings.reduzir(embeddings.ppmi(m), K)
    return vocab, np.asarray(x, dtype=float)


# ---------- missão 1: vetores.py ----------

def test_vetores_norma_e_normalizar():
    assert vetores.norma([3, 4]) == pytest.approx(5.0)
    assert vetores.norma(np.array([4.0, 0.0, 1.0])) == pytest.approx(17 ** 0.5)
    assert np.allclose(vetores.normalizar([3, 4]), [0.6, 0.8])
    m = vetores.normalizar(np.array([[3.0, 4.0], [0.0, 2.0]]))
    assert np.allclose(m, [[0.6, 0.8], [0.0, 1.0]]), "Com uma matriz, normalizar() deve normalizar CADA LINHA."


def test_vetores_normalizar_vetor_nulo_sem_nan():
    with np.errstate(all="raise"):
        try:
            v = vetores.normalizar([0.0, 0.0, 0.0])
            m = vetores.normalizar(np.array([[0.0, 0.0], [1.0, 1.0]]))
        except FloatingPointError:
            pytest.fail("normalizar() dividiu por zero. Trate o vetor (ou a linha) nulo antes de dividir.")
    assert np.allclose(v, 0) and not np.isnan(v).any(), "Vetor nulo deve continuar nulo, sem NaN."
    assert np.allclose(m[0], 0) and np.allclose(m[1], [2 ** -0.5, 2 ** -0.5])


def test_vetores_cosseno_exemplo_da_aula():
    banana, uva, notebook = [4, 0, 1], [3, 0, 2], [0, 5, 1]
    assert vetores.cosseno(banana, uva) == pytest.approx(0.9417, abs=1e-4)
    assert vetores.cosseno(banana, notebook) == pytest.approx(0.0476, abs=1e-4)
    # mesmo sentido, comprimento 10 vezes maior: o cosseno não muda
    assert vetores.cosseno([40, 0, 10], uva) == pytest.approx(0.9417, abs=1e-4)
    assert vetores.cosseno([1, 0], [-1, 0]) == pytest.approx(-1.0)


def test_vetores_cosseno_vetor_nulo_da_zero():
    r = vetores.cosseno([0, 0, 0], [1, 2, 3])
    assert r == 0.0 and not np.isnan(r), "Com um vetor nulo, cosseno() deve devolver 0.0, e não NaN."


def test_vetores_matriz_cosseno():
    a = np.array([[4, 0, 1], [0, 5, 1], [0, 0, 0]], dtype=float)
    b = np.array([[3, 0, 2], [0, 1, 0]], dtype=float)
    r = np.asarray(vetores.matriz_cosseno(a, b))
    assert r.shape == (3, 2), f"O resultado deve ter formato (linhas de A, linhas de B) = (3, 2), veio {r.shape}."
    esperado = [[vetores.cosseno(x, y) for y in b] for x in a]
    assert np.allclose(r, esperado, atol=1e-9), "matriz_cosseno()[i, j] deve ser igual a cosseno(A[i], B[j])."
    assert not np.isnan(r).any(), "Linhas nulas devem dar 0.0, sem NaN."


def test_vetores_top_k_ordem_e_empate():
    assert vetores.top_k([0.2, 0.9, 0.5, 0.9], 3) == [1, 3, 2], (
        "top_k() deve ir da MAIOR para a menor pontuação e, em empate, pôr o menor índice primeiro.")
    assert vetores.top_k(np.array([0.1, 0.3]), 5) == [1, 0], "Com k maior que a lista, devolva todos os índices."
    assert all(type(i) is int for i in vetores.top_k([0.5, 0.1], 2)), "Devolva int do Python (int(i))."


# ---------- missão 2: embeddings.py ----------

def test_embeddings_coocorrencia_exemplo_pequeno():
    vocab, m = embeddings.coocorrencia(["banana madura doce", "uva madura"], janela=1)
    assert vocab == ["banana", "doce", "madura", "uva"], "vocab deve ser a lista ORDENADA das palavras."
    esperado = [[0, 0, 1, 0],
                [0, 0, 1, 0],
                [1, 1, 0, 1],
                [0, 0, 1, 0]]
    assert np.array_equal(np.asarray(m), esperado), f"Matriz errada para janela=1:\n{np.asarray(m)}"
    _, m2 = embeddings.coocorrencia(["banana madura doce"], janela=2)
    assert m2[0, 1] == 1, "Com janela=2, banana e doce (duas posições de distância) devem contar 1."


def test_embeddings_coocorrencia_nao_atravessa_frases():
    vocab, m = embeddings.coocorrencia(["banana madura", "uva doce"], janela=2)
    m = np.asarray(m)
    i, j = vocab.index("madura"), vocab.index("uva")
    assert m[i, j] == 0, ("A contagem atravessou a fronteira entre frases: 'madura' (fim da 1a frase) "
                          "não pode contar com 'uva' (começo da 2a). Conte frase por frase.")
    assert np.array_equal(m, m.T), "A matriz de coocorrência deve ser simétrica."
    assert np.all(np.diag(m) == 0), "Uma posição não conta com ela mesma: a diagonal deve ser zero aqui."


def test_embeddings_coocorrencia_ignora_stopwords():
    vocab, m = embeddings.coocorrencia(["a banana e a uva"], janela=1)
    assert vocab == ["banana", "uva"], "Use tokenizar(): as stopwords saem antes de contar."
    assert np.asarray(m)[0, 1] == 1, "Sem as stopwords, banana e uva ficam vizinhas (distância 1)."


def test_embeddings_ppmi_exemplo_da_aula():
    p = np.asarray(embeddings.ppmi(CONTAGENS_AULA))
    assert p.shape == (4, 5), "ppmi() deve devolver o mesmo formato da entrada (funciona para matriz retangular)."
    assert p[0, 0] == pytest.approx(np.log2(4 * 49 / (12 * 6)), abs=1e-6), (
        "PPMI(banana, madura) deveria ser log2(4 × 49 / (12 × 6)) ≈ 1,445. Confira total, soma da linha e da coluna.")
    assert p[1, 1] == pytest.approx(1.485, abs=1e-3)
    assert p[0, 4] == pytest.approx(0.030, abs=1e-3), "banana com comprei: razão 1,02, PMI ≈ 0,03."
    assert p[1, 4] == 0.0, "uva com comprei tem PMI negativo (razão 0,98): a PPMI zera."


def test_embeddings_ppmi_sem_nan_e_sem_negativos():
    m = np.array([[2, 0, 1], [0, 0, 0], [1, 0, 3]], dtype=float)  # uma linha e uma coluna inteiras de zeros
    with np.errstate(all="ignore"):
        p = np.asarray(embeddings.ppmi(m))
    assert np.isfinite(p).all(), "ppmi() gerou NaN ou infinito: células com contagem 0 devem valer 0."
    assert (p >= 0).all(), "PPMI nunca é negativa: use max(0, PMI)."
    assert (p[m == 0] == 0).all(), "Onde a contagem é 0, a PPMI deve ser 0."


def test_embeddings_reduzir_formato_e_conteudo():
    p = np.asarray(embeddings.ppmi(CONTAGENS_AULA))
    x = np.asarray(embeddings.reduzir(p, 2))
    assert x.shape == (4, 2), f"reduzir(matriz 4x5, 2) deve ter formato (4, 2), veio {x.shape}."
    u, s, _ = np.linalg.svd(p, full_matrices=False)
    esperado = (u[:, :2] * s[:2]) @ (u[:, :2] * s[:2]).T  # não depende dos sinais
    assert np.allclose(x @ x.T, esperado, atol=1e-6), (
        "Os vetores devem ser U[:, :k] multiplicado por S[:k]. Esqueceu de multiplicar por S? Usou Vt no lugar de U?")
    cheio = np.asarray(embeddings.reduzir(p, 4))
    assert np.allclose(cheio @ cheio.T, p @ p.T, atol=1e-6), "Com k igual ao posto, nada se perde: X Xᵀ = M Mᵀ."


def test_embeddings_vizinhos_contrato():
    vocab = ["banana", "notebook", "pera", "uva"]
    vet = np.array([[1.0, 0.1], [0.0, 1.0], [0.9, 0.1], [0.9, 0.1]])
    viz = embeddings.vizinhos("banana", vocab, vet, 2)
    assert [w for w, _ in viz] == ["pera", "uva"], (
        "vizinhos() deve excluir a própria palavra, ordenar pelo cosseno e desempatar em ordem alfabética.")
    assert viz[0][1] == pytest.approx(vetores.cosseno([1, 0.1], [0.9, 0.1]))
    with pytest.raises(KeyError):
        embeddings.vizinhos("pitaya", vocab, vet, 2)


def test_embeddings_vetor_frase_media_normalizada():
    vocab = ["banana", "notebook", "uva"]
    vet = np.array([[10.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    v = np.asarray(embeddings.vetor_frase("A banana e a uva", vocab, vet))
    assert np.allclose(v, [2 ** -0.5, 2 ** -0.5]), (
        f"Esperado [0,707, 0,707], veio {np.round(v, 3)}. Normalize o vetor de cada palavra ANTES da média "
        "(senão a banana, com vetor 10 vezes mais longo, domina a frase) e normalize a média no fim.")
    v2 = np.asarray(embeddings.vetor_frase("banana pitaya", vocab, vet))
    assert np.allclose(v2, [1, 0]), "Palavras fora do vocabulário devem ser ignoradas."
    v3 = np.asarray(embeddings.vetor_frase("pitaya 4471", vocab, vet))
    assert v3.shape == (2,) and np.allclose(v3, 0) and not np.isnan(v3).any(), (
        "Sem nenhuma palavra conhecida, devolva zeros com vetores.shape[1] posições, sem NaN.")


def test_embeddings_vizinhos_de_banana_sao_frutas():
    vocab, x = _treino()
    viz = [w for w, _ in embeddings.vizinhos("banana", vocab, x, 5)]
    fora = [w for w in viz if CATEGORIA_DE.get(w) != "frutas"]
    assert not fora, (f"Os 5 vizinhos de banana deveriam ser as outras 5 frutas; vieram {viz}. "
                      "Confira coocorrencia (janela, frases separadas), ppmi e reduzir.")


def test_embeddings_categorias_se_separam():
    vocab, x = _treino()
    def sim(a, b):
        return vetores.cosseno(x[vocab.index(a)], x[vocab.index(b)])
    assert sim("banana", "maçã") > sim("banana", "notebook") + 0.5, (
        f"sim(banana, maçã) = {sim('banana', 'maçã'):.2f} deveria ser bem maior que "
        f"sim(banana, notebook) = {sim('banana', 'notebook'):.2f}.")
    erradas = []
    palavras = list(CATEGORIA_DE)
    for p in palavras:
        outras = [q for q in palavras if q != p]
        mais_perto = max(outras, key=lambda q: sim(p, q))
        if CATEGORIA_DE[mais_perto] != CATEGORIA_DE[p]:
            erradas.append(f"{p} -> {mais_perto}")
    assert not erradas, f"A palavra mais próxima deveria ser da mesma categoria: {', '.join(erradas)}."


# ---------- missão 3: gravar_duckdb.py ----------

def _con():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode: uv run aula-1-2/gravar_duckdb.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    tabelas = {t for (t,) in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'lab'").fetchall()}
    faltam = {"palavras_vetores", "frases_vetores"} - tabelas
    if faltam:
        con.close()
        pytest.fail(f"Faltam as tabelas {sorted(faltam)} no schema lab. Rode: uv run aula-1-2/gravar_duckdb.py")
    return con


def test_duckdb_tabelas_gravadas():
    con = _con()
    try:
        vocab, _ = _treino()
        n = con.execute("SELECT count(*) FROM lab.palavras_vetores").fetchone()[0]
        assert n == len(vocab), f"lab.palavras_vetores tem {n} linhas; esperado {len(vocab)}. Rode gravar_duckdb.py de novo."
        tipo = con.execute("SELECT typeof(vetor) FROM lab.palavras_vetores LIMIT 1").fetchone()[0]
        assert tipo == f"FLOAT[{K}]", f"A coluna vetor deveria ser FLOAT[{K}], veio {tipo}."
        linhas = con.execute("SELECT id, vetor FROM lab.frases_vetores ORDER BY id").fetchall()
        assert [i for i, _ in linhas] == list(FRASE), "lab.frases_vetores deve ter as 40 frases da BASE_BUSCA."
        normas = [np.linalg.norm(np.array(v, dtype=float)) for _, v in linhas]
        assert np.allclose(normas, 1.0, atol=1e-4), "Os vetores de frase gravados deveriam ter norma 1 (vetor_frase normaliza)."
    finally:
        con.close()


# ---------- missão 4: buscar.py ----------

def _consulta(con, texto):
    vocab, vet = buscar.carregar_palavras(con)
    return embeddings.vetor_frase(texto, vocab, vet)


def test_buscar_carregar_palavras():
    con = _con()
    try:
        vocab, vet = buscar.carregar_palavras(con)
    finally:
        con.close()
    assert vocab == sorted(vocab) and len(vocab) == len(_treino()[0]), "Devolva as palavras em ordem alfabética."
    vet = np.asarray(vet)
    assert vet.shape == (len(vocab), K), f"vetores deveria ter formato ({len(vocab)}, {K}), veio {vet.shape}."


def test_buscar_sql_formato_e_ordem():
    con = _con()
    try:
        r = buscar.buscar_sql(con, _consulta(con, "bateria do celular"), 5)
    finally:
        con.close()
    assert len(r) == 5, f"buscar_sql(..., 5) deve devolver 5 resultados, veio {len(r)}."
    assert all(type(i) is int and type(f) is str and type(s) is float for i, f, s in r), (
        "Cada resultado deve ser (id: int, frase: str, similaridade: float).")
    sims = [s for _, _, s in r]
    assert sims == sorted(sims, reverse=True), "Ordene da MAIOR para a menor similaridade (ORDER BY sim DESC)."


@pytest.mark.parametrize("texto", ["uva doce", "bateria do celular", "praia em Recife", "café quente", "gelado no copo"])
def test_buscar_sql_igual_ao_numpy(texto):
    con = _con()
    try:
        q = _consulta(con, texto)
        r = buscar.buscar_sql(con, q, 5)
        linhas = con.execute("SELECT id, vetor FROM lab.frases_vetores ORDER BY id").fetchall()
    finally:
        con.close()
    ids = [i for i, _ in linhas]
    sims = np.asarray(vetores.matriz_cosseno(np.atleast_2d(q), np.array([v for _, v in linhas], dtype=float)))[0]
    esperado = [ids[j] for j in vetores.top_k(sims, 5)]
    obtido = [i for i, _, _ in r]
    for pos, (a, b) in enumerate(zip(obtido, esperado)):
        if a != b:  # só aceita troca de posição em empate (diferença de arredondamento do FLOAT)
            assert abs(sims[ids.index(a)] - sims[ids.index(b)]) < 1e-5, (
                f"'{texto}': o SQL devolveu {obtido}, o NumPy {esperado}. Confira array_cosine_similarity e o ORDER BY.")
    for i, _, s in r:
        assert s == pytest.approx(sims[ids.index(i)], abs=1e-4), f"Similaridade do id {i} difere entre SQL e NumPy."


def test_buscar_vetor_nulo_devolve_lista_vazia():
    con = _con()
    try:
        q = _consulta(con, "pitaya 4471")
        r = buscar.buscar_sql(con, q, 5)
    finally:
        con.close()
    assert r == [], ("Consulta sem nenhuma palavra conhecida vira vetor nulo: devolva []. "
                     "(No DuckDB, o cosseno com vetor nulo não dá 0: confira na seção 12.)")


def test_buscar_generaliza_uva_doce():
    con = _con()
    try:
        r = buscar.buscar_sql(con, _consulta(con, "uva doce"), 5)
    finally:
        con.close()
    ids = [i for i, _, _ in r]
    erradas = [FRASE[i] for i in ids if CATEGORIA_FRASE[i] != "frutas"]
    assert len(ids) == 5 and not erradas, f"As 5 primeiras para 'uva doce' deveriam ser de fruta; vieram fora: {erradas}."
    sem_palavra = [FRASE[i] for i in ids if not {"uva", "doce"} & set(embeddings.tokenizar(FRASE[i]))]
    assert sem_palavra, "Pelo menos uma frase sem 'uva' nem 'doce' deveria aparecer: é a busca por significado."


def test_buscar_linha_de_comando():
    con = _con()
    con.close()
    r = subprocess.run([sys.executable, str(AQUI / "buscar.py"), "café", "quente"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60, cwd=str(AQUI))
    assert r.returncode == 0, "buscar.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    assert "1." in r.stdout, "buscar.py deveria listar os resultados numerados."


# ---------- missão 5: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-2/RELATORIO.md (missão 5 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("vizinhos", "busca", "limites"):
        assert nome in secoes, f"Falta a seção '## {nome.capitalize()}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais. Escreva com os números que você viu."


def test_relatorio_limites_cita_casos_concretos():
    limites = _secoes().get("limites", "")
    casos = ["negacao", "nao ", "antonim", "quente", "vocabulario", "pitaya", "numero", "hibrida", "lexical", "vies"]
    achados = [c for c in casos if c in limites]
    assert len(achados) >= 2, ("A seção ## Limites deve discutir pelo menos dois casos concretos que você testou "
                               "(negação, antônimos, palavra fora do vocabulário, números, busca híbrida...).")
