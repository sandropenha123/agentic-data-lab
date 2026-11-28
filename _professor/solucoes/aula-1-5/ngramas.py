"""Aula 1.5, parte 1: o seu modelo de linguagem de n-gramas (SOLUÇÃO DE REFERÊNCIA)."""
import math
import random
import unicodedata  # noqa: F401
from collections import Counter

INICIO = "<s>"
FIM = "</s>"
DESCONHECIDO = "<unk>"


def tokenizar(texto: str) -> list[str]:
    return texto.lower().split()


class ModeloNgramas:
    def __init__(self, n: int = 2, k: float = 1.0):
        if n < 1:
            raise ValueError("n precisa ser pelo menos 1.")
        if k <= 0:
            raise ValueError("k precisa ser positivo.")
        self.n, self.k = n, k
        self.contagens = Counter()  # tuplas de n tokens: contexto + token
        self.contextos = Counter()  # tuplas de n - 1 tokens: quantas vezes o contexto precedeu um token
        self.vocab: list[str] = []

    def _sequencia(self, frase: list[str]) -> list[str]:
        conhecidos = set(self.vocab)
        corpo = [t if t in conhecidos else DESCONHECIDO for t in frase]
        return [INICIO] * (self.n - 1) + corpo + [FIM]

    def treinar(self, frases: list[list[str]]) -> "ModeloNgramas":
        self.vocab = sorted({t for f in frases for t in f} | {FIM, DESCONHECIDO})
        self.contagens.clear()
        self.contextos.clear()
        for frase in frases:
            seq = self._sequencia(frase)
            for i in range(self.n - 1, len(seq)):
                ctx = tuple(seq[i - self.n + 1:i])
                self.contagens[ctx + (seq[i],)] += 1
                self.contextos[ctx] += 1
        return self

    def prob(self, token: str, contexto=()) -> float:
        conhecidos = set(self.vocab)
        token = token if token in conhecidos else DESCONHECIDO
        ctx = []
        if self.n > 1:
            ctx = [t if (t in conhecidos or t == INICIO) else DESCONHECIDO for t in contexto][-(self.n - 1):]
            ctx = [INICIO] * (self.n - 1 - len(ctx)) + ctx
        ctx = tuple(ctx)
        V = len(self.vocab)
        return (self.contagens[ctx + (token,)] + self.k) / (self.contextos[ctx] + self.k * V)

    def log_prob_frase(self, frase: list[str]) -> float:
        seq = self._sequencia(frase)
        return sum(math.log(self.prob(seq[i], seq[i - self.n + 1:i])) for i in range(self.n - 1, len(seq)))

    def perplexidade(self, frases: list[list[str]]) -> float:
        total = sum(self.log_prob_frase(f) for f in frases)
        n_tokens = sum(len(f) + 1 for f in frases)  # cada token + o </s> de cada frase
        return math.exp(-total / n_tokens)

    def gerar(self, rng: random.Random | None = None, n_max: int = 30) -> list[str]:
        rng = rng or random.Random()
        candidatos = [t for t in self.vocab if t != DESCONHECIDO]
        historico = [INICIO] * (self.n - 1)
        saida = []
        for _ in range(n_max):
            probs = [self.prob(t, historico) for t in candidatos]
            soma = sum(probs)
            u, acumulada, escolhido = rng.random(), 0.0, candidatos[-1]
            for t, p in zip(candidatos, probs):
                acumulada += p / soma
                if acumulada > u:
                    escolhido = t
                    break
            if escolhido == FIM:
                break
            saida.append(escolhido)
            historico.append(escolhido)
        return saida
