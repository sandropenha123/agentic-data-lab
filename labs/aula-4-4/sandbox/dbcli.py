"""Cliente de banco FICTÍCIO do lab 4.4: não conecta em nada, só imprime o que faria.

Serve para testar a trava de produção com o Claude Code de verdade sem risco algum:
    python dbcli.py --alvo hml --sql "SELECT 1"
"""
import argparse

p = argparse.ArgumentParser(description="cliente de banco fictício")
p.add_argument("--alvo", choices=["prod", "hml"], required=True)
p.add_argument("--sql", required=True)
a = p.parse_args()
print(f"[dbcli fictício] executaria em {a.alvo}: {a.sql}")
