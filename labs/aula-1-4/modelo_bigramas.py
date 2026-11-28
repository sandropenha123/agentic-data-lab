"""Aula 1.4: um modelo de linguagem de brinquedo (fornecido, não edite).

É um modelo de bigramas: o próximo token depende só do token anterior. Ele foi "treinado"
contando pares de palavras num corpus minúsculo da Loja Aurora (fictícia), com suavização
add-k, e devolve LOGITS, como a última camada de um transformer. Você vai usar estes logits
para testar o seu amostrador. Na Aula 1.5, você constrói um modelo desses do zero.

Uso:
    from modelo_bigramas import ModeloBigramas
    m = ModeloBigramas()
    m.vocab                 # lista de tokens; a posição é o id
    m.logits("chegou")      # um logit por token do vocabulário, na ordem de m.vocab
"""
import math

INICIO = "<inicio>"
FIM = "<fim>"

# (frase, quantas vezes aparece no corpus)
FRASES = [
    ("o pedido chegou no prazo", 4),
    ("o pedido chegou atrasado", 3),
    ("o cliente pediu reembolso", 2),
    ("o cliente elogiou a entrega", 2),
    ("a entrega chegou no prazo", 3),
    ("a entrega atrasou dois dias", 2),
    ("a loja vendeu muito hoje", 2),
    ("a loja vendeu pouco ontem", 1),
    ("o relatório ficou pronto", 2),
    ("{ status : aprovado }", 3),
    ("{ status : pendente }", 2),
    ("{ status : negado }", 1),
]


class ModeloBigramas:
    """Bigramas com suavização add-k. logits(anterior)[i] = ln P(vocab[i] | anterior)."""

    def __init__(self, frases=FRASES, k: float = 0.05):
        tokens = sorted({t for frase, _ in frases for t in frase.split()})
        self.vocab = [INICIO, FIM] + tokens
        self.indice = {t: i for i, t in enumerate(self.vocab)}
        self.k = k
        self.contagens = {t: [0] * len(self.vocab) for t in self.vocab}
        for frase, vezes in frases:
            seq = [INICIO] + frase.split() + [FIM]
            for a, b in zip(seq, seq[1:]):
                self.contagens[a][self.indice[b]] += vezes

    def logits(self, anterior: str) -> list[float]:
        """Um logit por token do vocabulário. <inicio> nunca é gerado: o logit dele é -inf."""
        linha = self.contagens[anterior]
        alvos = len(self.vocab) - 1  # todos menos <inicio>
        total = sum(linha) + self.k * alvos
        saida = []
        for i, c in enumerate(linha):
            if self.vocab[i] == INICIO:
                saida.append(float("-inf"))
            else:
                saida.append(math.log((c + self.k) / total))
        return saida

    def top(self, anterior: str, n: int = 5) -> list[tuple[str, float]]:
        """Os n tokens de maior logit depois de `anterior` (para inspecionar)."""
        z = self.logits(anterior)
        ordem = sorted(range(len(z)), key=lambda i: -z[i])[:n]
        return [(self.vocab[i], z[i]) for i in ordem]
