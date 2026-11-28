"""Aula 1.5, parte 1: o seu modelo de linguagem de n-gramas.

Implemente os métodos abaixo seguindo as seções 2 a 4 do texto da aula. É o mesmo objetivo do
pré-treino de um LLM, em miniatura: contar o que vem depois de cada contexto, transformar
contagens em probabilidades e medir a perplexidade em frases que o modelo nunca viu.
Testes: uv run pytest aula-1-5 -k ngramas

Convenções:
- uma frase é uma lista de tokens (strings); o corpus é uma lista de frases;
- cada frase é cercada por n - 1 marcadores INICIO à esquerda e um FIM à direita:
  com n = 2, ["a", "loja"] vira <s> a loja </s>;
- o vocabulário (self.vocab) é a lista ORDENADA de todos os tokens do treino, mais FIM e
  DESCONHECIDO; INICIO não entra (ele nunca é previsto). V = len(self.vocab);
- token fora do vocabulário vira DESCONHECIDO, no treino de outras frases e na avaliação.
"""
import math  # noqa: F401  (você vai precisar)
import random
from collections import Counter

INICIO = "<s>"
FIM = "</s>"
DESCONHECIDO = "<unk>"


def tokenizar(texto: str) -> list[str]:
    """Minúsculas e separação por espaço em branco. Ex.: "A Loja  abriu" -> ["a", "loja", "abriu"]."""
    raise NotImplementedError("Implemente tokenizar()")


class ModeloNgramas:
    """Modelo de n-gramas com suavização add-k (já pronto: o construtor)."""

    def __init__(self, n: int = 2, k: float = 1.0):
        if n < 1:
            raise ValueError("n precisa ser pelo menos 1.")
        if k <= 0:
            raise ValueError("k precisa ser positivo.")
        self.n, self.k = n, k
        self.contagens = Counter()  # tuplas de n tokens (contexto + token) -> quantas vezes apareceram
        self.contextos = Counter()  # tuplas de n - 1 tokens -> quantas vezes o contexto precedeu algum token
        self.vocab: list[str] = []

    def treinar(self, frases: list[list[str]]) -> "ModeloNgramas":
        """Monta self.vocab e conta, para cada posição de cada frase (incluindo o FIM), o n-grama
        (contexto de n - 1 tokens + token) em self.contagens e o contexto em self.contextos.
        Com n = 1, o contexto é a tupla vazia (). Devolve self.
        Ex. (n = 2): ["a", "loja"] conta (<s>, a), (a, loja), (loja, </s>) e os contextos (<s>,), (a,), (loja,).
        """
        raise NotImplementedError("Implemente treinar()")

    def prob(self, token: str, contexto=()) -> float:
        """P(token | contexto) com add-k:  (c(contexto + token) + k) / (c(contexto) + k × V).

        - contexto é a lista (ou tupla) de tokens anteriores; use só os n - 1 últimos e, se faltar,
          complete à esquerda com INICIO; com n = 1, ignore o contexto;
        - tokens fora do vocabulário (no token ou no contexto) viram DESCONHECIDO (INICIO fica INICIO).
        Ex. (corpus da seção 4, n = 2, k = 1): prob("loja", ["a"]) == (2 + 1) / (2 + 8) == 0.3.
        """
        raise NotImplementedError("Implemente prob()")

    def log_prob_frase(self, frase: list[str]) -> float:
        """Soma de ln P(token | contexto) para cada token da frase e para o FIM final."""
        raise NotImplementedError("Implemente log_prob_frase()")

    def perplexidade(self, frases: list[list[str]]) -> float:
        """exp( -(soma das log-probabilidades das frases) / N ), em que N conta cada token
        mais um FIM por frase. Ex. (seção 4): bigrama em [["a", "loja", "abriu"]] ~ 3,78.
        """
        raise NotImplementedError("Implemente perplexidade()")

    def gerar(self, rng: random.Random | None = None, n_max: int = 30) -> list[str]:
        """Gera uma frase sorteando um token por vez, como na Aula 1.4.

        A cada passo: candidatos = self.vocab sem DESCONHECIDO, na ordem de self.vocab;
        probabilidades = prob(candidato, histórico), divididas pela soma delas; um único
        rng.random() por passo e a acumulada em ordem (o primeiro candidato com acumulada > u).
        O histórico começa com n - 1 INICIO. Se sair FIM, pare (o FIM não entra na saída).
        No máximo n_max tokens. rng None: random.Random().
        """
        raise NotImplementedError("Implemente gerar()")
