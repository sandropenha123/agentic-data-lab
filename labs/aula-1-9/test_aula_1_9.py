"""Testes automáticos do lab da Aula 1.9 (Busca e RAG: fundamentos).

Rodar a partir da pasta labs:
    uv run pytest aula-1-9               # tudo
    uv run pytest aula-1-9 -k busca      # só a sua busca (missão 2)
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

import busca  # noqa: E402
from base import BANCO, DOCUMENTOS, PERGUNTAS_BUSCA, PERGUNTAS_RAG  # noqa: E402

AVALIACAO = AQUI / "avaliacao.py"
RELATORIO = AQUI / "RELATORIO.md"
IDS = {d for d, _, _ in DOCUMENTOS}


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


@pytest.fixture(scope="module")
def base_gravada():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-9/base.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("documentos",) in tabelas, "A tabela lab.documentos não existe. Rode: uv run aula-1-9/base.py"
        n = con.execute("SELECT count(*) FROM lab.documentos").fetchone()[0]
    finally:
        con.close()
    assert n == len(DOCUMENTOS), f"lab.documentos tem {n} linhas; esperava {len(DOCUMENTOS)}. Rode de novo: uv run aula-1-9/base.py"


# ---------- missão 2: a sua busca ----------

def test_busca_normaliza_acentos_e_caixa():
    assert busca.normalizar("DEVOLUÇÃO") == busca.normalizar("devolucao") == ["devol"], (
        "normalizar() deve pôr em minúsculas, tirar os acentos e cortar no radical de 5 letras.")
    assert busca.normalizar("Pix, cartão e boleto!") == ["pix", "carta", "bolet"], (
        "Pontuação não entra: as palavras são sequências de letras e dígitos.")


def test_busca_remove_stopwords_e_corta_o_radical():
    assert busca.normalizar("Qual é o prazo para devolver um produto?") == ["prazo", "devol", "produ"], (
        "Tire as stopwords DEPOIS de tirar os acentos ('é' vira 'e', que é stopword) e corte cada palavra em 5 letras.")
    assert busca.normalizar("até 45 dias") == ["45", "dias"], "Números também são termos; 'até' (sem acento: 'ate') é stopword."


def test_busca_contrato_do_resultado(base_gravada):
    r = busca.recuperar("Qual é o prazo para devolver um produto?", 3)
    assert isinstance(r, list) and len(r) <= 3, "recuperar() devolve uma lista com no máximo k pares."
    assert all(isinstance(d, str) and isinstance(s, float) for d, s in r), "Cada item é uma tupla (doc_id: str, score: float)."
    assert {d for d, _ in r} <= IDS, "Os doc_id devolvidos devem existir em lab.documentos."
    assert len(busca.recuperar("frete grátis pix cartão garantia pontos", 1)) == 1, "Respeite o parâmetro k."
    assert len(busca.recuperar("frete grátis pix cartão garantia pontos", 5)) == 5, "Respeite o parâmetro k."
    assert busca.recuperar("xyzzy plutônio") == [], "Pergunta sem nenhum termo da base devolve lista vazia."


def test_busca_ordenada_e_so_com_score_positivo(base_gravada):
    for _, pergunta, _, _ in PERGUNTAS_BUSCA + [(None, p, None, None) for _, p, _, _ in PERGUNTAS_RAG]:
        r = busca.recuperar(pergunta, 9)
        assert all(s > 0 for _, s in r), f"Só documentos com score > 0 entram. Pergunta: {pergunta!r}"
        chaves = [(-s, d) for d, s in r]
        assert chaves == sorted(chaves), f"Ordene por score decrescente (empate: doc_id). Pergunta: {pergunta!r}. Veio: {r}"


def test_busca_bm25_confere_com_a_conta(base_gravada):
    # "pix" aparece num único documento (d03): dá para conferir o BM25 à mão, com a fórmula do docstring.
    import math
    termos = {d: busca.normalizar(f"{t} {x}") for d, t, x in DOCUMENTOS}
    media = sum(len(v) for v in termos.values()) / len(termos)
    tam, tf = len(termos["d03"]), termos["d03"].count("pix")
    n_t = sum("pix" in v for v in termos.values())
    idf = math.log(1 + (len(termos) - n_t + 0.5) / (n_t + 0.5))
    esperado = idf * tf * (busca.K1 + 1) / (tf + busca.K1 * (1 - busca.B + busca.B * tam / media))
    r = busca.recuperar("pix", 3)
    assert [d for d, _ in r] == ["d03"], f"Só o d03 fala de Pix. Veio: {r}"
    assert r[0][1] == pytest.approx(esperado, rel=1e-6), (
        f"Score do d03 para 'pix': esperava {esperado:.4f} (fórmula do docstring), veio {r[0][1]:.4f}. "
        "Confira o IDF, a normalização pelo tamanho e se o título entra no texto do documento.")


def test_busca_acha_sem_acento_e_em_maiusculas(base_gravada):
    assert busca.recuperar("DEVOLUCAO", 1)[0][0] == "d01", (
        "A pergunta sem acento deve achar 'devoluções'/'devolver': normalize a pergunta E os documentos do mesmo jeito.")


def test_busca_recall_em_3(base_gravada):
    validas = [(p, esp) for _, p, esp, sem in PERGUNTAS_BUSCA if not sem]
    acertos = [p for p, esp in validas if esp in [d for d, _ in busca.recuperar(p, 3)]]
    assert len(acertos) >= 8, (
        f"recall@3 = {len(acertos)}/{len(validas)}; esperava pelo menos 8/9. Perguntas que erraram: "
        f"{[p for p, _ in validas if p not in acertos]}")


def test_busca_abre_e_fecha_o_banco_em_modo_leitura(base_gravada, monkeypatch):
    abertas = []
    real = duckdb.connect

    class Conexao:
        def __init__(self, *a, **kw):
            self._con = real(*a, **kw)
            self.kw, self.fechada = kw, False
            abertas.append(self)

        def close(self):
            self.fechada = True
            return self._con.close()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()
            return False

        def __getattr__(self, nome):
            return getattr(self._con, nome)

    monkeypatch.setattr(duckdb, "connect", Conexao)
    busca.recuperar("frete grátis", 3)
    assert abertas, "recuperar() deve abrir o banco com duckdb.connect(...) dentro da função."
    assert all(c.kw.get("read_only") is True for c in abertas), "Abra o banco com read_only=True: a busca só lê."
    assert all(c.fechada for c in abertas), (
        "Feche a conexão antes de sair de recuperar() (with ou try/finally). Uma conexão aberta impede o rag.py de gravar.")


# ---------- missão 3: o mini-RAG gravado pelo rag.py ----------

@pytest.fixture(scope="module")
def rag():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe."
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("rag",) in tabelas, "A tabela lab.rag não existe. Rode: uv run aula-1-9/rag.py"
        linhas = con.execute("""SELECT pergunta_id, variante, docs, prompt, resposta, tokens_entrada, erro
                                FROM lab.rag""").fetchall()
    finally:
        con.close()
    return {(p, v): {"docs": d, "prompt": pr, "resposta": r or "", "tokens": t, "erro": e} for p, v, d, pr, r, t, e in linhas}


def test_rag_tabela_completa_e_sem_erro(rag):
    esperado = {(p, v) for p, _, _, _ in PERGUNTAS_RAG for v in ("sem_contexto", "com_contexto")}
    faltando = esperado - set(rag)
    assert not faltando, f"Faltam respostas em lab.rag: {sorted(faltando)}. Rode: uv run aula-1-9/rag.py"
    erros = sorted(k for k, v in rag.items() if v["erro"])
    assert not erros, f"Chamadas com erro: {erros}. Confira o login (claude auth status --text) e rode de novo."
    assert all(v["tokens"] > 0 and v["resposta"].strip() for v in rag.values()), "Toda resposta deve ter texto e tokens de entrada."


def test_rag_usou_a_sua_busca_e_documentos_no_topo(rag, base_gravada):
    for pid, pergunta, esperado, _ in PERGUNTAS_RAG:
        linha = rag[(pid, "com_contexto")]
        ids = [d for d, _ in busca.recuperar(pergunta, 3)]
        assert linha["docs"] == ",".join(ids), (
            f"{pid}: os documentos gravados ({linha['docs']}) não são os que o seu recuperar() devolve hoje ({ids}). "
            "Rode o rag.py de novo depois de mexer na busca.")
        if esperado:
            assert esperado in ids, f"{pid}: o documento {esperado} deveria estar entre os recuperados."
        prompt = linha["prompt"]
        assert "<source>" in prompt and prompt.index("</documents>") < prompt.index("<pergunta>"), (
            f"{pid}: documentos no topo, pergunta no fim.")


def test_rag_com_contexto_cita_e_acerta_o_fato(rag):
    certas = []
    for pid, _, esperado, fato in PERGUNTAS_RAG:
        if esperado is None:
            continue
        resposta = rag[(pid, "com_contexto")]["resposta"]
        if f"[{esperado}]" in resposta.lower() and re.search(fato, resposta, re.IGNORECASE):
            certas.append(pid)
    assert len(certas) >= 3, (
        f"Só {len(certas)}/4 respostas com contexto citam o documento certo e trazem o fato esperado ({certas}). "
        "Veja as respostas em lab.rag.")


def test_rag_diz_nao_consta_quando_falta_a_resposta(rag):
    sem_resposta = [p for p, _, esp, _ in PERGUNTAS_RAG if esp is None]
    for pid in sem_resposta:
        resposta = _sem_acento(rag[(pid, "com_contexto")]["resposta"])
        assert "nao consta" in resposta, f"{pid}: a resposta deveria dizer 'Não consta nos documentos.'. Veio: {resposta[:200]!r}"
        assert not re.search(r"\[d\d\d\]", resposta), f"{pid}: sem resposta na base, não deve citar documento."


# ---------- missão 4: avaliacao.py ----------

def _rodar_avaliacao():
    assert AVALIACAO.exists(), "Escreva labs/aula-1-9/avaliacao.py (missão 4 do LAB.md)."
    r = subprocess.run([sys.executable, str(AVALIACAO)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "avaliacao.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    return r.stdout


def test_avaliacao_numeros_batem(rag, base_gravada):
    saida = _sem_acento(_rodar_avaliacao())
    validas = [(p, esp) for _, p, esp, sem in PERGUNTAS_BUSCA if not sem]
    tops = [[d for d, _ in busca.recuperar(p, 3)] for p, _ in validas]
    recall = sum(esp in top for (_, esp), top in zip(validas, tops))
    mrr = sum(1 / (top.index(esp) + 1) if esp in top else 0 for (_, esp), top in zip(validas, tops)) / len(validas)
    certas = sum(1 for pid, _, esp, fato in PERGUNTAS_RAG if esp
                 and f"[{esp}]" in rag[(pid, "com_contexto")]["resposta"].lower()
                 and re.search(fato, rag[(pid, "com_contexto")]["resposta"], re.IGNORECASE))
    achado = re.search(r"recall@3\s*:\s*(\d+)\s*/\s*9", saida)
    assert achado and int(achado.group(1)) == recall, f"Esperava a linha 'recall@3: {recall}/9'."
    achado = re.search(r"mrr@3\s*:\s*(\d+[.,]\d+)", saida)
    assert achado and abs(float(achado.group(1).replace(",", ".")) - mrr) <= 0.006, f"Esperava a linha 'mrr@3: {mrr:.2f}'."
    achado = re.search(r"rag com citacao\s*:\s*(\d+)\s*/\s*4", saida)
    assert achado and int(achado.group(1)) == certas, f"Esperava a linha 'rag com citação: {certas}/4'."


def test_avaliacao_mostra_as_duas_respostas(rag):
    saida = _rodar_avaliacao()
    assert saida.count("sem contexto:") >= 5 and saida.count("com contexto:") >= 5, (
        "Mostre, para cada pergunta do RAG, as linhas 'sem contexto:' e 'com contexto:'.")
    juntas = " ".join(saida.split())
    for (pid, variante), v in rag.items():
        trecho = " ".join(v["resposta"].split())[:30]
        assert trecho in juntas, f"A resposta {variante} de {pid} não aparece na saída do avaliacao.py."


# ---------- missão 5: relatório ----------

def test_relatorio_tem_as_tres_secoes_com_conteudo():
    assert RELATORIO.exists(), "Escreva labs/aula-1-9/RELATORIO.md (missão 5 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    secoes = {p.splitlines()[0].strip(): p for p in re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]}
    for nome in ("busca", "rag", "decisao"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais. Escreva a conclusão com os números."
    assert "b10" in secoes["busca"] or "prestac" in secoes["busca"], (
        "Na seção ## Busca, comente a pergunta sem sobreposição (b10): por que a busca lexical falha nela?")
