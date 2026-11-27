from collections import Counter
FIM = "_"
def _contar(vocab):
    c = Counter()
    for w, f in vocab.items():
        for a, b in zip(w, w[1:]):
            c[(a, b)] += f
    return c
def _aplicar(simbolos, par):
    a, b = par; out = []; i = 0
    while i < len(simbolos):
        if i < len(simbolos) - 1 and simbolos[i] == a and simbolos[i + 1] == b:
            out.append(a + b); i += 2
        else:
            out.append(simbolos[i]); i += 1
    return tuple(out)
def treinar(texto, n_juncoes):
    vocab = Counter(tuple(p) + (FIM,) for p in texto.split())
    juncoes = []
    for _ in range(n_juncoes):
        pares = _contar(vocab)
        if not pares: break
        melhor = min(pares, key=lambda p: (-pares[p], p))
        novo = Counter()
        for w, f in vocab.items(): novo[_aplicar(w, melhor)] += f
        vocab = novo; juncoes.append(melhor)
    return juncoes
def codificar(texto, juncoes):
    tokens = []
    for p in texto.split():
        s = tuple(p) + (FIM,)
        for par in juncoes:
            if len(s) == 1: break
            s = _aplicar(s, par)
        tokens.extend(s)
    return tokens
def decodificar(tokens):
    return "".join(tokens).replace(FIM, " ").rstrip(" ")
def fertilidade(texto, juncoes):
    n = len(texto.split())
    return len(codificar(texto, juncoes)) / n if n else 0.0
