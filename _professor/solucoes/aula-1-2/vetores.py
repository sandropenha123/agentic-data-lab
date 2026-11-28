"""Aula 1.2: contas com vetores (solução de referência)."""
import numpy as np


def norma(v) -> float:
    v = np.asarray(v, dtype=float)
    return float(np.sqrt(np.sum(v * v)))


def normalizar(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    if v.ndim == 1:
        n = norma(v)
        return v / n if n > 0 else np.zeros_like(v)
    normas = np.sqrt(np.sum(v * v, axis=1, keepdims=True))
    # linhas nulas ficam nulas, sem divisão por zero
    return np.divide(v, normas, out=np.zeros_like(v), where=normas > 0)


def cosseno(a, b) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    na, nb = norma(a), norma(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def matriz_cosseno(A, B) -> np.ndarray:
    A = normalizar(np.atleast_2d(np.asarray(A, dtype=float)))
    B = normalizar(np.atleast_2d(np.asarray(B, dtype=float)))
    return A @ B.T


def top_k(pontuacoes, k: int) -> list[int]:
    p = np.asarray(pontuacoes, dtype=float)
    ordem = np.argsort(-p, kind="stable")  # maior primeiro; empate: menor índice
    return [int(i) for i in ordem[:k]]
