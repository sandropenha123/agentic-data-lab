"""Aula 1.2, missão 1: as contas com vetores que toda busca semântica usa.

Implemente as cinco funções abaixo com NumPy, seguindo as seções 2 e 3 do texto da aula.
Os testes (uv run pytest aula-1-2 -k vetores) conferem cada contrato descrito nos docstrings.

Regras que valem para todas as funções:
- aceite listas ou arrays do NumPy na entrada (np.asarray(v, dtype=float) resolve);
- um vetor nulo (todos os valores zero) nunca pode gerar NaN nem aviso de divisão por zero.
"""
import numpy as np


def norma(v) -> float:
    """Comprimento do vetor: raiz quadrada da soma dos quadrados.

    Ex.: norma([3, 4]) == 5.0. Devolva um float do Python (float(...)).
    """
    raise NotImplementedError("Implemente norma()")


def normalizar(v) -> np.ndarray:
    """Devolve o vetor dividido pela sua norma (comprimento 1).

    - Se v tiver 1 dimensão: normalizar([3, 4]) == [0.6, 0.8].
    - Se v tiver 2 dimensões (uma matriz), normalize CADA LINHA separadamente.
    - Vetor (ou linha) nulo continua nulo: normalizar([0, 0]) == [0.0, 0.0], sem NaN.
    """
    raise NotImplementedError("Implemente normalizar()")


def cosseno(a, b) -> float:
    """Similaridade de cosseno: produto escalar dividido pelo produto das normas.

    Vai de -1 (opostos) a 1 (mesma direção). Se a ou b for nulo, devolva 0.0 (nunca NaN).
    Ex. da aula: cosseno([4, 0, 1], [3, 0, 2]) ≈ 0.9417.
    """
    raise NotImplementedError("Implemente cosseno()")


def matriz_cosseno(A, B) -> np.ndarray:
    """Cosseno entre cada linha de A e cada linha de B, de uma vez só.

    A tem formato (n, d) e B tem formato (m, d); o resultado tem formato (n, m), com
    resultado[i, j] == cosseno(A[i], B[j]). Linhas nulas dão 0.0.
    Dica: normalize as linhas das duas matrizes e use o produto de matrizes (A @ B.T).
    """
    raise NotImplementedError("Implemente matriz_cosseno()")


def top_k(pontuacoes, k: int) -> list[int]:
    """Índices das k maiores pontuações, da maior para a menor.

    Em empate, vem primeiro o menor índice. Devolva uma lista de int do Python.
    Ex.: top_k([0.2, 0.9, 0.5, 0.9], 3) == [1, 3, 2].
    Cuidado: np.argsort ordena do menor para o maior.
    """
    raise NotImplementedError("Implemente top_k()")
