"""Testes automáticos do lab da Aula 3.1 (SDD com Claude Code).

Rodar a partir da pasta labs:
    uv run pytest aula-3-1                 # tudo
    uv run pytest aula-3-1 -k spec         # só a spec (missão 1)
    uv run pytest aula-3-1 -k "plano or tarefas"
    uv run pytest aula-3-1 -k ca0          # só os testes de aceitação da implementação
"""
import csv
import importlib.util
import os
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent


def _carregar(nome_unico: str, arquivo: Path):
    """Importa um módulo pelo caminho, com nome único (outros labs também têm um gerar_vendas.py)."""
    spec = importlib.util.spec_from_file_location(nome_unico, arquivo)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome_unico] = modulo
    spec.loader.exec_module(modulo)
    return modulo


gerar_vendas = _carregar("aula31_gerar_vendas", AQUI / "gerar_vendas.py")

ENTREGAS = AQUI / "entregas"
PROGRAMA = AQUI / "resumo_vendas.py"
MEUS_TESTES = AQUI / "test_meus_criterios.py"
RELATORIO = AQUI / "RELATORIO.md"
CABECALHO = "id_venda,data,loja,produto,quantidade,preco_unitario\n"
MINIMOS = [f"CA-0{i}" for i in range(1, 9)]
AMBIENTE = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}  # acentos no stderr do Windows


# ---------- utilidades ----------

def _norm(t: str) -> str:
    """Minúsculas e sem acento, para comparar títulos e palavras-chave."""
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def _ler(nome: str) -> str:
    arq = ENTREGAS / nome
    assert arq.exists(), f"Crie labs/aula-3-1/entregas/{nome} (copie o modelo de modelos/{nome} e preencha)."
    texto = arq.read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", texto, flags=re.S)  # os comentários do modelo não contam como conteúdo


def _sem_modelo(nome: str) -> None:
    assert "escreva aqui" not in _norm(_ler(nome)), (
        f"entregas/{nome} ainda tem o texto do modelo ('(escreva aqui ...)'): troque cada um pelo seu conteúdo.")


def _secoes(texto: str) -> dict:
    partes = re.split(r"^##\s+", texto, flags=re.MULTILINE)[1:]
    return {_norm(p.splitlines()[0].strip()): p for p in partes}


def _criterios(spec: str) -> dict:
    """{'CA-01': texto do critério} a partir da seção Critérios de aceitação."""
    sec = _secoes(spec).get("criterios de aceitacao", "")
    pedacos = re.split(r"(?m)^\s*[-*]\s*\**\s*(CA-\d{2})\s*\**\s*[:.)\-]?", sec)
    return {pedacos[i]: pedacos[i + 1] for i in range(1, len(pedacos) - 1, 2)}


def _ids(texto: str) -> set:
    return set(re.findall(r"CA-\d{2}", texto))


def _rodar(entrada: Path, saida: Path, *extra: str):
    assert PROGRAMA.exists(), "Falta labs/aula-3-1/resumo_vendas.py."
    r = subprocess.run([sys.executable, str(PROGRAMA), str(entrada), "--saida", str(saida), *extra],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=AMBIENTE)
    if "NotImplementedError" in r.stderr:
        pytest.fail("resumo_vendas.py ainda não foi implementado (NotImplementedError). "
                    "Siga a missão 4 do LAB.md: implemente com o Claude Code, tarefa por tarefa.")
    return r


def _csv(caminho: Path) -> list:
    assert caminho.exists(), f"O programa não gravou {caminho.name} na pasta de --saida."
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _entrada(tmp_path: Path, linhas: list, nome="vendas.csv") -> Path:
    arq = tmp_path / nome
    arq.write_text(CABECALHO + "".join(l + "\n" for l in linhas), encoding="utf-8")
    return arq


BASICO = [
    "V1,2026-01-05,Centro,caderno,2,18.90",
    "V2,2026-01-20,Centro,caneta azul,10,3.50",
    "V3,2026-01-21,Norte,mochila,1,149.90",
    "V4,2026-02-02,Centro,agenda 2026,1,42.00",
    "V5,2026-02-10,Centro,estojo,3,27.40",
]


# ---------- missão 1: a spec ----------

def test_spec_tem_as_secoes_exigidas():
    _sem_modelo("spec.md")
    secoes = _secoes(_ler("spec.md"))
    for nome in ("problema", "escopo", "entradas e saidas", "criterios de aceitacao", "fora de escopo"):
        assert nome in secoes, f"Falta a seção '## {nome}' em entregas/spec.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 80, f"A seção '## {nome}' da spec está curta demais: escreva o conteúdo."


def test_spec_criterios_no_formato_dado_quando_entao():
    crit = _criterios(_ler("spec.md"))
    assert len(crit) >= 10, (f"A spec tem {len(crit)} critérios; o mínimo é 10 (os 8 obrigatórios e pelo menos 2 seus). "
                             "Cada critério é um item de lista começando com o id, ex.: '- **CA-01**: Dado ..., quando ..., então ...'.")
    ruins = [i for i, t in crit.items() if not re.search(r"\bdado\b.*\bquando\b.*\bentao\b", _norm(t), re.S)]
    assert not ruins, f"Critérios fora do formato dado-quando-então (nessa ordem): {', '.join(ruins)}."


def test_spec_cobre_os_criterios_minimos():
    faltando = [c for c in MINIMOS if c not in _criterios(_ler("spec.md"))]
    assert not faltando, f"Faltam os critérios obrigatórios {', '.join(faltando)} (veja a tabela do LAB.md)."


def test_spec_fora_de_escopo_tem_itens():
    sec = _secoes(_ler("spec.md")).get("fora de escopo", "")
    itens = re.findall(r"(?m)^\s*[-*]\s+\S", sec)
    assert len(itens) >= 2, "Liste pelo menos 2 itens em '## Fora de escopo': o que a ferramenta NÃO faz nesta versão."


# ---------- missão 2: plano e tarefas ----------

def test_plano_tem_as_secoes_exigidas():
    _sem_modelo("plano.md")
    secoes = _secoes(_ler("plano.md"))
    for nome in ("abordagem", "modulos e funcoes", "estrategia de testes", "riscos"):
        assert nome in secoes, f"Falta a seção '## {nome}' em entregas/plano.md."
        assert len(secoes[nome].strip()) >= 60, f"A seção '## {nome}' do plano está curta demais."


def test_plano_referencia_todos_os_criterios():
    faltando = sorted(set(_criterios(_ler("spec.md"))) - _ids(_ler("plano.md")))
    assert not faltando, f"O plano não diz como atender {', '.join(faltando)}. Cite cada critério da spec no plano."


def _tarefas():
    return re.findall(r"(?m)^\s*[-*]\s*\[([ xX])\]\s*(T\d{2})\b(.*)$", _ler("tarefas.md"))


def test_tarefas_pequenas_e_ligadas_a_criterios():
    _sem_modelo("tarefas.md")
    tarefas = _tarefas()
    assert len(tarefas) >= 5, "entregas/tarefas.md precisa de pelo menos 5 tarefas no formato '- [ ] T01 ... (CA-01)'."
    sem = [t for _, t, resto in tarefas if not _ids(resto)]
    assert not sem, f"Toda tarefa cita, na mesma linha, os critérios que ela atende. Sem critério: {', '.join(sem)}."
    descobertos = sorted(set(_criterios(_ler("spec.md"))) - _ids(" ".join(r for _, _, r in tarefas)))
    assert not descobertos, f"Nenhuma tarefa cobre {', '.join(descobertos)}."


def test_tarefas_concluidas():
    tarefas = _tarefas()
    abertas = [t for marca, t, _ in tarefas if marca == " "]
    assert tarefas and not abertas, f"Marque com [x] as tarefas concluídas. Em aberto: {', '.join(abertas) or 'nenhuma tarefa'}."


# ---------- missão 4: testes de aceitação (critérios mínimos) ----------

def test_ca01_resumo_por_mes_e_loja(tmp_path):
    r = _rodar(_entrada(tmp_path, BASICO), tmp_path / "out")
    assert r.returncode == 0, f"Com entrada válida, o código de saída deve ser 0 (veio {r.returncode}).\n{r.stderr[-800:]}"
    linhas = _csv(tmp_path / "out" / "resumo_mensal.csv")
    assert linhas and list(linhas[0]) == ["mes", "loja", "pedidos", "itens", "receita", "ticket_medio"], (
        "O cabeçalho de resumo_mensal.csv deve ser: mes,loja,pedidos,itens,receita,ticket_medio")
    obtido = {(l["mes"], l["loja"]): (l["pedidos"], l["itens"], l["receita"]) for l in linhas}
    assert obtido == {("2026-01", "Centro"): ("2", "12", "72.80"), ("2026-01", "Norte"): ("1", "1", "149.90"),
                      ("2026-02", "Centro"): ("2", "4", "124.20")}, f"Resumo diferente do esperado: {obtido}"


def test_ca02_ticket_medio_arredonda_meio_para_cima(tmp_path):
    # receita 2.25 em 2 pedidos: ticket exato 1.125 -> 1.13. round(1.125, 2) do Python dá 1.12 (arredonda para o par).
    r = _rodar(_entrada(tmp_path, ["A1,2026-03-01,Norte,caneta azul,1,1.00", "A2,2026-03-02,Norte,caneta azul,1,1.25"]),
               tmp_path / "out")
    assert r.returncode == 0, r.stderr[-800:]
    linha = _csv(tmp_path / "out" / "resumo_mensal.csv")[0]
    assert linha["receita"] == "2.25", f"receita deveria ser 2.25, veio {linha['receita']}"
    assert linha["ticket_medio"] == "1.13", (
        f"ticket_medio deveria ser 1.13 (1.125 arredondado meio para cima), veio {linha['ticket_medio']}. "
        "Use decimal.Decimal com ROUND_HALF_UP: float com round() ou f'{x:.2f}' dá 1.12.")


def test_ca02_ticket_medio_divide_pelos_pedidos_e_nao_pelos_itens(tmp_path):
    # A1: 3 x 10.00 = 30.00; A2: 1 x 5.00 = 5.00 -> receita 35.00, 2 pedidos, 4 itens.
    linhas = ["A1,2026-03-01,Norte,caderno,3,10.00", "A2,2026-03-02,Norte,caderno,1,5.00"]
    r = _rodar(_entrada(tmp_path, linhas), tmp_path / "out")
    assert r.returncode == 0, r.stderr[-800:]
    linha = _csv(tmp_path / "out" / "resumo_mensal.csv")[0]
    assert (linha["pedidos"], linha["itens"], linha["receita"]) == ("2", "4", "35.00"), f"Resumo inesperado: {linha}"
    assert linha["ticket_medio"] == "17.50", (
        f"ticket_medio deveria ser 17.50 (35.00 ÷ 2 pedidos), veio {linha['ticket_medio']}. "
        "O ticket médio divide a receita pelos pedidos, e não pelos itens.")


def test_ca03_ordem_por_mes_e_loja(tmp_path):
    linhas = ["B1,2026-02-01,Norte,caderno,1,18.90", "B2,2026-01-03,Online,caderno,1,18.90",
              "B3,2026-02-01,Centro,caderno,1,18.90", "B4,2026-01-09,Centro,caderno,1,18.90"]
    _rodar(_entrada(tmp_path, linhas), tmp_path / "out")
    ordem = [(l["mes"], l["loja"]) for l in _csv(tmp_path / "out" / "resumo_mensal.csv")]
    assert ordem == sorted(ordem) and len(ordem) == 4, f"As linhas devem vir ordenadas por mes e depois por loja: {ordem}"


@pytest.mark.parametrize("linha, motivo", [
    ("C2,2026-02-30,Centro,caderno,1,18.90", "data_invalida"),
    ("C2,31/03/2026,Centro,caderno,1,18.90", "data_invalida"),
    ("C2,2026-01-10,  ,caderno,1,18.90", "loja_vazia"),
    ("C2,2026-01-10,Centro,caderno,0,18.90", "quantidade_invalida"),
    ("C2,2026-01-10,Centro,caderno,1.5,18.90", "quantidade_invalida"),
    ("C2,2026-01-10,Centro,caderno,1,-3.50", "preco_invalido"),
    ('C2,2026-01-10,Centro,caderno,1,"12,90"', "preco_invalido"),
])
def test_ca04_rejeita_linha_invalida_com_motivo(tmp_path, linha, motivo):
    _rodar(_entrada(tmp_path, ["C1,2026-01-10,Centro,caderno,1,18.90", linha]), tmp_path / "out", "--max-rejeicao", "1")
    rej = _csv(tmp_path / "out" / "rejeitadas.csv")
    assert [(r["linha"], r["id_venda"], r["motivo"]) for r in rej] == [("3", "C2", motivo)], (
        f"Esperava a linha 3 (o cabeçalho é a linha 1) rejeitada com motivo '{motivo}'; veio {rej}")
    resumo = _csv(tmp_path / "out" / "resumo_mensal.csv")
    assert [l["pedidos"] for l in resumo] == ["1"], "A linha rejeitada não pode entrar no resumo."


@pytest.mark.parametrize("data, loja, qtd, preco, motivo", [
    ("2026-02-30", "  ", "0", "-1", "data_invalida"),
    ("2026-01-10", "  ", "0", "-1", "loja_vazia"),
    ("2026-01-10", "Centro", "0", "-1", "quantidade_invalida"),
    ("2026-01-10", "Centro", "1", "-1", "preco_invalido"),
])
def test_ca04_com_varios_problemas_vale_o_primeiro_motivo_na_ordem(tmp_path, data, loja, qtd, preco, motivo):
    linhas = ["C1,2026-01-10,Centro,caderno,1,18.90", f"C2,{data},{loja},caderno,{qtd},{preco}"]
    _rodar(_entrada(tmp_path, linhas), tmp_path / "out", "--max-rejeicao", "1")
    rej = _csv(tmp_path / "out" / "rejeitadas.csv")
    assert [(r["linha"], r["motivo"]) for r in rej] == [("3", motivo)], (
        f"A linha 3 tem mais de um problema; o motivo gravado deve ser o primeiro na ordem data_invalida, loja_vazia, "
        f"quantidade_invalida, preco_invalido (esperado '{motivo}'): {rej}")


def test_ca05_duplicada_e_rejeitada(tmp_path):
    linhas = ["D1,2026-01-10,Centro,caderno,1,18.90", "D2,2026-01-11,Centro,caderno,1,18.90",
              "D1,2026-01-10,Centro,caderno,1,18.90"]
    _rodar(_entrada(tmp_path, linhas), tmp_path / "out", "--max-rejeicao", "1")
    rej = [(r["linha"], r["id_venda"], r["motivo"]) for r in _csv(tmp_path / "out" / "rejeitadas.csv")]
    assert rej == [("4", "D1", "duplicada")], f"A segunda ocorrência de D1 (linha 4) deve ser rejeitada como 'duplicada': {rej}"
    assert _csv(tmp_path / "out" / "resumo_mensal.csv")[0]["receita"] == "37.80", "A duplicada não pode somar na receita."


def test_ca05_id_de_linha_rejeitada_nao_conta_como_ja_visto(tmp_path):
    linhas = ["F1,2026-02-30,Centro,caderno,1,18.90",   # rejeitada: data inválida
              "F1,2026-02-03,Centro,caderno,1,18.90"]   # mesmo id, agora válida: é a primeira linha ACEITA com esse id
    _rodar(_entrada(tmp_path, linhas), tmp_path / "out", "--max-rejeicao", "1")
    rej = [(r["linha"], r["id_venda"], r["motivo"]) for r in _csv(tmp_path / "out" / "rejeitadas.csv")]
    assert rej == [("2", "F1", "data_invalida")], (
        f"Só conta como 'já visto' o id de uma linha ACEITA. A linha 3 é válida e não é duplicada: {rej}")
    assert _csv(tmp_path / "out" / "resumo_mensal.csv")[0]["receita"] == "18.90", "A linha 3 deveria entrar no resumo."


def test_ca06_taxa_de_rejeicao_acima_do_limite(tmp_path):
    linhas = BASICO[:4] + ["E9,2026-13-01,Centro,caderno,1,18.90"]  # 1 de 5 = 20%
    r = _rodar(_entrada(tmp_path, linhas), tmp_path / "out")
    assert r.returncode == 1, f"Com 20% de rejeição e limite padrão de 5%, o código de saída deve ser 1 (veio {r.returncode})."
    assert "rejei" in _norm(r.stderr), "Avise no stderr que a taxa de rejeição passou do limite."
    assert (tmp_path / "out" / "resumo_mensal.csv").exists(), "Mesmo com o alerta, grave os arquivos para investigação."
    r2 = _rodar(_entrada(tmp_path, linhas, "v2.csv"), tmp_path / "out2", "--max-rejeicao", "0.25")
    assert r2.returncode == 0, "Com --max-rejeicao 0.25, 20% de rejeição está dentro do limite: código 0."


def test_ca06_taxa_exatamente_no_limite_nao_dispara(tmp_path):
    validas = [f"G{i},2026-01-{i:02d},Centro,caderno,1,10.00" for i in range(1, 20)]  # 19 válidas
    linhas = validas + ["G99,2026-13-01,Centro,caderno,1,10.00"]                       # 1 de 20 = 5%
    r = _rodar(_entrada(tmp_path, linhas), tmp_path / "out")
    assert r.returncode == 0, ("5% de rejeição com limite de 5% não passa do limite: 'acima de' é estritamente maior "
                               f"(use > e não >=). Código de saída: {r.returncode}.")
    r2 = _rodar(_entrada(tmp_path, linhas, "v2.csv"), tmp_path / "out2", "--max-rejeicao", "0.04")
    assert r2.returncode == 1, "Com --max-rejeicao 0.04, 5% de rejeição passa do limite: código 1."


def test_ca07_arquivo_inexistente(tmp_path):
    r = _rodar(tmp_path / "nao_existe.csv", tmp_path / "out")
    assert r.returncode == 2, f"Arquivo inexistente deve sair com código 2 (veio {r.returncode})."
    assert any(p in _norm(r.stderr) for p in ("nao encontrado", "nao existe", "inexistente")), (
        "Diga no stderr que o arquivo não foi encontrado (ou não existe).")
    assert "Traceback" not in r.stderr, "Erro de entrada é mensagem clara, não traceback."
    assert not (tmp_path / "out" / "resumo_mensal.csv").exists(), "Com erro de entrada, nenhum arquivo de saída é gravado."


def test_ca07_coluna_obrigatoria_ausente(tmp_path):
    arq = tmp_path / "sem_preco.csv"
    arq.write_text("id_venda,data,loja,produto,quantidade\nV1,2026-01-05,Centro,caderno,2\n", encoding="utf-8")
    r = _rodar(arq, tmp_path / "out")
    assert r.returncode == 2, f"Coluna obrigatória ausente deve sair com código 2 (veio {r.returncode})."
    assert "preco_unitario" in r.stderr, "A mensagem de erro deve dizer qual coluna falta (preco_unitario)."
    assert "Traceback" not in r.stderr, "Erro de entrada é mensagem clara, não traceback."
    assert not (tmp_path / "out" / "resumo_mensal.csv").exists(), "Com erro de entrada, nenhum arquivo de saída é gravado."


def test_ca08_execucao_idempotente(tmp_path):
    entrada = gerar_vendas.gerar(tmp_path / "vendas.csv", n=300)
    _rodar(entrada, tmp_path / "out")
    primeira = [(tmp_path / "out" / n).read_bytes() for n in ("resumo_mensal.csv", "rejeitadas.csv")]
    _rodar(entrada, tmp_path / "out")
    segunda = [(tmp_path / "out" / n).read_bytes() for n in ("resumo_mensal.csv", "rejeitadas.csv")]
    assert primeira == segunda, "Rodar duas vezes com a mesma entrada deve gerar arquivos idênticos, byte a byte."


def _valida(l: dict, ids: set) -> bool:
    try:
        q = l["quantidade"].strip()
        return bool(len(l["data"]) == 10 and date.fromisoformat(l["data"]) and l["loja"].strip()
                    and q.isdigit() and int(q) > 0 and Decimal(l["preco_unitario"]) > 0 and l["id_venda"] not in ids)
    except Exception:
        return False


def _resumo_independente(caminho: Path):
    """Conta feita aqui, sem olhar o seu código, para conferir o dataset inteiro."""
    grupos, ids, rejeitadas = defaultdict(lambda: [0, 0, Decimal(0)]), set(), 0
    with open(caminho, encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f):
            if not _valida(l, ids):
                rejeitadas += 1
                continue
            ids.add(l["id_venda"])
            g = grupos[(l["data"][:7], l["loja"].strip())]
            g[0] += 1
            g[1] += int(l["quantidade"])
            g[2] += int(l["quantidade"]) * Decimal(l["preco_unitario"])
    return {k: (str(v[0]), str(v[1]), str(v[2].quantize(Decimal("0.01"), ROUND_HALF_UP)),
                str((v[2] / v[0]).quantize(Decimal("0.01"), ROUND_HALF_UP))) for k, v in grupos.items()}, rejeitadas


def test_dataset_sintetico_bate_com_conta_independente(tmp_path):
    entrada = gerar_vendas.gerar(tmp_path / "vendas.csv")
    r = _rodar(entrada, tmp_path / "out")
    assert r.returncode == 0, f"No dataset sintético (cerca de 3% de rejeição), o código deve ser 0.\n{r.stderr[-800:]}"
    esperado, n_rej = _resumo_independente(entrada)
    linhas = _csv(tmp_path / "out" / "resumo_mensal.csv")
    obtido = {(l["mes"], l["loja"]): (l["pedidos"], l["itens"], l["receita"], l["ticket_medio"]) for l in linhas}
    diferentes = sorted(k for k in esperado if obtido.get(k) != esperado[k])
    assert not diferentes and len(obtido) == len(esperado), f"Grupos diferentes da conta independente: {diferentes[:5]}"
    assert len(_csv(tmp_path / "out" / "rejeitadas.csv")) == n_rej, f"Esperava {n_rej} linhas rejeitadas no dataset sintético."


# ---------- missão 5: os seus testes para os seus critérios ----------

def test_aluno_testou_os_criterios_extras():
    extras = sorted(c for c in _criterios(_ler("spec.md")) if c not in MINIMOS)
    assert len(extras) >= 2, "A spec precisa de pelo menos 2 critérios seus (CA-09 em diante)."
    assert MEUS_TESTES.exists(), "Escreva labs/aula-3-1/test_meus_criterios.py com um teste para cada critério seu."
    codigo = MEUS_TESTES.read_text(encoding="utf-8").lower()
    assert len(re.findall(r"^def test_", codigo, re.M)) >= len(extras), "Escreva pelo menos um teste por critério extra."
    sem = [c for c in extras if c.lower() not in codigo and c.lower().replace("-", "") not in codigo]
    assert not sem, f"Nenhum teste cita {', '.join(sem)}. Use o id no nome (test_ca09_...) ou no docstring."


def test_testes_do_aluno_passam():
    assert MEUS_TESTES.exists(), "Escreva labs/aula-3-1/test_meus_criterios.py (missão 5)."
    r = subprocess.run([sys.executable, "-m", "pytest", str(MEUS_TESTES), "-p", "no:cacheprovider", "-o", "addopts="],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, cwd=str(AQUI), env=AMBIENTE)
    assert r.returncode == 0, "Os seus testes não passam:\n" + r.stdout[-1500:]
    achado = re.search(r"(\d+) passed", r.stdout)
    assert achado and int(achado.group(1)) >= 2, "test_meus_criterios.py deve ter pelo menos 2 testes passando."


# ---------- missão 6: relatório ----------

def test_relatorio_tem_as_tres_secoes_com_conteudo():
    assert RELATORIO.exists(), "Escreva labs/aula-3-1/RELATORIO.md (missão 6 do LAB.md)."
    secoes = _secoes(RELATORIO.read_text(encoding="utf-8"))
    for nome in ("spec", "implementacao", "revisao"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais: conte o que aconteceu, com exemplos."
