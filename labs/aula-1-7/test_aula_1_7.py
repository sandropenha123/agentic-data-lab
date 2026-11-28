"""Testes automáticos do lab da Aula 1.7 (Engenharia de prompt).

Rodar a partir da pasta labs:
    uv run pytest aula-1-7                       # tudo
    uv run pytest aula-1-7 -k prompts            # só os arquivos de prompt (missão 2)

Os testes nunca chamam o modelo: as funções puras usam respostas fixas, e o resto lê os arquivos de
prompt e o que o rodar.py gravou em lab.prompt_respostas.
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
from mensagens import CATEGORIAS, MENSAGENS, dividir_prompt, impressao  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
PROMPTS = AQUI / "prompts"
RELATORIO = AQUI / "RELATORIO.md"
IDS_DEV = [f"m{i:02d}" for i in range(1, 13)]


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


# ---------- missão 1: ler a resposta e medir ----------

def test_ler_resposta_formato_padrao():
    r = avaliar.ler_resposta("m01: entrega\nm02: pagamento\nm03: troca", ["m01", "m02", "m03"])
    assert r == {"m01": "entrega", "m02": "pagamento", "m03": "troca"}


def test_ler_resposta_tolera_marcadores_negrito_tabela_e_acentos():
    texto = "Aqui está:\n1. **m01**: Entrega\n- m02 | PAGAMENTO\n| m03 | troca |\nM04 - produto (dúvida de uso)\nm05 = Cadastro."
    r = avaliar.ler_resposta(texto, ["m01", "m02", "m03", "m04", "m05"])
    assert r == {"m01": "entrega", "m02": "pagamento", "m03": "troca", "m04": "produto", "m05": "cadastro"}, (
        "Aceite numeração, '-', '|', negrito, id em maiúsculas e categoria com acento ou maiúsculas.")


def test_ler_resposta_categoria_invalida_ou_id_ausente_viram_none():
    r = avaliar.ler_resposta("m01: logística\nm02: entrega\nA mensagem m03 fala de troca.", ["m01", "m02", "m03"])
    assert r == {"m01": None, "m02": "entrega", "m03": None}, (
        "Categoria fora da lista vira None, e o id só vale no começo da linha, seguido de separador.")
    assert avaliar.ler_resposta("m01: troca\nm01: produto", ["m01"]) == {"m01": "troca"}, "Vale a primeira linha do id."


def test_ler_resposta_texto_vazio_ou_none():
    assert avaliar.ler_resposta("", ["m01", "m02"]) == {"m01": None, "m02": None}
    assert avaliar.ler_resposta(None, ["m01"]) == {"m01": None}


def test_acuracia_conta_invalido_e_ausente_como_erro():
    gab = {"m01": "entrega", "m02": "pagamento", "m03": "troca", "m04": "produto"}
    prev = {"m01": "entrega", "m02": "pagamento", "m03": None}
    assert avaliar.acuracia(prev, gab) == pytest.approx(0.5), (
        "O denominador é o gabarito inteiro (4), e não só as respostas válidas (2): 2 / 4 = 0,5.")
    assert avaliar.acuracia({}, {}) == 0.0


def test_taxa_formato_valido():
    prev = {"m01": "entrega", "m02": None, "m03": "troca"}
    assert avaliar.taxa_formato_valido(prev, ["m01", "m02", "m03", "m04"]) == pytest.approx(0.5)


def test_matriz_confusao_tem_todas_as_celulas_e_a_coluna_invalido():
    gab = {"m01": "entrega", "m02": "pagamento", "m03": "troca", "m04": "troca"}
    prev = {"m01": "entrega", "m02": "entrega", "m03": None}
    m = avaliar.matriz_confusao(prev, gab)
    assert set(m) == set(CATEGORIAS), "Uma linha por categoria real."
    for linha in m.values():
        assert set(linha) == set(CATEGORIAS) | {avaliar.INVALIDO}, "Colunas: as categorias mais 'invalido'."
    assert m["entrega"]["entrega"] == 1 and m["pagamento"]["entrega"] == 1
    assert m["troca"][avaliar.INVALIDO] == 2, "None e id ausente vão para a coluna 'invalido'."
    assert sum(sum(l.values()) for l in m.values()) == 4


def test_precisao_revocacao():
    gab = {"m01": "entrega", "m02": "pagamento", "m03": "troca", "m04": "troca"}
    prev = {"m01": "entrega", "m02": "entrega", "m03": "troca", "m04": None}
    pr = avaliar.precisao_revocacao(avaliar.matriz_confusao(prev, gab))
    assert pr["entrega"] == (pytest.approx(0.5), pytest.approx(1.0)), "entrega: disse entrega 2 vezes, acertou 1."
    assert pr["troca"] == (pytest.approx(1.0), pytest.approx(0.5)), "troca: 2 reais, 1 acerto; a inválida entra na revocação."
    assert pr["produto"] == (None, None), "Sem previsões nem mensagens de produto: (None, None)."
    assert pr["pagamento"] == (None, pytest.approx(0.0))


def _linha(versao, conjunto, resposta, erro=False):
    return {"versao": versao, "conjunto": conjunto, "resposta": resposta, "erro": erro}


CERTA_DEV = "\n".join(f"{m['id']}: {m['rotulo']}" for m in MENSAGENS if m["conjunto"] == "dev")


def test_resumir_media_das_repeticoes_e_matriz_somada():
    meia = "\n".join(f"{m['id']}: {m['rotulo']}" for m in MENSAGENS[:6])  # 6 de 12 certas, 6 ausentes
    r = avaliar.resumir([_linha("v2", "dev", CERTA_DEV), _linha("v2", "dev", meia), _linha("v1", "dev", "", erro=True)])
    assert set(r) == {"v1/dev", "v2/dev"}, "Agrupe por 'versao/conjunto'."
    v2 = r["v2/dev"]
    assert v2["n"] == 2
    assert v2["acuracia"] == pytest.approx(0.75), "Média das repetições: (1,0 + 0,5) / 2."
    assert (v2["acuracia_min"], v2["acuracia_max"]) == (pytest.approx(0.5), pytest.approx(1.0))
    assert v2["formato"] == pytest.approx(0.75)
    assert sum(sum(l.values()) for l in v2["matriz"].values()) == 24, "A matriz soma as 12 mensagens das 2 chamadas."
    assert r["v1/dev"]["acuracia"] == 0.0 and r["v1/dev"]["formato"] == 0.0, "Linha com erro vale como resposta vazia."


def test_melhor_versao_e_desempate():
    resumo = {"v1/dev": {"acuracia": 0.6, "formato": 0.8}, "v2/dev": {"acuracia": 0.9, "formato": 1.0},
              "v3/dev": {"acuracia": 0.9, "formato": 1.0}, "v3/teste": {"acuracia": 1.0, "formato": 1.0}}
    assert avaliar.melhor_versao(resumo) == "v2", "Empate em acurácia e formato: fica o prompt mais simples (v2)."
    resumo["v3/dev"]["acuracia"] = 0.95
    assert avaliar.melhor_versao(resumo) == "v3", "A escolha usa o dev, e não o teste."
    assert avaliar.melhor_versao(resumo, "producao") is None


# ---------- missão 2: os arquivos de prompt ----------

def _prompt(versao):
    arq = PROMPTS / f"{versao}.txt"
    assert arq.exists(), f"Escreva labs/aula-1-7/prompts/{versao}.txt (missão 2 do LAB.md)."
    texto = arq.read_text(encoding="utf-8")
    sistema, usuario = dividir_prompt(texto)
    assert usuario.count("{mensagens}") == 1, f"{versao}.txt precisa ter o marcador {{mensagens}} exatamente uma vez."
    return texto, sistema, usuario


def _bloco(usuario, tag):
    achado = re.search(rf"<{tag}>(.*?)</{tag}>", usuario, re.S)
    return achado.group(1) if achado else None


def test_prompts_v1_e_a_versao_vaga():
    texto1, _, usuario1 = _prompt("v1")
    texto2, _, _ = _prompt("v2")
    assert "<categorias>" not in usuario1, "A v1 é a versão vaga: sem a lista de categorias definidas."
    assert len(texto1) < len(texto2), "A v1 deve ser mais curta que a v2."


@pytest.mark.parametrize("versao", ["v2", "v3"])
def test_prompts_estruturados_tem_papel_tags_categorias_e_formato(versao):
    _, sistema, usuario = _prompt(versao)
    assert sistema and "voce e" in _norm(sistema), f"{versao}: comece com '### sistema' e dê um papel ('Você é ...')."
    for tag in ("instrucoes", "categorias", "formato"):
        assert _bloco(usuario, tag) is not None, f"{versao}: falta o bloco <{tag}>...</{tag}>."
    categorias = _norm(_bloco(usuario, "categorias"))
    faltando = [c for c in CATEGORIAS if c not in categorias]
    assert not faltando, f"{versao}: defina todas as categorias em <categorias>. Faltam: {', '.join(faltando)}."
    assert re.search(r"<mensagens>\s*\{mensagens\}\s*</mensagens>", usuario), (
        f"{versao}: ponha o marcador dentro das tags: <mensagens>{{mensagens}}</mensagens>.")


def test_prompts_v3_tem_de_3_a_5_exemplos_diversos():
    _, _, usuario = _prompt("v3")
    bloco = _bloco(usuario, "exemplos")
    assert bloco is not None, "v3: ponha os exemplos dentro de <exemplos>...</exemplos>."
    exemplos = re.findall(r"<exemplo>(.*?)</exemplo>", bloco, re.S)
    assert 3 <= len(exemplos) <= 5, f"v3: use de 3 a 5 exemplos em tags <exemplo> (encontrei {len(exemplos)})."
    rotulos = [_norm(c) for e in exemplos for c in re.findall(r"<categoria>\s*(.*?)\s*</categoria>", e, re.S)]
    assert len(rotulos) == len(exemplos), "v3: cada <exemplo> precisa de uma <categoria>...</categoria>."
    assert set(rotulos) <= set(CATEGORIAS), f"v3: categoria inválida nos exemplos: {set(rotulos) - set(CATEGORIAS)}."
    assert len(set(rotulos)) >= 3, "v3: os exemplos devem cobrir pelo menos 3 categorias diferentes (diversidade)."


def test_prompts_nao_copiam_mensagens_do_conjunto_de_avaliacao():
    for versao in ("v1", "v2", "v3"):
        texto = _norm(_prompt(versao)[0])
        copiadas = [m["id"] for m in MENSAGENS if _norm(m["texto"])[:40] in texto]
        assert not copiadas, (
            f"{versao}.txt copia mensagens do conjunto de avaliação ({', '.join(copiadas)}). Exemplos tirados do dev "
            "ou do teste inflam a medida: escreva exemplos novos.")


# ---------- missão 3: as respostas gravadas ----------

def _ler_banco():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-7/rodar.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("prompt_respostas",) in tabelas, "A tabela lab.prompt_respostas não existe. Rode: uv run aula-1-7/rodar.py"
        cur = con.execute("SELECT * FROM lab.prompt_respostas")
        nomes = [d[0] for d in cur.description]
        return [dict(zip(nomes, r)) for r in cur.fetchall()]
    finally:
        con.close()


def test_respostas_gravadas_completas_e_sem_erro():
    linhas = _ler_banco()
    grupos = {(l["versao"], l["conjunto"]) for l in linhas}
    faltando = [f"{v}/{c}" for v in ("v1", "v2", "v3") for c in ("dev", "teste") if (v, c) not in grupos]
    assert not faltando, f"Faltam respostas de: {', '.join(faltando)}. Rode: uv run aula-1-7/rodar.py"
    erros = [f"{l['versao']}/{l['conjunto']}#{l['repeticao']}" for l in linhas if l["erro"]]
    assert not erros, f"Chamadas com erro: {', '.join(erros)}. Confira o login e rode de novo."


def test_respostas_vieram_da_versao_atual_dos_prompts():
    for l in _ler_banco():
        atual = impressao(_prompt(l["versao"])[0])
        assert l["prompt_sha"] == atual, (
            f"prompts/{l['versao']}.txt mudou depois de rodar (impressão gravada {l['prompt_sha']}, atual {atual}). "
            "Prompt é código: rode uv run aula-1-7/rodar.py de novo para medir a versão que está no arquivo.")


# ---------- missão 4: a saída do avaliar.py ----------

def _rodar_avaliar():
    r = subprocess.run([sys.executable, str(AQUI / "avaliar.py")], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "avaliar.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    return r.stdout


def _num(t):
    return float(t.replace(",", "."))


def test_avaliar_imprime_metricas_que_batem_com_o_banco():
    saida = _rodar_avaliar()
    for chave, r in avaliar.resumir(_ler_banco()).items():
        a = re.search(r"acuracia \[" + re.escape(chave) + r"\]:\s*([\d,.]+)", saida)
        f = re.search(r"formato \[" + re.escape(chave) + r"\]:\s*([\d,.]+)", saida)
        assert a and f, f"Faltam as linhas 'acuracia [{chave}]: ...' e 'formato [{chave}]: ...' na saída."
        assert _num(a.group(1)) == pytest.approx(r["acuracia"], abs=0.0015), (
            f"Acurácia de {chave} impressa ({a.group(1)}) não bate com o banco ({r['acuracia']:.3f}).")
        assert _num(f.group(1)) == pytest.approx(r["formato"], abs=0.0015), (
            f"Formato de {chave} impresso ({f.group(1)}) não bate com o banco ({r['formato']:.3f}).")


def test_avaliar_escolhe_no_dev_e_reporta_no_teste():
    saida = _rodar_avaliar()
    resumo = avaliar.resumir(_ler_banco())
    esperado = avaliar.melhor_versao(resumo, "dev")
    m = re.search(r"melhor versao no dev:\s*(v\d+)", _norm(saida))
    assert m and m.group(1) == esperado, f"A linha 'melhor versao no dev' deveria indicar {esperado}."
    t = re.search(r"acuracia da melhor no teste:\s*([\d,.]+)", _norm(saida))
    assert t, "Falta a linha 'acuracia da melhor no teste: ...'."
    assert _num(t.group(1)) == pytest.approx(resumo[f"{esperado}/teste"]["acuracia"], abs=0.0015)


# ---------- missão 5: relatório ----------

def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-7/RELATORIO.md (missão 5 do LAB.md)."
    partes = re.split(r"^##\s+", RELATORIO.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
    return {_norm(p.splitlines()[0]): _norm(p) for p in partes if p.strip()}


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    secoes = _secoes()
    for nome in ("versoes", "resultados", "erros"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome]) >= 250, f"A seção '## {nome}' está curta demais. Escreva com os números medidos."


def test_relatorio_compara_as_versoes_no_teste():
    resultados = _secoes().get("resultados", "")
    assert "teste" in resultados and "dev" in resultados, "A seção ## Resultados deve comparar dev e teste."
    assert re.search(r"\d+([,.]\d+)?\s*%|0[,.]\d{2,3}", resultados), "A seção ## Resultados deve trazer as acurácias medidas."
    erros = _secoes().get("erros", "")
    assert "matriz" in erros or "confus" in erros, "A seção ## Erros deve usar a matriz de confusão."
