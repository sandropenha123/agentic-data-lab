"""Aula 1.2, missão 2: embeddings de palavras a partir de contagens (coocorrência, PPMI e SVD).

Implemente as cinco funções marcadas com NotImplementedError, seguindo as seções 5 a 7 do texto.
STOPWORDS e tokenizar() já estão prontos: use tokenizar() em todas as funções que recebem frases.
Os testes (uv run pytest aula-1-2 -k embeddings) conferem cada contrato descrito nos docstrings.
"""
import re

import numpy as np

from vetores import normalizar  # noqa: F401  (você vai precisar dela em vizinhos e vetor_frase)

STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "de", "do", "da", "dos", "das", "e", "em", "no", "na", "nos", "nas",
    "num", "numa", "para", "com", "sem", "por", "que", "se", "ao", "à", "é", "foi", "estava", "ficou", "veio",
    "vou", "bem", "muito", "mais", "demais", "depois", "não", "me", "meu", "minha", "eu",
}


def tokenizar(frase: str) -> list[str]:
    """Fornecida: minúsculas, só sequências de letras (com acento), sem as STOPWORDS.

    Ex.: tokenizar("A banana estava madura!") == ["banana", "madura"].
    """
    return [p for p in re.findall(r"[a-zà-öø-ÿ]+", frase.lower()) if p not in STOPWORDS]


def coocorrencia(frases: list[str], janela: int = 2) -> tuple[list[str], np.ndarray]:
    """Conta quantas vezes cada palavra aparece perto de cada outra.

    - Tokenize cada frase com tokenizar() (as stopwords somem ANTES de contar as distâncias).
    - vocab = lista ordenada (sorted) de todas as palavras que sobraram.
    - matriz[i, j] = quantas vezes vocab[j] aparece a até `janela` posições de vocab[i],
      para a esquerda ou para a direita, DENTRO DA MESMA FRASE (nunca atravesse frases).
    - Uma posição não conta com ela mesma. A matriz sai simétrica, em float.

    Ex.: coocorrencia(["banana madura doce", "uva madura"], janela=1) devolve
    vocab ["banana", "doce", "madura", "uva"] e madura com 1 em banana, doce e uva.
    Devolva (vocab, matriz).
    """
    raise NotImplementedError("Implemente coocorrencia()")


def ppmi(matriz: np.ndarray) -> np.ndarray:
    """PMI positiva de uma matriz de contagens (linhas = palavras, colunas = contextos).

    Com total = soma de todas as células, P(i,j) = matriz[i,j] / total,
    P(i) = soma da linha i / total e P(j) = soma da coluna j / total:
        PMI(i, j)  = log2( P(i,j) / (P(i) * P(j)) )
        PPMI(i, j) = max(0, PMI(i, j))
    Células com contagem 0 valem 0 (e não -infinito). Linhas ou colunas todas nulas
    também dão 0. O resultado tem o mesmo formato da entrada e nenhum NaN.
    Funciona para matrizes retangulares (o exemplo da seção 6 tem 4 linhas e 5 colunas).
    """
    raise NotImplementedError("Implemente ppmi()")


def reduzir(matriz: np.ndarray, k: int) -> np.ndarray:
    """Resume as colunas em k "temas" com a SVD (a ideia do LSA, seção 7).

    Use np.linalg.svd(matriz, full_matrices=False), que devolve U, S e Vt,
    e devolva U[:, :k] multiplicado coluna a coluna por S[:k] (formato: linhas x k).
    Os sinais das colunas podem sair trocados entre computadores; os testes não dependem deles.
    """
    raise NotImplementedError("Implemente reduzir()")


def vizinhos(palavra: str, vocab: list[str], vetores: np.ndarray, k: int = 5) -> list[tuple[str, float]]:
    """As k palavras mais próximas de `palavra`, pelo cosseno, da mais próxima para a menos.

    - vetores[i] é o vetor de vocab[i].
    - Não inclua a própria palavra no resultado.
    - Em empate, vem primeiro a palavra menor em ordem alfabética.
    - Se a palavra não estiver em vocab, levante KeyError.
    Devolva uma lista de pares (palavra, similaridade), com a similaridade em float.
    """
    raise NotImplementedError("Implemente vizinhos()")


def vetor_frase(frase: str, vocab: list[str], vetores: np.ndarray) -> np.ndarray:
    """O embedding de uma frase: a média dos vetores das suas palavras (seção 10).

    - Tokenize com tokenizar() e ignore as palavras que não estão em vocab.
    - Normalize o vetor de CADA palavra antes da média (senão as palavras com vetor
      mais longo dominam a frase) e normalize a média no fim.
    - Se nenhuma palavra estiver no vocabulário, devolva um vetor de zeros com
      vetores.shape[1] posições (nunca NaN).
    """
    raise NotImplementedError("Implemente vetor_frase()")
