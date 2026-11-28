"""Testes automáticos do lab da Aula 1.8 (Engenharia de contexto e saída estruturada).

Rodar a partir da pasta labs:
    uv run pytest aula-1-8               # tudo
    uv run pytest aula-1-8 -k esquema    # só o seu validador (missão 1)
    uv run pytest aula-1-8 -k contexto   # só o seu montador (missão 2)
"""
import json
import math
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import contexto  # noqa: E402
import esquema  # noqa: E402
from pedidos import DOCUMENTOS, ESQUEMA_PEDIDO, GABARITO, MAX_TENTATIVAS, ORCAMENTO, UFS  # noqa: E402

RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
RESUMO = AQUI / "resumo_extracoes.py"
RELATORIO = AQUI / "RELATORIO.md"

PEDIDO_OK = {
    "numero_pedido": "PC-10231", "data": "2026-03-02",
    "cliente": {"razao_social": "Padaria Pão de Ouro Ltda", "cnpj": "12.345.678/0001-90", "uf": "SP"},
    "itens": [{"sku": "AUR-1001", "descricao": "Café torrado 1 kg", "quantidade": 10, "preco_unitario": 42.9},
              {"sku": "AUR-1002", "descricao": "Açúcar cristal 5 kg", "quantidade": 4, "preco_unitario": 23.5}],
    "frete": 25.0, "valor_total": 548.0, "pagamento": "pix",
}


def _copia(**mudancas):
    obj = json.loads(json.dumps(PEDIDO_OK))
    obj.update(mudancas)
    return obj


def _caminhos(erros):
    assert isinstance(erros, list), "validar() deve devolver uma lista de mensagens (lista vazia = válido)."
    for e in erros:
        assert isinstance(e, str) and e.startswith("$") and ": " in e, (
            f"Cada erro deve ser uma string no formato '<caminho>: <problema>', começando em '$'. Veio: {e!r}")
    return {e.split(": ", 1)[0] for e in erros}


# ---------- missão 1: o seu validador ----------

def test_esquema_aceita_pedido_valido():
    assert esquema.validar(PEDIDO_OK, ESQUEMA_PEDIDO) == [], "Um pedido correto deve devolver lista vazia."
    sem_cnpj = _copia(cliente={"razao_social": "Ateliê", "cnpj": None, "uf": "PE"})
    assert esquema.validar(sem_cnpj, ESQUEMA_PEDIDO) == [], (
        'cnpj aceita ["string", "null"]: None é válido, e o pattern só se aplica a strings.')


def test_esquema_tipo_errado_aponta_o_caminho():
    erros = esquema.validar(_copia(valor_total="548,00"), ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.valor_total"}, f"Esperava um erro em $.valor_total. Veio: {erros}"
    assert "number" in erros[0], "A mensagem de tipo deve dizer o tipo esperado (number)."
    erros = esquema.validar(_copia(itens="vários"), ESQUEMA_PEDIDO)
    assert len(erros) == 1 and _caminhos(erros) == {"$.itens"}, (
        f"Com o tipo errado, devolva só o erro de tipo daquele valor, sem erros em cascata. Veio: {erros}")


def test_esquema_bool_nao_e_inteiro():
    obj = _copia()
    obj["itens"][0]["quantidade"] = True
    obj["frete"] = False
    erros = esquema.validar(obj, ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.itens[0].quantidade", "$.frete"}, (
        "Em Python, True é instância de int. bool não pode passar como integer nem como number. "
        f"Veio: {erros}")


def test_esquema_required_e_campo_a_mais():
    obj = _copia(desconto=10)
    del obj["pagamento"]
    erros = esquema.validar(obj, ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$"}, f"required e additionalProperties apontam para o objeto ($). Veio: {erros}"
    texto = " ".join(erros)
    assert "pagamento" in texto and "desconto" in texto, (
        "As mensagens devem citar o campo que falta (pagamento) e o campo a mais (desconto).")


def test_esquema_enum_e_limites():
    obj = _copia(pagamento="dinheiro", frete=-5)
    obj["itens"][1]["quantidade"] = 0
    obj["cliente"]["uf"] = "XX"
    erros = esquema.validar(obj, ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.pagamento", "$.frete", "$.itens[1].quantidade", "$.cliente.uf"}, (
        f"Esperava erros de enum e de minimum nos quatro campos. Veio: {erros}")
    assert esquema.validar(0, {"type": "integer", "minimum": 0, "maximum": 0}) == [], (
        "minimum e maximum são inclusivos.")
    assert _caminhos(esquema.validar(11, {"type": "integer", "maximum": 10})) == {"$"}


def test_esquema_pattern_e_uma_busca():
    assert esquema.validar("abc123def", {"type": "string", "pattern": r"\d{3}"}) == [], (
        "No JSON Schema, pattern é uma BUSCA (re.search), não um casamento do texto inteiro.")
    assert esquema.validar("abc123def", {"type": "string", "pattern": r"^\d{3}$"}) != [], (
        "Com ^ e $, o padrão exige o texto inteiro.")
    erros = esquema.validar(_copia(numero_pedido="10231", data="02/03/2026"), ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.numero_pedido", "$.data"}, f"Veio: {erros}"


def test_esquema_itens_de_lista_e_min_items():
    obj = _copia()
    obj["itens"][1]["sku"] = "1002"
    obj["itens"][1]["cor"] = "azul"
    erros = esquema.validar(obj, ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.itens[1].sku", "$.itens[1]"}, (
        f"Erros dentro de listas usam o índice no caminho, como $.itens[1].sku. Veio: {erros}")
    assert _caminhos(esquema.validar(_copia(itens=[]), ESQUEMA_PEDIDO)) == {"$.itens"}, "minItems: 1 recusa lista vazia."


def test_esquema_devolve_todos_os_erros_de_uma_vez():
    obj = _copia(data="2 de março", frete="25", pagamento="PIX")
    obj["cliente"]["cnpj"] = "12345678000190"
    erros = esquema.validar(obj, ESQUEMA_PEDIDO)
    assert _caminhos(erros) == {"$.data", "$.frete", "$.pagamento", "$.cliente.cnpj"}, (
        "Não pare no primeiro erro: a nova tentativa precisa de todos de uma vez. "
        f"Veio: {erros}")



# ---------- missão 2: o seu montador de contexto ----------

POR_CARACTERE = len


def _item(id_, n, prioridade=1, obrigatorio=False, resumo=None, letra="x"):
    it = {"id": id_, "texto": (letra * n), "prioridade": prioridade, "obrigatorio": obrigatorio}
    if resumo is not None:
        it["resumo"] = "r" * resumo
    return it


def _montar(itens, orcamento, estimar=POR_CARACTERE):
    blocos, relatorio = contexto.montar_contexto(itens, orcamento, estimar)
    assert sum(estimar(t) for _, t in blocos) <= orcamento, (
        f"Os blocos somam {sum(estimar(t) for _, t in blocos)} tokens e o orçamento é {orcamento}.")
    return blocos, {r["id"]: r["acao"] for r in relatorio}, relatorio


def test_contexto_tudo_cabe_inteiro():
    itens = [_item("a", 10, 2), _item("b", 10, 1), _item("c", 10, 3)]
    blocos, acoes, relatorio = _montar(itens, 1000)
    assert [i for i, _ in blocos] == ["a", "b", "c"], "Com orçamento folgado, tudo entra, na ordem original."
    assert set(acoes.values()) == {"inteiro"} and [t for _, t in blocos] == ["x" * 10] * 3
    assert [r["tokens"] for r in relatorio] == [10, 10, 10], "relatorio[i]['tokens'] = estimar_tokens(texto incluído)."


def test_contexto_prioridade_decide_quem_entra():
    itens = [_item("sistema", 10, 1, True), _item("doc_a", 40, 1), _item("doc_b", 40, 3), _item("doc_c", 40, 2)]
    blocos, acoes, _ = _montar(itens, 100)
    assert acoes == {"sistema": "inteiro", "doc_a": "inteiro", "doc_b": "omitido", "doc_c": "inteiro"}, (
        f"Decida pela prioridade (1 antes de 2 antes de 3). Veio: {acoes}")


def test_contexto_preserva_a_ordem_original():
    itens = [_item("instrucoes", 20, 1, True), _item("exemplo", 30, 3), _item("historico", 30, 2),
             _item("documento", 20, 1, True), _item("pergunta", 10, 1, True)]
    blocos, _, _ = _montar(itens, 1000)
    assert [i for i, _ in blocos] == ["instrucoes", "exemplo", "historico", "documento", "pergunta"], (
        "A prioridade decide QUEM entra, não a POSIÇÃO: devolva os blocos na ordem original da lista "
        "(instruções no topo, pergunta no fim).")


def test_contexto_empate_vale_a_ordem_original():
    itens = [_item("s", 10, 1, True), _item("primeiro", 50, 2), _item("segundo", 50, 2)]
    _, acoes, _ = _montar(itens, 70)
    assert acoes["primeiro"] == "inteiro" and acoes["segundo"] == "omitido", (
        f"No empate de prioridade, o que vem antes na lista é decidido antes. Veio: {acoes}")


def test_contexto_usa_resumo_antes_de_truncar():
    itens = [_item("s", 50, 1, True), _item("exemplo", 100, 2, resumo=30)]
    blocos, acoes, _ = _montar(itens, 100)
    assert acoes["exemplo"] == "resumo" and dict(blocos)["exemplo"] == "r" * 30, (
        f"Se o texto inteiro não cabe e o resumo cabe, use o resumo. Veio: {acoes}")


def test_contexto_trunca_com_aviso_e_maior_prefixo():
    texto_len = 300
    itens = [_item("s", 20, 1, True), _item("historico", texto_len, 2, letra="h")]
    orcamento = 200
    blocos, acoes, _ = _montar(itens, orcamento)
    assert acoes["historico"] == "truncado", f"Sobram 180 tokens: o histórico deve ser truncado. Veio: {acoes}"
    bloco = dict(blocos)["historico"]
    aviso = contexto.AVISO_TRUNCADO.format(id="historico", tokens=texto_len)
    assert bloco.endswith(aviso), "O trecho truncado deve terminar com AVISO_TRUNCADO preenchido (id e tokens do texto inteiro)."
    k = len(bloco) - len(aviso)
    assert k >= 1 and bloco[:k] == "h" * k, "O trecho deve ser um prefixo do texto original."
    assert k == 180 - len(aviso), (
        f"Use o MAIOR prefixo que cabe: esperava {180 - len(aviso)} caracteres antes do aviso, veio {k}.")


def test_contexto_omite_quando_sobra_pouco():
    itens = [_item("s", 90, 1, True), _item("doc", 50, 2)]
    _, acoes, relatorio = _montar(itens, 100)
    assert acoes["doc"] == "omitido", "Com menos de MIN_TRUNCAR tokens sobrando, o item é omitido."
    assert [r["tokens"] for r in relatorio] == [90, 0], "Item omitido tem tokens = 0 no relatório."


def test_contexto_obrigatorio_que_nao_cabe_e_erro():
    with pytest.raises(ValueError):
        contexto.montar_contexto([_item("s", 80, 1, True), _item("q", 30, 1, True)], 100, POR_CARACTERE)


@pytest.mark.parametrize("estimar", [len, lambda t: len(t.split()), lambda t: math.ceil(len(t) / 4)],
                         ids=["caractere", "palavra", "quatro-caracteres"])
def test_contexto_nunca_estoura_o_orcamento(estimar):
    rnd = random.Random(42)
    palavras = "pedido cliente total frete café açúcar boleto entrega nota fiscal".split()
    for caso in range(40):
        itens = []
        for i in range(rnd.randint(2, 7)):
            texto = " ".join(rnd.choice(palavras) for _ in range(rnd.randint(5, 120)))
            it = {"id": f"i{i}", "texto": texto, "prioridade": rnd.randint(1, 4), "obrigatorio": i == 0}
            if rnd.random() < 0.4:
                it["resumo"] = texto[: len(texto) // 4] or "x"
            itens.append(it)
        orcamento = estimar(itens[0]["texto"]) + rnd.randint(0, 400)
        blocos, relatorio = contexto.montar_contexto(itens, orcamento, estimar)
        total = sum(estimar(t) for _, t in blocos)
        assert total <= orcamento, f"Caso {caso}: os blocos somam {total} tokens e o orçamento é {orcamento}."
        assert [r["id"] for r in relatorio] == [it["id"] for it in itens], "O relatório tem um item por entrada, na ordem original."
        assert [i for i, _ in blocos] == [r["id"] for r in relatorio if r["acao"] != "omitido"]


# ---------- missão 3: extrações gravadas pelo extrair.py ----------

def _linhas():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode a Aula 0 e depois: uv run aula-1-8/extrair.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("extracoes",) in tabelas, "A tabela lab.extracoes não existe. Rode: uv run aula-1-8/extrair.py"
        cols = ["doc_id", "tentativa", "tokens_estimados", "acoes", "resposta", "valido", "erros", "n_erros",
                "tokens_entrada", "tokens_saida", "erro"]
        linhas = con.execute(f"SELECT {', '.join(cols)} FROM lab.extracoes ORDER BY doc_id, tentativa").fetchall()
    finally:
        con.close()
    return [dict(zip(cols, l)) for l in linhas]


def _finais():
    finais = {}
    for l in _linhas():
        finais[l["doc_id"]] = l
    return finais


def _json(texto):
    t = (texto or "").strip()
    try:
        return json.loads(t[t.find("{"): t.rfind("}") + 1])
    except ValueError:
        return None


def test_extracoes_completas_e_sem_erro():
    linhas = _linhas()
    docs = {l["doc_id"] for l in linhas}
    faltando = {d["id"] for d in DOCUMENTOS} - docs
    assert not faltando, f"Faltam documentos em lab.extracoes: {sorted(faltando)}. Rode: uv run aula-1-8/extrair.py"
    erros = sorted({l["doc_id"] for l in linhas if l["erro"]})
    assert not erros, f"Chamadas com erro: {erros}. Confira o login (claude auth status --text) e rode de novo."
    assert all(l["tokens_entrada"] > 0 for l in linhas), "Toda tentativa deve registrar os tokens de entrada (usage)."


def test_extracoes_nova_tentativa_so_depois_de_falha():
    por_doc = {}
    for l in _linhas():
        por_doc.setdefault(l["doc_id"], []).append(l)
    assert sum(len(v) for v in por_doc.values()) <= len(DOCUMENTOS) * MAX_TENTATIVAS
    for doc, ls in por_doc.items():
        assert [l["tentativa"] for l in ls] == list(range(1, len(ls) + 1)) and len(ls) <= MAX_TENTATIVAS, (
            f"{doc}: as tentativas devem ser 1 ou 1 e 2. Veio: {[l['tentativa'] for l in ls]}")
        for anterior in ls[:-1]:
            assert not anterior["valido"] and anterior["erros"], (
                f"{doc}: só há nova tentativa quando a anterior foi inválida, com os erros registrados.")
        assert not ls[-1]["valido"] or not ls[-1]["erros"], f"{doc}: tentativa válida não deve ter erros."


def test_extracoes_validas_respeitam_o_contrato():
    validas = [l for l in _linhas() if l["valido"]]
    assert validas, "Nenhuma extração válida em lab.extracoes."
    for l in validas:
        p = _json(l["resposta"])
        onde = f"{l['doc_id']} (tentativa {l['tentativa']})"
        assert isinstance(p, dict) and set(p) == set(ESQUEMA_PEDIDO["required"]), (
            f"{onde} foi marcada como válida, mas os campos não batem com o esquema. Seu validar() deixou passar.")
        assert re.fullmatch(r"PC-\d{5}", p["numero_pedido"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["data"]), onde
        assert p["cliente"]["uf"] in UFS and set(p["cliente"]) == {"razao_social", "cnpj", "uf"}, onde
        assert p["itens"] and all(isinstance(i["quantidade"], int) and not isinstance(i["quantidade"], bool)
                                  and i["quantidade"] >= 1 for i in p["itens"]), onde
        soma = sum(i["quantidade"] * i["preco_unitario"] for i in p["itens"]) + p["frete"]
        assert abs(soma - p["valor_total"]) <= 0.01, f"{onde}: válida, mas itens + frete não batem com o total."


def test_extracoes_contexto_dentro_do_orcamento():
    linhas = _linhas()
    acima = [(l["doc_id"], l["tentativa"], l["tokens_estimados"]) for l in linhas if l["tokens_estimados"] > ORCAMENTO]
    assert not acima, f"Prompts acima do orçamento de {ORCAMENTO} tokens: {acima}"
    p05 = next(l for l in linhas if l["doc_id"] == "p05" and l["tentativa"] == 1)
    assert "historico=truncado" in p05["acoes"], (
        f"No p05, o histórico longo deveria ter sido truncado pelo seu montador. Veio: {p05['acoes']}. "
        "Rode o extrair.py de novo depois de corrigir o contexto.py.")


def test_extracoes_batem_com_o_gabarito():
    finais = _finais()
    validos = sum(1 for l in finais.values() if l["valido"])
    assert validos >= 6, f"Só {validos}/8 pedidos terminaram válidos; esperava pelo menos 6. Veja os erros em lab.extracoes."
    certos = [d for d, l in finais.items()
              if (_json(l["resposta"]) or {}).get("numero_pedido") == GABARITO[d]["numero_pedido"]]
    assert len(certos) >= 6, f"O número do pedido bate com o gabarito em só {len(certos)}/8 documentos."


# ---------- missão 4: resumo_extracoes.py ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_resumo_bate_com_o_banco():
    assert RESUMO.exists(), "Crie labs/aula-1-8/resumo_extracoes.py com o Claude Code (missão 4 do LAB.md)."
    r = subprocess.run([sys.executable, str(RESUMO)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "resumo_extracoes.py terminou com erro:\n" + (r.stderr or r.stdout)[-1500:]
    saida = _sem_acento(r.stdout)
    linhas = _linhas()
    esperado = {
        "validos na primeira tentativa": sum(1 for l in linhas if l["tentativa"] == 1 and l["valido"]),
        "validos no final": sum(1 for l in _finais().values() if l["valido"]),
    }
    for rotulo, valor in esperado.items():
        achado = re.search(rf"{rotulo}\s*:\s*(\d+)\s*/\s*8", saida)
        assert achado, f"resumo_extracoes.py deve imprimir uma linha no formato '{rotulo}: N/8'."
        assert int(achado.group(1)) == valor, f"'{rotulo}' impresso: {achado.group(1)}/8; no banco: {valor}/8."
    achado = re.search(r"tokens de entrada\s*:\s*([\d.]+)", saida)
    assert achado, "resumo_extracoes.py deve imprimir 'tokens de entrada: N' (soma de todas as tentativas)."
    assert int(achado.group(1).replace(".", "")) == sum(l["tokens_entrada"] for l in linhas), (
        "A soma de tokens de entrada impressa não bate com lab.extracoes.")


# ---------- missão 5: relatório ----------

def _secoes():
    assert RELATORIO.exists(), "Escreva labs/aula-1-8/RELATORIO.md (missão 5 do LAB.md)."
    texto = _sem_acento(RELATORIO.read_text(encoding="utf-8"))
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {p.splitlines()[0].strip(): p for p in partes}


def test_relatorio_tem_as_secoes_e_a_conta_de_producao():
    secoes = _secoes()
    for nome in ("contexto", "extracao", "producao"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais. Escreva a conclusão com os números."
    producao = secoes["producao"]
    assert re.search(r"(us\$|\$)\s*\d", producao), "A seção ## Produção deve trazer a conta de custo em US$."
    assert "tentativa" in producao, "A seção ## Produção deve usar a taxa de nova tentativa que você mediu."
