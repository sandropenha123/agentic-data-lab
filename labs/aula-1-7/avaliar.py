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
    raise NotImplementedError("Implemente ler_resposta()")


def acuracia(previstos: dict, gabarito: dict) -> float:
    """Fração dos ids do GABARITO em que a previsão é igual ao rótulo.

    O denominador é len(gabarito): previsão None ou id ausente em `previstos` conta como erro.
    Devolve 0.0 se o gabarito estiver vazio.
    """
    raise NotImplementedError("Implemente acuracia()")


def taxa_formato_valido(previstos: dict, ids: list[str]) -> float:
    """Fração dos ids em que a resposta saiu no formato, com uma categoria válida (não None)."""
    raise NotImplementedError("Implemente taxa_formato_valido()")


def matriz_confusao(previstos: dict, gabarito: dict) -> dict[str, dict[str, int]]:
    """Conta {real: {previsto: n}} sobre os ids do gabarito.

    Linhas: cada categoria de CATEGORIAS. Colunas: cada categoria de CATEGORIAS mais INVALIDO (para None
    ou id ausente). Todas as células existem, mesmo com zero.
    """
    raise NotImplementedError("Implemente matriz_confusao()")


def precisao_revocacao(matriz: dict[str, dict[str, int]]) -> dict[str, tuple[float | None, float | None]]:
    """Para cada categoria c: (precisão, revocação).

    precisão = matriz[c][c] / soma da coluna c (quantas vezes o modelo disse c);
    revocação = matriz[c][c] / soma da linha c (quantas mensagens eram c, inclusive as inválidas).
    Use None quando o denominador for zero.
    """
    raise NotImplementedError("Implemente precisao_revocacao()")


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
    raise NotImplementedError("Implemente resumir()")


def melhor_versao(resumo: dict[str, dict], conjunto: str = "dev") -> str | None:
    """A versão de maior acurácia média no conjunto dado (por padrão, o dev).

    Empate: a de maior formato; depois, a de menor número de versão (o prompt mais simples, "v1" < "v2").
    None se o conjunto não aparece no resumo.
    """
    raise NotImplementedError("Implemente melhor_versao()")


# ---------------------------------------------------------------- missão 4: ler o banco e imprimir

def carregar_linhas(banco: Path = BANCO) -> list[dict]:
    """Lê lab.prompt_respostas (read_only=True) e devolve uma lista de dicts, um por chamada."""
    raise NotImplementedError("Implemente carregar_linhas()")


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
    raise NotImplementedError("Implemente main()")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
