"""Testes automáticos do lab da Aula 1.3 (Dentro do transformer: atenção).

Rodar a partir da pasta labs:
    uv run pytest aula-1-3                              # tudo
    uv run pytest aula-1-3 -k "softmax or mascara"      # missão 1
    uv run pytest aula-1-3 -k atencao                   # missão 2
    uv run pytest aula-1-3 -k "posicional or cabecas"   # missão 3
    uv run pytest aula-1-3 -k "cache or bloco"          # missão 4
"""
import re
import sys
import unicodedata
from pathlib import Path

import duckdb
import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import atencao as at  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"

# O exemplo resolvido da seção 5: "sentei no banco", d = 2.
Q_AULA = np.array([[1, 0], [0, 1], [2, 1]], dtype=float)
K_AULA = np.array([[1, 1], [0, 1], [1, 0]], dtype=float)
V_AULA = np.array([[1, 0], [0, 0], [0.5, 0.5]], dtype=float)


def _aleatorio(*formato, semente=0):
    return np.random.default_rng(semente).standard_normal(formato)


def _pesos_mc(d, semente):
    rng = np.random.default_rng(semente)
    return [rng.standard_normal((d, d)) * 0.5 for _ in range(4)]


# ---------- missão 1: softmax e máscara ----------

def test_softmax_valores_a_mao():
    assert np.allclose(at.softmax([1, 2, 3]), [0.0900, 0.2447, 0.6652], atol=1e-4)
    m = np.asarray(at.softmax(np.array([[1.0, 2.0, 3.0], [0.0, 0.0, 0.0]])))
    assert m.shape == (2, 3)
    assert np.allclose(m.sum(axis=1), 1.0), "Cada LINHA deve somar 1: aplique a softmax ao longo do último eixo."
    assert np.allclose(m[1], 1 / 3)


def test_softmax_estavel_com_valores_grandes():
    with np.errstate(over="raise", invalid="raise"):
        try:
            r = np.asarray(at.softmax([1000.0, 1001.0, 1002.0]))
        except FloatingPointError:
            pytest.fail("exp(1000) estourou. Subtraia o máximo de cada linha antes do exp (seção 6).")
    assert np.allclose(r, at.softmax([0.0, 1.0, 2.0])), "softmax(x) e softmax(x - c) devem ser iguais."
    assert np.isfinite(r).all()


def test_softmax_menos_infinito_vira_zero():
    r = np.asarray(at.softmax([0.0, -np.inf, 0.0]))
    assert np.allclose(r, [0.5, 0.0, 0.5]) and not np.isnan(r).any(), "Uma nota -inf deve virar peso 0, sem NaN."


def test_mascara_causal_formato_e_valores():
    m = np.asarray(at.mascara_causal(3))
    assert m.dtype == bool, "A máscara deve ser booleana (True = pode olhar)."
    assert np.array_equal(m, [[True, False, False], [True, True, False], [True, True, True]]), (
        "mascara[i, j] deve ser True quando j <= i: cada posição olha para si e para o passado.")
    assert np.asarray(at.mascara_causal(1)).shape == (1, 1)


# ---------- missão 2: atenção ----------

def test_atencao_exemplo_da_aula():
    saida, pesos = at.atencao(Q_AULA, K_AULA, V_AULA, at.mascara_causal(3))
    pesos, saida = np.asarray(pesos), np.asarray(saida)
    assert np.allclose(pesos[2], [0.576, 0.140, 0.284], atol=1e-3), (
        f"Pesos de 'banco' deveriam ser [0,576; 0,140; 0,284], vieram {np.round(pesos[2], 3)}. "
        "Confira Q @ K.T, a divisão por √2 e a softmax por linha.")
    assert np.allclose(saida[2], [0.718, 0.142], atol=1e-3), "A saída de 'banco' deveria ser [0,718; 0,142] (pesos @ V)."
    assert np.allclose(pesos[0], [1, 0, 0]) and np.allclose(pesos[1], [0.5, 0.5, 0], atol=1e-6)


def test_atencao_divide_por_raiz_de_d():
    q = np.array([[2.0, 2.0, 2.0, 2.0]])
    k = np.array([[1.0, 1.0, 1.0, 1.0], [0.0, 0.0, 0.0, 0.0]])
    v = np.eye(2)
    _, pesos = at.atencao(q, k, v)
    # notas = [8, 0] / √4 = [4, 0]  ->  softmax ≈ [0,982; 0,018]
    assert np.allclose(np.asarray(pesos)[0], [0.9820, 0.0180], atol=1e-4), (
        "Com d = 4, as notas [8, 0] devem ser divididas por √4 = 2 antes da softmax. Esqueceu a escala?")


def test_atencao_formatos_e_linhas_somando_um():
    q, k, v = _aleatorio(4, 8, semente=1), _aleatorio(6, 8, semente=2), _aleatorio(6, 5, semente=3)
    saida, pesos = at.atencao(q, k, v)
    assert np.asarray(saida).shape == (4, 5), f"saida deve ter formato (n, d_v) = (4, 5), veio {np.asarray(saida).shape}."
    assert np.asarray(pesos).shape == (4, 6), f"pesos deve ter formato (n, m) = (4, 6), veio {np.asarray(pesos).shape}."
    assert np.allclose(np.asarray(pesos).sum(axis=1), 1.0), "Cada linha de pesos deve somar 1."


def test_atencao_com_mascara_zera_acima_da_diagonal():
    n = 5
    q, k, v = _aleatorio(n, 4, semente=4), _aleatorio(n, 4, semente=5), _aleatorio(n, 3, semente=6)
    saida, pesos = at.atencao(q, k, v, at.mascara_causal(n))
    pesos = np.asarray(pesos)
    assert np.allclose(np.triu(pesos, k=1), 0.0), "Com a máscara causal, os pesos acima da diagonal devem ser 0."
    assert np.allclose(pesos.sum(axis=1), 1.0), "Mesmo com máscara, cada linha soma 1 (a máscara entra ANTES da softmax)."
    assert np.allclose(np.asarray(saida)[0], v[0]), "A 1a posição só vê a si mesma: a saída dela é V[0]."


def test_atencao_causal_nao_vaza_o_futuro():
    n = 6
    q, k, v = _aleatorio(n, 4, semente=7), _aleatorio(n, 4, semente=8), _aleatorio(n, 4, semente=9)
    s1, _ = at.atencao(q, k, v, at.mascara_causal(n))
    k2, v2 = k.copy(), v.copy()
    k2[4:] += 10.0
    v2[4:] -= 10.0
    s2, _ = at.atencao(q, k2, v2, at.mascara_causal(n))
    assert np.allclose(np.asarray(s1)[:4], np.asarray(s2)[:4]), (
        "Mudar os tokens 4 e 5 mudou a saída das posições 0 a 3: a máscara não está bloqueando o futuro.")


# ---------- missão 3: posição e várias cabeças ----------

def test_posicional_valores_a_mao():
    pe = np.asarray(at.codificacao_posicional(3, 4))
    assert pe.shape == (3, 4), f"O formato deve ser (n, d) = (3, 4), veio {pe.shape}."
    assert np.allclose(pe[0], [0, 1, 0, 1]), "A posição 0 vale [sin 0, cos 0, ...] = [0, 1, 0, 1]."
    assert np.allclose(pe[1], [np.sin(1), np.cos(1), np.sin(0.01), np.cos(0.01)], atol=1e-6), (
        "Na posição 1 com d = 4: [sin(1), cos(1), sin(1/100), cos(1/100)]. As colunas 2i e 2i+1 usam o mesmo ângulo, "
        "com o expoente 2i/d.")


def test_posicional_depende_so_da_distancia():
    pe = np.asarray(at.codificacao_posicional(50, 16))
    assert np.all(np.abs(pe) <= 1.0 + 1e-12), "Senos e cossenos ficam entre -1 e 1."
    assert len({tuple(np.round(l, 6)) for l in pe}) == 50, "Cada posição deve ter um vetor diferente."
    assert pe[3] @ pe[5] == pytest.approx(pe[10] @ pe[12]), (
        "O produto escalar entre duas posições deve depender só da distância entre elas (seção 2).")


def test_cabecas_formatos():
    x = _aleatorio(5, 8, semente=10)
    wq, wk, wv, wo = _pesos_mc(8, 11)
    saida, pesos = at.multi_cabeca(x, wq, wk, wv, wo, 2)
    assert np.asarray(saida).shape == (5, 8), "A saída de multi_cabeca tem o formato da entrada (n, d_model)."
    assert np.asarray(pesos).shape == (2, 5, 5), "pesos deve ter formato (n_cabecas, n, n)."


def test_cabecas_uma_cabeca_igual_a_atencao_simples():
    x = _aleatorio(4, 6, semente=12)
    wq, wk, wv, wo = _pesos_mc(6, 13)
    saida, _ = at.multi_cabeca(x, wq, wk, wv, wo, 1, at.mascara_causal(4))
    s, _ = at.atencao(x @ wq, x @ wk, x @ wv, at.mascara_causal(4))
    assert np.allclose(np.asarray(saida), np.asarray(s) @ wo), (
        "Com 1 cabeça, multi_cabeca deve ser exatamente atencao(XWq, XWk, XWv) @ Wo.")


def test_cabecas_dividem_as_colunas():
    x = _aleatorio(4, 6, semente=14)
    wq, wk, wv, wo = _pesos_mc(6, 15)
    saida, pesos = at.multi_cabeca(x, wq, wk, wv, wo, 3)
    q, k, v = x @ wq, x @ wk, x @ wv
    partes = []
    for h in range(3):
        c = slice(2 * h, 2 * h + 2)
        s, p = at.atencao(q[:, c], k[:, c], v[:, c])
        partes.append(s)
        assert np.allclose(np.asarray(pesos)[h], np.asarray(p)), (
            f"A cabeça {h} deveria usar as colunas {2 * h} e {2 * h + 1} de Q, K e V.")
    assert np.allclose(np.asarray(saida), np.concatenate(partes, axis=1) @ wo), "Concatene as cabeças em ordem e multiplique por Wo."
    with pytest.raises(ValueError):
        at.multi_cabeca(x, wq, wk, wv, wo, 4)  # 6 colunas não se dividem em 4 cabeças


# ---------- missão 4: KV cache e bloco ----------

def test_cache_igual_a_atencao_causal():
    n, d = 6, 4
    x = _aleatorio(n, d, semente=16)
    wq, wk, wv, _ = _pesos_mc(d, 17)
    cache = {}
    passos = np.array([np.asarray(at.passo_com_cache(x[i], wq, wk, wv, cache)) for i in range(n)])
    completa, _ = at.atencao(x @ wq, x @ wk, x @ wv, at.mascara_causal(n))
    assert passos.shape == (n, d), f"Cada passo devolve um vetor (d_v,); empilhados, ({n}, {d}). Veio {passos.shape}."
    assert np.allclose(passos, np.asarray(completa)), (
        "Gerando token a token com o cache, o resultado deve ser igual à atenção causal completa.")


def test_cache_guarda_chaves_e_valores():
    x = _aleatorio(3, 4, semente=18)
    wq, wk, wv, _ = _pesos_mc(4, 19)
    cache = {}
    for i in range(3):
        at.passo_com_cache(x[i], wq, wk, wv, cache)
    assert len(cache.get("K", [])) == 3 and len(cache.get("V", [])) == 3, (
        "Depois de 3 passos, cache['K'] e cache['V'] devem ter 3 vetores cada: guarde, não recalcule.")
    assert np.allclose(np.asarray(cache["K"][1]), x[1] @ wk) and np.allclose(np.asarray(cache["V"][2]), x[2] @ wv)


def test_bloco_normalizar_camada():
    r = np.asarray(at.normalizar_camada(np.array([[1.0, 2.0, 3.0], [10.0, 10.0, 10.0]])))
    assert np.allclose(r[0], [-1.2247, 0.0, 1.2247], atol=1e-3), "Cada linha: (x - média) / raiz(variância + eps)."
    assert np.allclose(r[1], 0.0) and np.isfinite(r).all(), "Uma linha constante vira zeros (o eps evita a divisão por zero)."


def test_bloco_com_pesos_zerados_devolve_a_entrada():
    x = _aleatorio(4, 8, semente=20)
    zeros = {"Wq": np.zeros((8, 8)), "Wk": np.zeros((8, 8)), "Wv": np.zeros((8, 8)), "Wo": np.zeros((8, 8)),
             "W1": np.zeros((8, 32)), "W2": np.zeros((32, 8))}
    assert np.allclose(np.asarray(at.bloco(x, zeros, 2, at.mascara_causal(4))), x), (
        "Com todos os pesos zerados, o bloco deve devolver a própria X: faltou somar X (conexão residual)?")


def test_bloco_ordem_pre_norm_e_causalidade():
    n, d = 5, 8
    x = _aleatorio(n, d, semente=21)
    rng = np.random.default_rng(22)
    p = {nome: rng.standard_normal(forma) * 0.3 for nome, forma in
         [("Wq", (d, d)), ("Wk", (d, d)), ("Wv", (d, d)), ("Wo", (d, d)), ("W1", (d, 4 * d)), ("W2", (4 * d, d))]}
    m = at.mascara_causal(n)
    y = np.asarray(at.bloco(x, p, 2, m))
    a, _ = at.multi_cabeca(at.normalizar_camada(x), p["Wq"], p["Wk"], p["Wv"], p["Wo"], 2, m)
    x1 = x + np.asarray(a)
    esperado = x1 + np.maximum(0, np.asarray(at.normalizar_camada(x1)) @ p["W1"]) @ p["W2"]
    assert y.shape == (n, d)
    assert np.allclose(y, esperado), "Siga a ordem do docstring: normalizar, atenção, somar; normalizar, MLP, somar."
    x2 = x.copy()
    x2[3:] += 5.0
    y2 = np.asarray(at.bloco(x2, p, 2, m))
    assert np.allclose(y[:3], y2[:3]), "Com a máscara causal, mudar os tokens 3 e 4 não pode mudar as saídas 0 a 2."


# ---------- missão 5: explorar.py e medir_custo.py ----------

def _consulta(sql, tabela, script):
    assert BANCO.exists(), f"O banco dados/curso.duckdb não existe. Rode: uv run aula-1-3/{script}"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        existe = con.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'lab' "
                             "AND table_name = ?", [tabela]).fetchone()[0]
        assert existe, f"A tabela lab.{tabela} não existe. Rode: uv run aula-1-3/{script}"
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_explorar_mapas_gravados_e_causais():
    linhas = _consulta("SELECT frase, cabeca, i, j, peso FROM lab.atencao_mapa", "atencao_mapa", "explorar.py")
    assert len(linhas) == 68, f"lab.atencao_mapa deveria ter 68 pesos (2 frases × 2 cabeças), tem {len(linhas)}."
    somas = {}
    for frase, h, i, j, peso in linhas:
        somas[(frase, h, i)] = somas.get((frase, h, i), 0.0) + peso
        if j > i:
            assert abs(peso) < 1e-9, f"Peso acima da diagonal em '{frase}' (cabeça {h}, i={i}, j={j}): a máscara falhou."
    assert all(abs(s - 1) < 1e-6 for s in somas.values()), "Cada linha do mapa de atenção deve somar 1."


def test_explorar_cabecas_olham_coisas_diferentes():
    linhas = _consulta("SELECT cabeca, token_j, peso FROM lab.atencao_mapa "
                       "WHERE frase = 'paguei o boleto no banco' AND i = 4", "atencao_mapa", "explorar.py")
    conteudo = {t: p for h, t, p in linhas if h == 0}
    gramatica = {}
    for h, t, p in linhas:
        if h == 1:
            gramatica[t] = gramatica.get(t, 0.0) + p
    assert max(conteudo, key=conteudo.get) == "paguei", "Na cabeça de conteúdo, 'banco' deveria olhar mais para 'paguei'."
    assert gramatica.get("o", 0) + gramatica.get("no", 0) > 0.6, (
        "Na cabeça de gramática, 'banco' deveria pôr a maior parte do peso em 'o' e 'no'.")


def test_explorar_banco_muda_com_o_contexto():
    linhas = _consulta("SELECT frase, cos_assento_antes, cos_dinheiro_antes, cos_assento_depois, cos_dinheiro_depois "
                       "FROM lab.atencao_contexto", "atencao_contexto", "explorar.py")
    c = {f: v for f, *v in linhas}
    praca, boleto = c["sentei no banco"], c["paguei o boleto no banco"]
    assert praca[0] == pytest.approx(praca[1]), "Antes da atenção, 'banco' é ambíguo: mesmo cosseno com assento e dinheiro."
    assert praca[2] > praca[3] and boleto[3] > boleto[2], (
        "Depois da atenção, 'banco' deveria pender para assento em 'sentei no banco' e para dinheiro com 'boleto'.")


def test_custo_medido_e_quadratico():
    linhas = _consulta("SELECT n, notas, bytes_pesos, segundos FROM lab.atencao_custo ORDER BY n",
                       "atencao_custo", "medir_custo.py")
    assert [n for n, *_ in linhas] == [256, 512, 1024, 2048], "Rode medir_custo.py até o fim (4 tamanhos)."
    for n, notas, nbytes, seg in linhas:
        assert notas == n * n and seg > 0
        assert nbytes == n * n * 8, (f"Com n = {n}, a matriz de pesos em float64 tem {n * n * 8} bytes; veio {nbytes}. "
                                     "atencao() deve devolver os pesos (n, n).")


# ---------- missão 6: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-3/RELATORIO.md (missão 6 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("mapa de atencao", "contexto", "custo"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais. Use os números que você viu."


def test_relatorio_custo_usa_as_medicoes():
    custo = _secoes().get("custo", "")
    assert re.search(r"\d", custo) and "quadr" in custo, (
        "A seção ## Custo deve trazer os tempos medidos e explicar o crescimento quadrático.")
