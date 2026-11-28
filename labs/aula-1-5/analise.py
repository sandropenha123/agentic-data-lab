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
    raise NotImplementedError("Implemente acertou()")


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
    raise NotImplementedError("Implemente resumir()")


def pontuacao(acertos: int, erros: int, abstencoes: int, t: float) -> float:
    """Pontuação média por pergunta com meta de confiança t (Kalai et al., 2025):
    acerto vale 1, "não sei" vale 0 e erro vale -t / (1 - t). Com t = 0, é a nota binária comum.
    t fora de [0, 1): ValueError. Nenhuma pergunta: 0.0.
    Ex.: pontuacao(58, 12, 30, 0.5) == (58 - 12) / 100 == 0.46.
    """
    raise NotImplementedError("Implemente pontuacao()")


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
