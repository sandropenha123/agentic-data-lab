"""Aula 1.3: atenção em NumPy (solução de referência)."""
import numpy as np


def softmax(x, eixo: int = -1) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    m = np.max(x, axis=eixo, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.0)  # linha toda -inf: evita inf - inf
    e = np.exp(x - m)
    soma = np.sum(e, axis=eixo, keepdims=True)
    return np.divide(e, soma, out=np.zeros_like(e), where=soma > 0)


def mascara_causal(n: int) -> np.ndarray:
    return np.tril(np.ones((n, n), dtype=bool))


def atencao(Q, K, V, mascara=None):
    Q, K, V = (np.asarray(a, dtype=float) for a in (Q, K, V))
    d = Q.shape[-1]
    notas = Q @ K.T / np.sqrt(d)
    if mascara is not None:
        notas = np.where(np.asarray(mascara, dtype=bool), notas, -np.inf)
    pesos = softmax(notas, eixo=-1)
    return pesos @ V, pesos


def codificacao_posicional(n: int, d: int) -> np.ndarray:
    pos = np.arange(n)[:, None]
    i = np.arange(d)[None, :]
    expoente = (2 * (i // 2)) / d
    angulos = pos / np.power(10000.0, expoente)
    return np.where(i % 2 == 0, np.sin(angulos), np.cos(angulos))


def multi_cabeca(X, Wq, Wk, Wv, Wo, n_cabecas: int, mascara=None):
    X = np.asarray(X, dtype=float)
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    d_model = Q.shape[1]
    if d_model % n_cabecas != 0:
        raise ValueError(f"d_model = {d_model} não é divisível por {n_cabecas} cabeças")
    dk = d_model // n_cabecas
    saidas, todos_pesos = [], []
    for h in range(n_cabecas):
        fatia = slice(h * dk, (h + 1) * dk)
        s, p = atencao(Q[:, fatia], K[:, fatia], V[:, fatia], mascara)
        saidas.append(s)
        todos_pesos.append(p)
    return np.concatenate(saidas, axis=1) @ Wo, np.stack(todos_pesos)


def passo_com_cache(x, Wq, Wk, Wv, cache: dict) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    q, k, v = x @ Wq, x @ Wk, x @ Wv
    cache.setdefault("K", []).append(k)
    cache.setdefault("V", []).append(v)
    saida, _ = atencao(q[None, :], np.array(cache["K"]), np.array(cache["V"]))
    return saida[0]


def normalizar_camada(X, eps: float = 1e-5) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    media = X.mean(axis=-1, keepdims=True)
    var = X.var(axis=-1, keepdims=True)
    return (X - media) / np.sqrt(var + eps)


def bloco(X, params: dict, n_cabecas: int, mascara=None) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    a, _ = multi_cabeca(normalizar_camada(X), params["Wq"], params["Wk"], params["Wv"], params["Wo"], n_cabecas, mascara)
    X = X + a
    h = np.maximum(0.0, normalizar_camada(X) @ params["W1"])
    return X + h @ params["W2"]
