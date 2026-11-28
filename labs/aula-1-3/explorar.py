"""Aula 1.3, missão 5: o mapa de atenção de duas frases de brinquedo, com as SUAS funções.

Os embeddings e os pesos das cabeças são feitos à mão (nada foi treinado), em 4 dimensões:
[assento, finanças, ação, gramática]. "banco" começa ambíguo: metade assento, metade finanças.

O script mostra:
1. o mapa de atenção de uma cabeça de "conteúdo" (atencao + máscara causal) nas duas frases;
2. o vetor de "banco" antes e depois da atenção, comparado com "assento" e "dinheiro";
3. os mapas de duas cabeças ao mesmo tempo (multi_cabeca): conteúdo e gramática.

Grava em dados/curso.duckdb (schema lab, tabelas recriadas):
- lab.atencao_mapa (frase, cabeca, i, token_i, j, token_j, peso), das duas cabeças de multi_cabeca;
- lab.atencao_contexto (frase, cos_assento_antes, cos_dinheiro_antes, cos_assento_depois, cos_dinheiro_depois).

Rodar a partir da pasta labs:
    uv run aula-1-3/explorar.py
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from atencao import atencao, codificacao_posicional, mascara_causal, multi_cabeca  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

#                  assento finanças ação gramática
EMB = {
    "sentei":   [1.0, 0.0, 1.0, 0.0],
    "paguei":   [0.0, 1.0, 1.0, 0.0],
    "boleto":   [0.0, 1.0, 0.0, 0.0],
    "banco":    [0.5, 0.5, 0.0, 0.0],
    "no":       [0.0, 0.0, 0.0, 1.0],
    "o":        [0.0, 0.0, 0.0, 1.0],
    "assento":  [1.0, 0.0, 0.0, 0.0],
    "dinheiro": [0.0, 1.0, 0.0, 0.0],
}
FRASES = ["sentei no banco", "paguei o boleto no banco"]
ESCALA_POSICAO = 0.1  # posição somada com peso pequeno, para não apagar o significado

# cabeça única de "conteúdo": compara assento, finanças e ação; ignora a gramática
W_CONTEUDO = np.diag([2.0, 2.0, 2.0, 0.0])

# duas cabeças de 2 colunas cada (d_model = 4):
# cabeça 0 (colunas 0-1) = conteúdo; cabeça 1 (colunas 2-3) = palavras gramaticais
WQ = np.zeros((4, 4))
WK = np.zeros((4, 4))
WQ[0, 0] = WQ[1, 1] = WK[0, 0] = WK[1, 1] = 2.0
WQ[2, 0] = WQ[2, 1] = WK[2, 0] = WK[2, 1] = 1.0
WQ[0, 2] = WQ[1, 2] = WQ[2, 2] = 1.0   # palavras de conteúdo perguntam...
WK[3, 2] = 3.0                          # ...e as gramaticais respondem
WV = np.eye(4)
WO = np.eye(4)
NOMES_CABECAS = ["conteúdo", "gramática"]
TONS = " ░▒▓█"


def entrada(frase):
    tokens = frase.split()
    x = np.array([EMB[t] for t in tokens]) + ESCALA_POSICAO * np.asarray(codificacao_posicional(len(tokens), 4))
    return tokens, x


def cos(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def mostrar(tokens, pesos, titulo):
    print(f"\n{titulo}")
    print(" " * 10 + "".join(f"{t:>9}" for t in tokens))
    for i, t in enumerate(tokens):
        celulas = "".join(f"{TONS[min(4, int(p * 5))] * 2} {p:4.2f} " for p in pesos[i])
        print(f"{t:>9} " + celulas)


def main():
    mapa, contexto = [], []
    for frase in FRASES:
        tokens, x = entrada(frase)
        n = len(tokens)
        saida, pesos = atencao(x @ W_CONTEUDO, x @ W_CONTEUDO, x, mascara_causal(n))
        pesos = np.asarray(pesos)
        mostrar(tokens, pesos, f'cabeça de conteúdo · "{frase}" (linha = quem pergunta, coluna = quem responde)')
        antes = np.array(EMB["banco"])
        depois = x[-1] + np.asarray(saida)[-1]  # conexão residual: o vetor original + o que a atenção trouxe
        linha = (frase, cos(antes, EMB["assento"]), cos(antes, EMB["dinheiro"]),
                 cos(depois, EMB["assento"]), cos(depois, EMB["dinheiro"]))
        contexto.append(linha)
        print(f"  banco antes:  cos com assento {linha[1]:.2f} · com dinheiro {linha[2]:.2f}")
        print(f"  banco depois: cos com assento {linha[3]:.2f} · com dinheiro {linha[4]:.2f}")

        _, pesos_mc = multi_cabeca(x, WQ, WK, WV, WO, 2, mascara_causal(n))
        pesos_mc = np.asarray(pesos_mc)
        for h, nome in enumerate(NOMES_CABECAS):
            mostrar(tokens, pesos_mc[h], f'multi_cabeca, cabeça {h} ({nome}) · "{frase}"')
            for i in range(n):
                for j in range(n):
                    mapa.append((frase, h, i, tokens[i], j, tokens[j], float(pesos_mc[h, i, j])))

    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("""CREATE OR REPLACE TABLE lab.atencao_mapa (frase VARCHAR, cabeca INTEGER, i INTEGER,
            token_i VARCHAR, j INTEGER, token_j VARCHAR, peso DOUBLE)""")
        con.executemany("INSERT INTO lab.atencao_mapa VALUES (?, ?, ?, ?, ?, ?, ?)", mapa)
        con.execute("""CREATE OR REPLACE TABLE lab.atencao_contexto (frase VARCHAR, cos_assento_antes DOUBLE,
            cos_dinheiro_antes DOUBLE, cos_assento_depois DOUBLE, cos_dinheiro_depois DOUBLE)""")
        con.executemany("INSERT INTO lab.atencao_contexto VALUES (?, ?, ?, ?, ?)", contexto)
    finally:
        con.close()
    print(f"\n{len(mapa)} pesos gravados em lab.atencao_mapa e {len(contexto)} linhas em lab.atencao_contexto.")


if __name__ == "__main__":
    main()
