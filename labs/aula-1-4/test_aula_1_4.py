"""Testes automáticos do lab da Aula 1.4 (Gerando texto: decodificação e amostragem).

Rodar a partir da pasta labs:
    uv run pytest aula-1-4                                   # tudo
    uv run pytest aula-1-4 -k "not claude and not relatorio" # só o seu amostrador
"""
import math
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import amostrador as a  # noqa: E402
from formato import VALORES, permitidos_status, valida_status  # noqa: E402
from modelo_bigramas import ModeloBigramas  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RELATORIO = AQUI / "RELATORIO.md"

LOGITS_AULA = [2.0, 1.0, 0.5, 0.0, -1.0]  # pronto, atrasado, bom, vazio, azul (seção 3)
PROBS_AULA = [0.5630, 0.2071, 0.1256, 0.0762, 0.0280]


def _perto(obtido, esperado, tol=1e-3):
    return len(obtido) == len(esperado) and all(abs(x - y) <= tol for x, y in zip(obtido, esperado))


# ---------- missão 1: softmax, temperatura e gulosa ----------

def test_softmax_conta_a_mao():
    p = a.softmax_temperatura([2.0, 1.0, 0.0])
    assert _perto(p, [0.6652, 0.2447, 0.0900]), f"softmax([2, 1, 0]) deveria dar ~[0.665, 0.245, 0.090], deu {p}."
    assert abs(sum(a.softmax_temperatura(LOGITS_AULA)) - 1) < 1e-9, "As probabilidades devem somar 1."
    assert _perto(a.softmax_temperatura(LOGITS_AULA), PROBS_AULA), "Confira o exemplo da seção 3 (0,563 para 'pronto')."


def test_softmax_tabela_de_temperatura_da_aula():
    assert _perto(a.softmax_temperatura(LOGITS_AULA, 0.5), [0.829, 0.112, 0.041, 0.015, 0.002]), (
        "Com T = 0,5, divida cada logit por 0,5 antes do exp (tabela da seção 5).")
    assert _perto(a.softmax_temperatura(LOGITS_AULA, 2.0), [0.375, 0.227, 0.177, 0.138, 0.084]), (
        "Com T = 2, divida cada logit por 2 antes do exp (tabela da seção 5).")


def test_softmax_estavel_com_logits_grandes():
    try:
        p = a.softmax_temperatura([1000.0, 999.0])
    except OverflowError:
        pytest.fail("math.exp(1000) estoura. Subtraia o maior logit de todos antes do exp: o resultado é o mesmo.")
    assert _perto(p, [0.7311, 0.2689]), f"softmax([1000, 999]) deveria dar ~[0.731, 0.269], deu {p}."


def test_softmax_aceita_menos_infinito():
    p = a.softmax_temperatura([1.0, float("-inf"), 1.0])
    assert _perto(p, [0.5, 0.0, 0.5]), "Um logit -inf é um token proibido: probabilidade exatamente 0."
    with pytest.raises(ValueError):
        a.softmax_temperatura([float("-inf"), float("-inf")])


def test_temperatura_zero_e_o_limite_guloso():
    assert a.softmax_temperatura([1.0, 3.0, 2.0], 0) == [0.0, 1.0, 0.0], "Com T = 0, toda a massa vai para o maior logit."
    assert a.softmax_temperatura([1.0, 3.0, 3.0], 0) == [0.0, 0.5, 0.5], (
        "Com T = 0 e empate no maior logit, o limite divide a massa igualmente entre os empatados.")
    quase = a.softmax_temperatura([1.0, 3.0, 2.0], 0.01)
    assert quase[1] > 0.999, "Com T muito pequeno, a distribuição deve se concentrar quase toda no maior logit."


def test_temperatura_negativa_da_erro():
    with pytest.raises(ValueError):
        a.softmax_temperatura(LOGITS_AULA, -0.5)


def test_guloso_desempata_pelo_menor_indice():
    assert a.guloso(LOGITS_AULA) == 0
    assert a.guloso([1.0, 3.0, 3.0]) == 1, "No empate, a gulosa escolhe o menor índice."
    assert a.guloso([float("-inf"), -2.0, -1.0]) == 2


# ---------- missão 2: top-k, top-p e o sorteio ----------

def test_top_k_conta_da_aula():
    assert _perto(a.filtrar_top_k(PROBS_AULA, 3), [0.629, 0.231, 0.140, 0.0, 0.0]), (
        "top-k = 3: fique com os 3 maiores (0,896 de massa) e divida cada um por 0,896.")
    assert _perto(a.filtrar_top_k([0.5, 0.2, 0.2, 0.1], 2), [0.7143, 0.2857, 0.0, 0.0]), (
        "Empate na fronteira do top-k: fica o de menor índice, e sobram exatamente k tokens.")


def test_top_k_none_ou_grande_nao_muda():
    assert _perto(a.filtrar_top_k(PROBS_AULA, None), PROBS_AULA)
    assert _perto(a.filtrar_top_k(PROBS_AULA, 50), PROBS_AULA, 1e-3)
    with pytest.raises(ValueError):
        a.filtrar_top_k(PROBS_AULA, 0)


def test_top_p_inclui_o_token_que_cruza_o_limiar():
    p08 = a.filtrar_top_p(PROBS_AULA, 0.8)
    assert sum(1 for x in p08 if x > 0) == 3, (
        "Com p = 0,8, a soma 0,563 + 0,207 = 0,770 ainda não chega lá: o terceiro token (que cruza o limiar) "
        "também entra no núcleo. Erro comum: parar ANTES do token que cruza.")
    assert _perto(p08, [0.629, 0.231, 0.140, 0.0, 0.0])
    p09 = a.filtrar_top_p(PROBS_AULA, 0.9)
    assert _perto(p09, [0.579, 0.213, 0.129, 0.078, 0.0]), "Com p = 0,9 ficam 4 tokens (0,896 < 0,9 <= 0,972)."
    assert _perto(a.filtrar_top_p([0.5, 0.3, 0.2], 0.8), [0.625, 0.375, 0.0]), (
        "Se a acumulada bate exatamente em p, pare ali (use a folga de 1e-12).")


def test_top_p_pequeno_mantem_so_o_mais_provavel():
    assert a.filtrar_top_p(PROBS_AULA, 0.01) == [1.0, 0.0, 0.0, 0.0, 0.0], "O token mais provável sempre entra no núcleo."
    assert _perto(a.filtrar_top_p(PROBS_AULA, 1.0), PROBS_AULA)
    with pytest.raises(ValueError):
        a.filtrar_top_p(PROBS_AULA, 0)


class _RngFixo:
    """Finge ser um random.Random: devolve valores combinados e conta as chamadas."""

    def __init__(self, *valores):
        self.valores, self.chamadas = list(valores), 0

    def random(self):
        self.chamadas += 1
        return self.valores.pop(0)


def test_amostrar_inverte_a_acumulada():
    # acumulada da seção 4: 0,563 | 0,770 | 0,896 | 0,972 | 1,000
    for u, esperado in [(0.0, 0), (0.5, 0), (0.6, 1), (0.8, 2), (0.95, 3), (0.99, 4)]:
        rng = _RngFixo(u)
        obtido = a.amostrar(LOGITS_AULA, rng=rng)
        assert obtido == esperado, (
            f"Com u = {u}, a acumulada passa de u no índice {esperado}, mas amostrar devolveu {obtido}. "
            "Percorra os índices em ordem crescente e devolva o primeiro com acumulada > u.")
        assert rng.chamadas == 1, "amostrar deve chamar rng.random() exatamente uma vez."


def test_amostrar_frequencias_20000():
    rng = random.Random(42)
    n = 20_000
    cont = Counter(a.amostrar(LOGITS_AULA, rng=rng) for _ in range(n))
    for i, p in enumerate(PROBS_AULA):
        assert abs(cont[i] / n - p) < 0.015, (
            f"Token {i}: frequência {cont[i] / n:.3f} em 20 mil sorteios, esperado ~{p:.3f}. O sorteio está enviesado.")


def test_amostrar_com_filtros_nunca_sorteia_cortados():
    rng = random.Random(7)
    n = 20_000
    alvo = a.filtrar_top_p(a.filtrar_top_k(a.softmax_temperatura(LOGITS_AULA, 2.0), 3), 0.7)
    cont = Counter(a.amostrar(LOGITS_AULA, temperatura=2.0, top_k=3, top_p=0.7, rng=rng) for _ in range(n))
    assert cont[3] == 0 and cont[4] == 0, "Tokens cortados pelo top-k nunca podem ser sorteados."
    for i, p in enumerate(alvo):
        assert abs(cont[i] / n - p) < 0.015, (
            f"Token {i}: {cont[i] / n:.3f}, esperado ~{p:.3f}. Aplique na ordem: temperatura, top-k, top-p.")


def test_amostrar_temperatura_zero_e_guloso():
    rng = random.Random(1)
    assert {a.amostrar([0.1, 0.9, 0.5], temperatura=0, rng=rng) for _ in range(50)} == {1}


# ---------- missão 3: geração e decodificação restrita ----------

@pytest.fixture(scope="module")
def modelo():
    return ModeloBigramas()


def test_gerar_deterministico_com_semente(modelo):
    g1 = a.gerar(modelo, temperatura=1.0, rng=random.Random(7))
    g2 = a.gerar(modelo, temperatura=1.0, rng=random.Random(7))
    assert g1 == g2, "Com a mesma semente, a geração deve ser idêntica."
    assert g1 == ["o", "cliente", "pediu", "atrasou", "dois", "dias"], (
        f"Com random.Random(7) a geração esperada é 'o cliente pediu atrasou dois dias', veio {' '.join(g1)!r}. "
        "Use o mesmo rng em todos os passos e um único rng.random() por token.")
    assert a.gerar(modelo, temperatura=0) == ["o", "pedido", "chegou", "no", "prazo"], (
        "A geração gulosa (T = 0) deve dar 'o pedido chegou no prazo'.")


def test_gerar_para_no_fim_e_respeita_n_max(modelo):
    rng = random.Random(3)
    for _ in range(200):
        g = a.gerar(modelo, n_max=4, temperatura=1.5, rng=rng)
        assert len(g) <= 4, "gerar não pode passar de n_max tokens."
        assert "<fim>" not in g and "<inicio>" not in g, "O <fim> encerra a geração e não entra na saída."


def test_mascara_permitidos():
    original = [1.0, 2.0, 3.0]
    m = a.mascara_permitidos(original, {0, 2})
    assert m == [1.0, float("-inf"), 3.0], "Fora do conjunto permitido, o logit vira -inf."
    assert original == [1.0, 2.0, 3.0], "mascara_permitidos não pode alterar a lista recebida."
    with pytest.raises(ValueError):
        a.mascara_permitidos(original, set())


def test_restrita_nunca_emite_token_proibido(modelo):
    pode = {"pedido", "entrega", "chegou", "atrasou", "<fim>"}

    def regra(prefixo):
        return pode if len(prefixo) < 3 else {"<fim>"}

    rng = random.Random(11)
    for _ in range(300):
        g = a.gerar(modelo, temperatura=2.0, rng=rng, permitidos=regra)
        proibidos = [t for t in g if t not in pode]
        assert not proibidos, f"A decodificação restrita emitiu tokens proibidos: {proibidos}."
        assert len(g) <= 3


def test_restrita_formato_status_sempre_valido(modelo):
    rng = random.Random(2026)
    saidas = [a.gerar(modelo, temperatura=1.5, rng=rng, permitidos=permitidos_status) for _ in range(300)]
    invalidas = [" ".join(s) for s in saidas if not valida_status(s)]
    assert not invalidas, f"Com a gramática, toda saída deve ser '{{ status : <valor> }}'. Inválidas: {invalidas[:3]}"
    assert {s[3] for s in saidas} == set(VALORES), "Os três valores do enum deveriam aparecer em 300 gerações com T = 1,5."
    # sem a gramática, o mesmo modelo erra o formato com frequência
    livres = [a.gerar(modelo, inicio="{", temperatura=1.5, rng=rng) for _ in range(300)]
    assert sum(1 for s in livres if not valida_status(["{"] + s)) > 30


# ---------- missão 4: KV cache e latência ----------

def test_custo_kv_cache_conta_da_aula():
    assert a.custo_kv_cache(32, 8, 128, 1) == 131_072, "Por token: 2 × 32 × 8 × 128 × 2 bytes = 131.072."
    assert a.custo_kv_cache(32, 8, 128, 8192) == 2**30, "8.192 tokens do modelo de exemplo ocupam exatamente 1 GiB."
    assert a.custo_kv_cache(32, 32, 128, 8192) == 4 * 2**30, "Sem GQA (32 cabeças kv), o cache fica 4 vezes maior."
    assert a.custo_kv_cache(32, 8, 128, 32768, lote=8) == 32 * 2**30
    assert a.custo_kv_cache(32, 8, 128, 1000, bytes_por_valor=1) == 65_536_000


def test_latencia_tempo_e_taxa():
    assert a.tempo_resposta(0.8, 350, 70) == pytest.approx(5.8)
    assert a.tempo_resposta(0.8, 20, 70) == pytest.approx(1.0857, abs=1e-3)
    assert a.taxa_geracao(420, 6900, 900) == pytest.approx(70.0)
    with pytest.raises(ValueError):
        a.taxa_geracao(10, 500, 500)
    with pytest.raises(ValueError):
        a.tempo_resposta(0.5, 10, 0)


# ---------- missão 5: medições do Claude ----------

def _medicoes():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-4/medir_claude.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("amostragem_claude",) in tabelas, "A tabela lab.amostragem_claude não existe. Rode: uv run aula-1-4/medir_claude.py"
        return con.execute(
            "SELECT grupo, rodada, resposta, tokens_saida, ttft_ms, total_ms, erro FROM lab.amostragem_claude").fetchall()
    finally:
        con.close()


def test_claude_medicoes_completas():
    linhas = _medicoes()
    por_grupo = Counter(l[0] for l in linhas)
    assert por_grupo == {"variacao": 6, "classificacao": 2, "longa": 2}, (
        f"Esperava 6 + 2 + 2 medições, achei {dict(por_grupo)}. Rode de novo: uv run aula-1-4/medir_claude.py")
    erros = [f"{l[0]}/{l[1]}" for l in linhas if l[6] or not (l[2] or "").strip()]
    assert not erros, f"Medições com erro ou sem resposta: {', '.join(erros)}. Confira o login e rode de novo."


def test_claude_tempos_coerentes():
    for grupo, rodada, _, tokens, ttft, total, _ in _medicoes():
        onde = f"{grupo}/{rodada}"
        assert ttft is not None and ttft > 0, (
            f"{onde}: sem tempo até o primeiro token. Atualize o SDK (uv sync) e rode medir_claude.py de novo.")
        assert total is not None and ttft <= total, f"{onde}: o primeiro token não pode chegar depois do fim."
        assert tokens and tokens > 0, f"{onde}: sem tokens de saída registrados."


# ---------- missão 6: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_relatorio_tem_as_tres_secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-4/RELATORIO.md (missão 6 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = {p.splitlines()[0].strip(): p for p in re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]}
    for nome in ("meu amostrador", "variacao no claude", "latencia"):
        assert nome in partes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(partes[nome].strip()) >= 150, f"A seção '## {nome}' está curta demais. Escreva a conclusão com os números."
    assert re.search(r"\d", partes["latencia"]) and ("ttft" in partes["latencia"] or "primeiro token" in partes["latencia"]), (
        "A seção ## Latência deve citar o tempo até o primeiro token (TTFT) medido, com números.")
