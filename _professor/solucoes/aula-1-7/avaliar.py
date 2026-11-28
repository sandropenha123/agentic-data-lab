"""Aula 1.7: o avaliador do seu classificador.

Você implementa as funções abaixo (missões 1 e 4 do LAB.md). Os testes conferem cada contrato:
    uv run pytest aula-1-7 -k "ler or acuracia or formato or matriz or precisao or resumir or melhor"
    uv run pytest aula-1-7                                                  # tudo

Depois de rodar o rodar.py (missão 3), este arquivo lê lab.prompt_respostas e imprime as métricas:
    uv run aula-1-7/avaliar.py

Regras gerais:
- não importe claude_agent_sdk aqui: o avaliador não chama o modelo, só lê o que foi gravado;
- abra o banco em modo somente leitura (read_only=True).
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from mensagens import CATEGORIAS, GABARITO, do_conjunto  # noqa: E402,F401

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"
INVALIDO = "invalido"  # coluna da matriz de confusão para respostas fora do formato


# ---------------------------------------------------------------- missão 1: ler e medir

def ler_resposta(texto: str, ids: list[str]) -> dict[str, str | None]:
    """Lê a resposta do modelo e devolve {id: categoria ou None}, para cada id pedido.

    Para cada id, procure a PRIMEIRA linha em que ele aparece no começo da linha (depois de espaços e,
    se houver, de marcadores "-", "*", "|", numeração como "1." ou "1)" e negrito "**"), seguido de um
    separador (":", "|", "=", "-" ou "–") e de uma palavra. Essa palavra é a categoria.
    - O id é comparado sem diferenciar maiúsculas ("M01" vale como "m01");
    - a palavra é normalizada: minúsculas e sem acento ("Pagamento", "CADASTRO" valem);
    - a categoria vale se a palavra normalizada estiver em CATEGORIAS; senão, o valor é None;
    - id que não aparece no formato também vale None. Nunca levante exceção (texto None ou vazio: tudo None).
    Regex sugerida para um id: rf"(?im)^[\\s\\-*|\\d.)]*\\**{id}\\**\\s*[:|=\\-–]\\s*\\**\\s*([^\\W\\d_]+)"
    Ex.: ler_resposta("m01: entrega\\n- **m02** | Pagamento", ["m01", "m02", "m03"])
         == {"m01": "entrega", "m02": "pagamento", "m03": None}
    """
    import re
    import unicodedata

    def norm(p):
        p = unicodedata.normalize("NFD", p.lower())
        return "".join(c for c in p if unicodedata.category(c) != "Mn")

    saida = {i: None for i in ids}
    if not texto:
        return saida
    for i in ids:
        padrao = rf"(?im)^[\s\-*|\d.)]*\**{re.escape(i)}\**\s*[:|=\-–]\s*\**\s*([^\W\d_]+)"
        achado = re.search(padrao, texto)
        if achado:
            palavra = norm(achado.group(1))
            saida[i] = palavra if palavra in CATEGORIAS else None
    return saida


def acuracia(previstos: dict, gabarito: dict) -> float:
    """Fração dos ids do GABARITO em que a previsão é igual ao rótulo.

    O denominador é len(gabarito): previsão None ou id ausente em `previstos` conta como erro.
    Devolve 0.0 se o gabarito estiver vazio.
    """
    if not gabarito:
        return 0.0
    certos = sum(1 for i, rotulo in gabarito.items() if previstos.get(i) == rotulo)
    return certos / len(gabarito)


def taxa_formato_valido(previstos: dict, ids: list[str]) -> float:
    """Fração dos ids em que a resposta saiu no formato, com uma categoria válida (não None)."""
    if not ids:
        return 0.0
    return sum(1 for i in ids if previstos.get(i) is not None) / len(ids)


def matriz_confusao(previstos: dict, gabarito: dict) -> dict[str, dict[str, int]]:
    """Conta {real: {previsto: n}} sobre os ids do gabarito.

    Linhas: cada categoria de CATEGORIAS. Colunas: cada categoria de CATEGORIAS mais INVALIDO (para None
    ou id ausente). Todas as células existem, mesmo com zero.
    """
    matriz = {real: {prev: 0 for prev in CATEGORIAS + [INVALIDO]} for real in CATEGORIAS}
    for i, real in gabarito.items():
        prev = previstos.get(i)
        matriz[real][prev if prev in CATEGORIAS else INVALIDO] += 1
    return matriz


def precisao_revocacao(matriz: dict[str, dict[str, int]]) -> dict[str, tuple[float | None, float | None]]:
    """Para cada categoria c: (precisão, revocação).

    precisão = matriz[c][c] / soma da coluna c (quantas vezes o modelo disse c);
    revocação = matriz[c][c] / soma da linha c (quantas mensagens eram c, inclusive as inválidas).
    Use None quando o denominador for zero.
    """
    saida = {}
    for c in CATEGORIAS:
        coluna = sum(matriz[r][c] for r in CATEGORIAS)
        linha = sum(matriz[c].values())
        saida[c] = (matriz[c][c] / coluna if coluna else None, matriz[c][c] / linha if linha else None)
    return saida


def resumir(linhas: list[dict]) -> dict[str, dict]:
    """Agrupa as chamadas por "versao/conjunto" (ex.: "v2/teste") e mede cada grupo.

    Cada linha tem pelo menos "versao", "conjunto", "resposta" e "erro". Os ids e o gabarito de cada
    conjunto vêm de do_conjunto() e GABARITO. Uma linha com erro=True vale como resposta vazia.
    Para cada grupo, devolva:
    - "n": número de chamadas (repetições);
    - "acuracia": a MÉDIA das acurácias das chamadas; "acuracia_min" e "acuracia_max";
    - "formato": a média das taxas de formato válido;
    - "matriz": a matriz de confusão SOMADA de todas as chamadas do grupo.
    """
    grupos = {}
    for l in linhas:
        grupos.setdefault(f"{l['versao']}/{l['conjunto']}", []).append(l)
    resumo = {}
    for chave, ls in sorted(grupos.items()):
        conjunto = chave.split("/")[1]
        ids = [m["id"] for m in do_conjunto(conjunto)]
        gab = {i: GABARITO[i] for i in ids}
        accs, fmts = [], []
        soma = {real: {prev: 0 for prev in CATEGORIAS + [INVALIDO]} for real in CATEGORIAS}
        for l in ls:
            prev = ler_resposta("" if l.get("erro") else l.get("resposta"), ids)
            accs.append(acuracia(prev, gab))
            fmts.append(taxa_formato_valido(prev, ids))
            m = matriz_confusao(prev, gab)
            for r in CATEGORIAS:
                for p in m[r]:
                    soma[r][p] += m[r][p]
        resumo[chave] = {"n": len(ls), "acuracia": sum(accs) / len(accs), "acuracia_min": min(accs),
                         "acuracia_max": max(accs), "formato": sum(fmts) / len(fmts), "matriz": soma}
    return resumo


def melhor_versao(resumo: dict[str, dict], conjunto: str = "dev") -> str | None:
    """A versão de maior acurácia média no conjunto dado (por padrão, o dev).

    Empate: a de maior formato; depois, a de menor número de versão (o prompt mais simples, "v1" < "v2").
    None se o conjunto não aparece no resumo.
    """
    candidatos = [(-r["acuracia"], -r["formato"], chave.split("/")[0])
                  for chave, r in resumo.items() if chave.split("/")[1] == conjunto]
    if not candidatos:
        return None
    candidatos.sort(key=lambda t: (t[0], t[1], int(t[2].lstrip("v") or 0)))
    return candidatos[0][2]


# ---------------------------------------------------------------- missão 4: ler o banco e imprimir

def carregar_linhas(banco: Path = BANCO) -> list[dict]:
    """Lê lab.prompt_respostas (read_only=True) e devolve uma lista de dicts, um por chamada."""
    import duckdb
    con = duckdb.connect(str(banco), read_only=True)
    try:
        cur = con.execute("SELECT * FROM lab.prompt_respostas ORDER BY versao, conjunto, repeticao")
        nomes = [d[0] for d in cur.description]
        return [dict(zip(nomes, r)) for r in cur.fetchall()]
    finally:
        con.close()


def main():
    """Imprime as métricas. Os testes leem estas linhas, então mantenha o formato (vírgula decimal).

    1. Para cada grupo, em ordem (v1/dev, v1/teste, v2/dev, ...), duas linhas exatamente assim:
           acuracia [v2/teste]: 0,917 (min 0,833 · max 1,000)
           formato [v2/teste]: 1,000
    2. A escolha e o resultado dela no teste:
           melhor versao no dev: v3
           acuracia da melhor no teste: 0,917
    3. A matriz de confusão da melhor versão no teste (formato livre, legível) e a precisão e a
       revocação de cada categoria.
    """
    def br(x):
        return f"{x:.3f}".replace(".", ",")
    resumo = resumir(carregar_linhas())
    for chave, r in resumo.items():
        print(f"acuracia [{chave}]: {br(r['acuracia'])} (min {br(r['acuracia_min'])} · max {br(r['acuracia_max'])})")
        print(f"formato [{chave}]: {br(r['formato'])}")
    melhor = melhor_versao(resumo, "dev")
    print(f"\nmelhor versao no dev: {melhor}")
    teste = resumo.get(f"{melhor}/teste")
    if teste is None:
        print("acuracia da melhor no teste: -")
        return
    print(f"acuracia da melhor no teste: {br(teste['acuracia'])}\n")
    colunas = CATEGORIAS + [INVALIDO]
    print("real \\ previsto".ljust(12) + "".join(c[:9].rjust(10) for c in colunas))
    for real in CATEGORIAS:
        print(real.ljust(12) + "".join(str(teste["matriz"][real][c]).rjust(10) for c in colunas))
    print()
    for c, (p, r) in precisao_revocacao(teste["matriz"]).items():
        fp = "-" if p is None else br(p)
        fr = "-" if r is None else br(r)
        print(f"{c:<10} precisão {fp}   revocação {fr}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
