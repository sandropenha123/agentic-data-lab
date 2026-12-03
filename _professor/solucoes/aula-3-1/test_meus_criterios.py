"""Testes dos critérios que eu acrescentei na spec (CA-09 e CA-10)."""
import csv
import os
import subprocess
import sys
from pathlib import Path

PROGRAMA = Path(__file__).resolve().parent / "resumo_vendas.py"
CAB = "id_venda,data,loja,produto,quantidade,preco_unitario\n"


def _rodar(entrada, saida):
    return subprocess.run([sys.executable, str(PROGRAMA), str(entrada), "--saida", str(saida)],
                          capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def _ler(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_ca09_bom_do_excel(tmp_path):
    corpo = CAB + "V1,2026-01-05,Centro,caderno,2,18.90\n"
    (tmp_path / "com_bom.csv").write_bytes(b"\xef\xbb\xbf" + corpo.encode("utf-8"))
    (tmp_path / "sem_bom.csv").write_text(corpo, encoding="utf-8")
    assert _rodar(tmp_path / "com_bom.csv", tmp_path / "a").returncode == 0
    _rodar(tmp_path / "sem_bom.csv", tmp_path / "b")
    assert (tmp_path / "a" / "resumo_mensal.csv").read_bytes() == (tmp_path / "b" / "resumo_mensal.csv").read_bytes()


def test_ca10_linhas_em_branco_sao_ignoradas(tmp_path):
    texto = CAB + "V1,2026-01-05,Centro,caderno,2,18.90\n\nV2,2026-13-01,Centro,caderno,1,18.90\n"
    (tmp_path / "v.csv").write_text(texto, encoding="utf-8")
    _rodar(tmp_path / "v.csv", tmp_path / "o")
    rej = _ler(tmp_path / "o" / "rejeitadas.csv")
    assert [(r["linha"], r["motivo"]) for r in rej] == [("4", "data_invalida")]
    assert _ler(tmp_path / "o" / "resumo_mensal.csv")[0]["pedidos"] == "1"
