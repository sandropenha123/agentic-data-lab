"""Testes automáticos do lab da Aula 0.

Rodar a partir da pasta labs:
    uv run pytest aula-0

Cada teste explica, quando falha, o que fazer. A skill "lab" do Claude Code usa estes testes
para calcular 70% da nota do lab.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]                      # E:\Curso-IA
DADOS = RAIZ / "dados"
BANCO = DADOS / "curso.duckdb"
CHECKLIST = DADOS / "checklist_aula0.json"
DESAFIO = AQUI / "desafio.py"


# ---------- missão 1: ferramentas ----------

def test_python_310_ou_superior():
    assert sys.version_info >= (3, 10), "Instale o Python 3.10 ou superior (o uv pode cuidar disso)."


@pytest.mark.parametrize("ferramenta", ["uv", "git", "claude"])
def test_ferramenta_no_terminal(ferramenta):
    dica = {
        "uv": "Instale o uv (passo 3.1 do texto) e abra um terminal novo.",
        "git": "Instale o Git for Windows e abra um terminal novo.",
        "claude": "Instale o Claude Code de linha de comando: irm https://claude.ai/install.ps1 | iex (passo 3.2).",
    }[ferramenta]
    assert shutil.which(ferramenta), f"'{ferramenta}' não está no PATH. {dica}"


def test_sem_chave_de_api_no_ambiente():
    definidas = [n for n in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN") if os.environ.get(n)]
    assert not definidas, f"{', '.join(definidas)} está definida: o uso seria cobrado na API. Remova a variável (passo 3.3)."


# ---------- missão 2: checklist ----------

def _checklist():
    assert CHECKLIST.exists(), "Rode o checklist primeiro: uv run aula-0/checklist.py"
    return {i["item"]: i for i in json.loads(CHECKLIST.read_text(encoding="utf-8"))["itens"]}


def test_checklist_rodou():
    itens = _checklist()
    assert len(itens) >= 8, "O checklist parece incompleto. Rode de novo: uv run aula-0/checklist.py"


def test_agent_sdk_respondeu_com_a_assinatura():
    item = _checklist().get("Agent SDK responde")
    assert item and item["ok"], f"O Agent SDK não respondeu: {item and item['detalhe']}. Confira o login (claude auth status --text)."


def test_banco_do_curso_criado():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode o checklist."


# ---------- missão 3: desafio com o Claude Code ----------

def _rodar_desafio():
    assert DESAFIO.exists(), "Crie labs/aula-0/desafio.py com o Claude Code (missão 3 do LAB.md)."
    r = subprocess.run([sys.executable, str(DESAFIO)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, cwd=str(AQUI))
    assert r.returncode == 0, "desafio.py terminou com erro:\n" + (r.stderr or r.stdout)[-1200:]
    return r.stdout


def _consultar(sql):
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_desafio_cria_tabela_ambiente_com_as_colunas_pedidas():
    _rodar_desafio()
    colunas = {r[0] for r in _consultar(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'lab' AND table_name = 'ambiente'")}
    assert colunas, "A tabela lab.ambiente não existe no dados/curso.duckdb."
    faltam = {"item", "ok", "detalhe"} - colunas
    assert not faltam, f"Faltam colunas em lab.ambiente: {', '.join(sorted(faltam))}."


def test_desafio_grava_uma_linha_por_item_do_checklist():
    _rodar_desafio()
    n = _consultar("SELECT count(*) FROM lab.ambiente")[0][0]
    esperado = len(_checklist())
    assert n == esperado, f"lab.ambiente tem {n} linhas; o checklist tem {esperado} itens."


def test_desafio_e_idempotente():
    _rodar_desafio()
    antes = _consultar("SELECT count(*) FROM lab.ambiente")[0][0]
    _rodar_desafio()
    depois = _consultar("SELECT count(*) FROM lab.ambiente")[0][0]
    assert antes == depois, f"Rodar duas vezes mudou o número de linhas ({antes} → {depois}). O script deve ser idempotente."


def test_desafio_imprime_a_tabela():
    saida = _rodar_desafio()
    assert "Agent SDK" in saida, "O desafio deve imprimir a tabela no terminal (com o item 'Agent SDK responde')."
