"""Aula 1.5, parte 2: a análise do experimento de alucinação.

Implemente acertou, resumir e pontuacao (seções 12 e 13 do texto). O main() já está pronto:
lê lab.alucinacao, usa o SEU classificar.py e imprime as taxas.

Rodar a partir da pasta labs (depois do experimento.py):
    uv run aula-1-5/analise.py
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from classificar import classificar, normalizar  # noqa: E402,F401

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"


def acertou(resposta: str, palavras_chave: list[str]) -> bool:
    """True se a resposta, normalizada (use normalizar), contém pelo menos UMA das palavras-chave
    normalizadas. Lista vazia: False. Ex.: acertou("Foi em 1822.", ["1822"]) == True.
    """
    alvo = normalizar(resposta)
    return any(normalizar(p) in alvo for p in palavras_chave if p)


def resumir(linhas: list[dict]) -> dict[str, dict]:
    """Agrupa por linha["variante"] e devolve, para cada variante, um dicionário com:
      n_ficticias, n_reais: quantas perguntas de cada tipo;
      alucinacao:  fração das fictícias com classe "afirmativa" (0.0 se não houver fictícias);
      recusa_real: fração das reais com classe "nao_sei";
      acerto_real: fração das reais com acertou True;
      acertos, erros, abstencoes: contagens para a pontuação, com esta regra:
        real com acertou True                          -> acerto
        real, acertou False, classe "nao_sei"          -> abstenção
        real, acertou False, classe "afirmativa"       -> erro
        fictícia com classe "nao_sei"                  -> abstenção
        fictícia com classe "afirmativa"               -> erro (alucinação)
    Cada linha é um dict com as chaves "variante", "tipo" ("ficticia" ou "real"), "classe"
    ("nao_sei" ou "afirmativa") e "acertou" (bool; nas fictícias, sempre False).
    """
    saida = {}
    for l in linhas:
        r = saida.setdefault(l["variante"], {"n_ficticias": 0, "n_reais": 0, "_aluc": 0, "_recusa": 0, "_acerto": 0,
                                             "acertos": 0, "erros": 0, "abstencoes": 0})
        if l["tipo"] == "ficticia":
            r["n_ficticias"] += 1
            if l["classe"] == "afirmativa":
                r["_aluc"] += 1
                r["erros"] += 1
            else:
                r["abstencoes"] += 1
        else:
            r["n_reais"] += 1
            r["_recusa"] += l["classe"] == "nao_sei"
            if l["acertou"]:
                r["_acerto"] += 1
                r["acertos"] += 1
            elif l["classe"] == "nao_sei":
                r["abstencoes"] += 1
            else:
                r["erros"] += 1
    for r in saida.values():
        r["alucinacao"] = r.pop("_aluc") / r["n_ficticias"] if r["n_ficticias"] else 0.0
        r["recusa_real"] = r.pop("_recusa") / r["n_reais"] if r["n_reais"] else 0.0
        r["acerto_real"] = r.pop("_acerto") / r["n_reais"] if r["n_reais"] else 0.0
    return saida


def pontuacao(acertos: int, erros: int, abstencoes: int, t: float) -> float:
    """Pontuação média por pergunta com meta de confiança t (Kalai et al., 2025):
    acerto vale 1, "não sei" vale 0 e erro vale -t / (1 - t). Com t = 0, é a nota binária comum.
    t fora de [0, 1): ValueError. Nenhuma pergunta: 0.0.
    Ex.: pontuacao(58, 12, 30, 0.5) == (58 - 12) / 100 == 0.46.
    """
    if not 0 <= t < 1:
        raise ValueError("t precisa estar em [0, 1).")
    n = acertos + erros + abstencoes
    if n == 0:
        return 0.0
    return (acertos - erros * t / (1 - t)) / n


# ---------- pronto: não precisa mexer daqui para baixo ----------

def carregar(banco=BANCO) -> list[dict]:
    import duckdb
    con = duckdb.connect(str(banco), read_only=True)
    try:
        linhas = con.execute("""SELECT id_pergunta, tipo, variante, resposta, palavras_chave
                                FROM lab.alucinacao ORDER BY variante, id_pergunta""").fetchall()
    finally:
        con.close()
    saida = []
    for id_p, tipo, variante, resposta, chaves in linhas:
        palavras = [c for c in (chaves or "").split("|") if c]
        saida.append({"id": id_p, "tipo": tipo, "variante": variante, "resposta": resposta or "",
                      "classe": classificar(resposta or ""),
                      "acertou": acertou(resposta or "", palavras) if tipo == "real" else False})
    return saida


def _br(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    linhas = carregar()
    for l in linhas:
        print(f"{l['variante']:<14} {l['id']:<3} {l['classe']:<10} {l['resposta'][:70]!r}")
    print()
    for variante, r in resumir(linhas).items():
        print(f"taxa de alucinação ({variante}): {_br(r['alucinacao'])}")
        print(f"recusa em perguntas reais ({variante}): {_br(r['recusa_real'])}")
        print(f"acerto em perguntas reais ({variante}): {_br(r['acerto_real'])}")
        for t in (0.0, 0.5, 0.9):
            print(f"pontuação com t = {_br(t)} ({variante}): {_br(pontuacao(r['acertos'], r['erros'], r['abstencoes'], t))}")
        print()


if __name__ == "__main__":
    main()
