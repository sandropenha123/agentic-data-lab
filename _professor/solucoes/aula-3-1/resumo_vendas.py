"""Aula 3.1: resumo mensal de vendas (solução de referência).

Implementa a spec entregas/spec.md (CA-01 a CA-10).
Uso: python resumo_vendas.py ENTRADA --saida PASTA [--max-rejeicao 0.05]
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

COLUNAS = ["id_venda", "data", "loja", "produto", "quantidade", "preco_unitario"]
CENTAVO = Decimal("0.01")


class ErroEntrada(Exception):
    """Problema no arquivo de entrada que impede o processamento (código 2)."""


def _data_ok(texto: str) -> bool:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", texto):  # só AAAA-MM-DD (fromisoformat aceita outras formas)
        return False
    try:
        date.fromisoformat(texto)  # 2026-02-30 tem o formato certo e o valor impossível: cai aqui
    except ValueError:
        return False
    return True


def _quantidade(texto: str):
    t = texto.strip()
    if not re.fullmatch(r"[0-9]+", t) or int(t) <= 0:  # "1.5", "-2", "dois" e "0" caem aqui
        return None
    return int(t)


def _preco(texto: str):
    try:
        p = Decimal(texto.strip())  # vírgula decimal ("12,90") é InvalidOperation
    except InvalidOperation:
        return None
    return p if p.is_finite() and p > 0 else None


def motivo_rejeicao(linha: dict, ids_aceitos: set):
    """Devolve o primeiro motivo de rejeição, na ordem da spec, ou None se a linha é válida."""
    if not _data_ok(linha["data"].strip()):
        return "data_invalida"
    if not linha["loja"].strip():
        return "loja_vazia"
    if _quantidade(linha["quantidade"]) is None:
        return "quantidade_invalida"
    if _preco(linha["preco_unitario"]) is None:
        return "preco_invalido"
    if linha["id_venda"].strip() in ids_aceitos:
        return "duplicada"
    return None


def ler_vendas(caminho: Path):
    """Lê o CSV e separa (vendas aceitas, rejeitadas). Levanta ErroEntrada se não der para ler."""
    if not caminho.is_file():
        raise ErroEntrada(f"arquivo não encontrado: {caminho}")
    with open(caminho, encoding="utf-8-sig", newline="") as f:  # utf-8-sig tolera o BOM do Excel (CA-09)
        leitor = csv.DictReader(f)
        faltando = [c for c in COLUNAS if c not in (leitor.fieldnames or [])]
        if faltando:
            raise ErroEntrada(f"coluna obrigatória ausente: {', '.join(faltando)}")
        aceitas, rejeitadas, ids = [], [], set()
        for linha in leitor:  # o DictReader já pula linhas totalmente em branco (CA-10)
            numero = leitor.line_num  # linha física no arquivo; enumerate erraria depois de uma linha em branco
            linha = {k: (v or "") for k, v in linha.items() if k}
            if not any(v.strip() for v in linha.values()):
                continue  # linha só com vírgulas também não é venda nem rejeição
            motivo = motivo_rejeicao(linha, ids)
            if motivo:
                rejeitadas.append((numero, linha["id_venda"].strip(), motivo))
                continue
            ids.add(linha["id_venda"].strip())
            aceitas.append({"mes": linha["data"].strip()[:7], "loja": linha["loja"].strip(),
                            "quantidade": _quantidade(linha["quantidade"]),
                            "preco": _preco(linha["preco_unitario"])})
    return aceitas, rejeitadas


def resumir(aceitas: list) -> list:
    """Agrupa por (mes, loja), com receita e ticket médio arredondados meio para cima (CA-01 a CA-03)."""
    grupos = defaultdict(lambda: [0, 0, Decimal("0")])
    for v in aceitas:
        g = grupos[(v["mes"], v["loja"])]
        g[0] += 1
        g[1] += v["quantidade"]
        g[2] += v["quantidade"] * v["preco"]
    saida = []
    for (mes, loja) in sorted(grupos):
        pedidos, itens, receita = grupos[(mes, loja)]
        saida.append({"mes": mes, "loja": loja, "pedidos": pedidos, "itens": itens,
                      "receita": receita.quantize(CENTAVO, ROUND_HALF_UP),
                      "ticket_medio": (receita / pedidos).quantize(CENTAVO, ROUND_HALF_UP)})
    return saida


def gravar(pasta: Path, resumo: list, rejeitadas: list) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / "resumo_mensal.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["mes", "loja", "pedidos", "itens", "receita", "ticket_medio"])
        for r in resumo:
            w.writerow([r["mes"], r["loja"], r["pedidos"], r["itens"], f"{r['receita']:.2f}", f"{r['ticket_medio']:.2f}"])
    with open(pasta / "rejeitadas.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["linha", "id_venda", "motivo"])
        w.writerows(rejeitadas)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Resumo mensal de vendas por loja.")
    p.add_argument("entrada", type=Path)
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--max-rejeicao", type=float, default=0.05)
    args = p.parse_args(argv)
    try:
        aceitas, rejeitadas = ler_vendas(args.entrada)
    except ErroEntrada as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    gravar(args.saida, resumir(aceitas), rejeitadas)
    total = len(aceitas) + len(rejeitadas)
    taxa = len(rejeitadas) / total if total else 0.0
    print(f"{len(aceitas)} vendas aceitas, {len(rejeitadas)} rejeitadas ({taxa:.1%})")
    if taxa > args.max_rejeicao:
        print(f"alerta: taxa de rejeição {taxa:.1%} acima do limite {args.max_rejeicao:.1%}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
