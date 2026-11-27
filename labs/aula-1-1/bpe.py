"""Aula 1.1: o seu tokenizador BPE.

Implemente as quatro funções abaixo seguindo o pseudocódigo da seção 6 do texto da aula.
Os testes (uv run pytest aula-1-1 -k bpe) conferem cada contrato descrito nos docstrings.

Regras que valem para todas as funções:
- uma "palavra" é o que texto.split() devolve (separa por qualquer espaço em branco);
- cada palavra começa como a sequência dos seus caracteres seguida do símbolo FIM;
- o texto de entrada não contém o caractere "_" (o treinar_corpus.py já remove).
"""
FIM = "_"


def treinar(texto: str, n_juncoes: int) -> list[tuple[str, str]]:
    """Aprende até n_juncoes junções BPE a partir do texto e devolve a lista, na ordem aprendida.

    A cada passo:
    - conte cada par de símbolos vizinhos, somando a frequência da palavra em que ele aparece;
    - escolha o par de maior contagem; em caso de empate, o menor par na comparação padrão
      do Python entre tuplas (ex.: ("a", "i") vence ("i", "x"));
    - substitua, em todas as palavras, cada ocorrência vizinha do par pelo símbolo juntado,
      da esquerda para a direita e sem sobreposição;
    - pare antes de n_juncoes se não houver mais pares.

    Exemplo (corpus da aula): treinar("caixa caixa baixo", 2) começa por ("a", "i").
    Dica de desempenho: trabalhe com palavras distintas e suas frequências (collections.Counter).
    """
    raise NotImplementedError("Implemente treinar()")


def codificar(texto: str, juncoes: list[tuple[str, str]]) -> list[str]:
    """Tokeniza o texto aplicando as junções NA ORDEM em que foram aprendidas.

    Para cada palavra: comece com caracteres + FIM e aplique cada junção, da esquerda para
    a direita, sem sobreposição. Devolva a lista de tokens de todas as palavras, em ordem.
    Ex.: com as 6 junções da aula, codificar("baixa", j) == ["b", "aixa_"].
    """
    raise NotImplementedError("Implemente codificar()")


def decodificar(tokens: list[str]) -> str:
    """Junta os tokens, troca FIM por espaço e remove o espaço final.

    Deve valer: decodificar(codificar(t, j)) == " ".join(t.split()) para qualquer texto sem "_".
    """
    raise NotImplementedError("Implemente decodificar()")


def fertilidade(texto: str, juncoes: list[tuple[str, str]]) -> float:
    """Tokens por palavra: len(codificar(texto, juncoes)) / número de palavras (0.0 se não houver)."""
    raise NotImplementedError("Implemente fertilidade()")
