"""Aula 1.5: corpus sintético da Loja Aurora (fictícia), para treinar e validar o seu modelo de n-gramas.

Fornecido, não edite. As frases saem de uma gramática pequena com dependências entre palavras
vizinhas ("a loja vendeu ...", "a entrega para ... chegou ..."), para que um bigrama tenha o que
aprender a mais que um unigrama. Tudo é determinístico (random.Random(42)).

Uso:
    from corpus_sintetico import gerar_corpus
    treino, validacao = gerar_corpus()   # listas de frases, cada frase uma lista de tokens
"""
import random

MOLDES = [
    (5, "o cliente {verbo_cliente} o pedido {tempo}"),
    (4, "a loja vendeu {qtd} unidades {tempo}"),
    (3, "o relatório de {area} ficou {estado}"),
    (4, "a entrega para {cidade} chegou {quando}"),
    (2, "o estoque de {produto} acabou {tempo}"),
]
OPCOES = {
    "verbo_cliente": [(5, "pagou"), (2, "cancelou"), (3, "recebeu"), (1, "devolveu")],
    "tempo": [(4, "hoje"), (3, "ontem"), (1, "cedo")],
    "qtd": [(3, "duas"), (3, "três"), (2, "dez"), (1, "vinte")],
    "area": [(3, "vendas"), (2, "estoque"), (2, "entregas")],
    "estado": [(3, "pronto"), (2, "atrasado")],
    "cidade": [(4, "fortaleza"), (2, "recife"), (2, "natal"), (1, "sobral")],
    "quando": [(4, "no prazo"), (2, "atrasada"), (1, "ontem")],
    "produto": [(3, "café"), (2, "açúcar"), (1, "farinha")],
}


def _escolher(rng, pares):
    pesos = [p for p, _ in pares]
    return rng.choices([v for _, v in pares], weights=pesos, k=1)[0]


def gerar_frase(rng) -> list[str]:
    molde = _escolher(rng, MOLDES)
    preenchido = molde.format(**{nome: _escolher(rng, ops) for nome, ops in OPCOES.items()})
    return preenchido.split()


def gerar_corpus(n_treino: int = 400, n_validacao: int = 100, semente: int = 42):
    rng = random.Random(semente)
    frases = [gerar_frase(rng) for _ in range(n_treino + n_validacao)]
    return frases[:n_treino], frases[n_treino:]
