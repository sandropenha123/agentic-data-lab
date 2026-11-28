"""Aula 1.2: embeddings de palavras por contagem (solução de referência)."""
import re

import numpy as np

from vetores import normalizar

STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "de", "do", "da", "dos", "das", "e", "em", "no", "na", "nos", "nas",
    "num", "numa", "para", "com", "sem", "por", "que", "se", "ao", "à", "é", "foi", "estava", "ficou", "veio",
    "vou", "bem", "muito", "mais", "demais", "depois", "não", "me", "meu", "minha", "eu",
}


def tokenizar(frase: str) -> list[str]:
    """Fornecida: minúsculas, só letras (com acento), sem STOPWORDS."""
    return [p for p in re.findall(r"[a-zà-öø-ÿ]+", frase.lower()) if p not in STOPWORDS]


def coocorrencia(frases, janela: int = 2):
    seqs = [tokenizar(f) for f in frases]
    vocab = sorted({p for s in seqs for p in s})
    idx = {p: i for i, p in enumerate(vocab)}
    m = np.zeros((len(vocab), len(vocab)))
    for s in seqs:
        for i, p in enumerate(s):
            for j in range(max(0, i - janela), min(len(s), i + janela + 1)):
                if j != i:
                    m[idx[p], idx[s[j]]] += 1
    return vocab, m


def ppmi(matriz) -> np.ndarray:
    m = np.asarray(matriz, dtype=float)
    total = m.sum()
    if total == 0:
        return np.zeros_like(m)
    p_ij = m / total
    p_i = m.sum(axis=1, keepdims=True) / total
    p_j = m.sum(axis=0, keepdims=True) / total
    esperado = p_i * p_j
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log2(p_ij / esperado)
    pmi[~np.isfinite(pmi)] = 0.0
    pmi[m == 0] = 0.0
    return np.maximum(pmi, 0.0)


def reduzir(matriz, k: int) -> np.ndarray:
    u, s, _ = np.linalg.svd(np.asarray(matriz, dtype=float), full_matrices=False)
    return u[:, :k] * s[:k]


def vizinhos(palavra, vocab, vetores, k: int = 5):
    if palavra not in vocab:
        raise KeyError(f"'{palavra}' não está no vocabulário")
    i = vocab.index(palavra)
    v = normalizar(np.asarray(vetores, dtype=float))
    sims = v @ v[i]
    pares = [(vocab[j], float(sims[j])) for j in range(len(vocab)) if j != i]
    pares.sort(key=lambda x: (-x[1], x[0]))
    return pares[:k]


def vetor_frase(frase, vocab, vetores) -> np.ndarray:
    vetores = np.asarray(vetores, dtype=float)
    idx = {p: i for i, p in enumerate(vocab)}
    linhas = [idx[p] for p in tokenizar(frase) if p in idx]
    if not linhas:
        return np.zeros(vetores.shape[1])
    media = normalizar(vetores[linhas]).mean(axis=0)
    return normalizar(media)
