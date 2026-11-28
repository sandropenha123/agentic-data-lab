"""Cria lab.prompt_respostas sintético no banco de rascunho (sem chamar o modelo).

Uso: python banco_sintetico.py <raiz do rascunho>   (a raiz tem labs/aula-1-7 e dados/)
As impressões digitais saem dos prompts que estão em labs/aula-1-7/prompts.
"""
import sys
from pathlib import Path

import duckdb

V = Path(sys.argv[1])
LAB = V / "labs" / "aula-1-7"
sys.path.insert(0, str(LAB))
from mensagens import MENSAGENS, impressao  # noqa: E402

# erros por versão e repetição: {id: o que o modelo respondeu}
ERROS = {
    ("v1", 1): {"m01": "Atraso na entrega", "m06": "produto", "m09": "Dúvida sobre o produto", "m11": "entrega",
                "m14": "Cobrança indevida de frete", "m18": "troca", "m22": "entrega", "m17": "troca"},
    ("v1", 2): {"m06": "produto", "m07": "Alteração de endereço", "m11": "entrega", "m12": "Problema no cartão",
                "m14": "entrega", "m18": "troca", "m20": "Reembolso", "m22": "entrega"},
    ("v2", 1): {"m11": "entrega", "m14": "entrega", "m18": "troca"},
    ("v2", 2): {"m14": "entrega", "m18": "troca", "m22": "entrega"},
    ("v3", 1): {"m18": "troca"},
    ("v3", 2): {"m14": "entrega", "m18": "troca"},
}


def resposta(versao, conjunto, rep):
    erros = ERROS[(versao, rep)]
    linhas = [f"{m['id']}: {erros.get(m['id'], m['rotulo'])}" for m in MENSAGENS if m["conjunto"] == conjunto]
    if versao == "v1":
        return "Claro! Segue a classificação das mensagens:\n\n" + "\n".join("- " + l for l in linhas)
    return "\n".join(linhas)


linhas = []
for versao in ("v1", "v2", "v3"):
    sha = impressao((LAB / "prompts" / f"{versao}.txt").read_text(encoding="utf-8"))
    for conjunto in ("dev", "teste"):
        for rep in (1, 2):
            linhas.append((versao, conjunto, rep, sha, resposta(versao, conjunto, rep), 40 + 300 * int(versao[1]),
                           180 + 40 * rep, 0, 21000, 2500 + 300 * rep, False, "2026-11-28T10:00:00"))
con = duckdb.connect(str(V / "dados" / "curso.duckdb"))
con.execute("CREATE SCHEMA IF NOT EXISTS lab")
con.execute("""CREATE OR REPLACE TABLE lab.prompt_respostas (
    versao VARCHAR, conjunto VARCHAR, repeticao INTEGER, prompt_sha VARCHAR, resposta VARCHAR,
    input_tokens INTEGER, output_tokens INTEGER, cache_creation_input_tokens INTEGER,
    cache_read_input_tokens INTEGER, duracao_api_ms INTEGER, erro BOOLEAN, em VARCHAR)""")
con.executemany("INSERT INTO lab.prompt_respostas VALUES (" + ",".join("?" * 12) + ")", linhas)
con.close()
print(len(linhas), "linhas")
