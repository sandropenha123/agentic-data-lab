"""Aula 1.2: o corpus sintético de treino e a base de busca. Não edite: os testes usam estes mesmos dados.

- gerar_frases(): cerca de 2.000 frases curtas, geradas por modelos de frase (templates) com
  random.Random(42). São 4 categorias com 6 palavras cada; cada categoria tem os seus contextos
  (frutas aparecem com "madura", "doce", "feira"; eletrônicos com "bateria", "tela", "tomada"...).
  Uma parte pequena das frases mistura categorias, como acontece em texto de verdade.
- BASE_BUSCA: 40 frases escritas à mão (10 por categoria), que fazem o papel dos "documentos"
  da busca semântica. Elas reaproveitam o vocabulário do corpus em combinações novas.

Rodar a partir da pasta labs (mostra uma amostra):
    uv run aula-1-2/gerar_corpus.py
"""
import random

CATEGORIAS = {
    "frutas": ["banana", "maçã", "uva", "laranja", "pera", "goiaba"],
    "eletronicos": ["notebook", "celular", "tablet", "monitor", "teclado", "roteador"],
    "cidades": ["recife", "salvador", "curitiba", "manaus", "fortaleza", "belém"],
    "bebidas": ["café", "chá", "vinho", "leite", "refrigerante", "chimarrão"],
}

TEMPO = ["ontem", "hoje", "domingo", "sempre"]

# {n} = uma palavra da categoria; {t} = uma palavra de tempo (comum a todas as categorias)
MODELOS = {
    "frutas": [
        "{t} comprei {n} madura na feira",
        "a {n} estava doce e suculenta",
        "achei a {n} azeda demais",
        "descasquei a {n} para a sobremesa",
        "a {n} fresca veio do pomar",
        "na quitanda a {n} estava madura",
        "cortei a {n} em fatias para a sobremesa {t}",
        "gostei da {n} doce da feira",
    ],
    "eletronicos": [
        "{t} o {n} travou de novo",
        "a bateria do {n} acabou rápido",
        "a tela do {n} trincou",
        "liguei o {n} na tomada para carregar",
        "o {n} novo veio com garantia",
        "levei o {n} para o conserto {t}",
        "o {n} ficou lento depois da atualização",
        "gostei do {n} com processador rápido",
    ],
    "cidades": [
        "{t} viajei para {N}",
        "a praia de {N} estava cheia",
        "o voo para {N} atrasou",
        "reservei um hotel no centro de {N}",
        "o turismo em {N} cresceu {t}",
        "vou morar num bairro de {N}",
        "a prefeitura de {N} reformou a orla",
        "gostei de visitar {N} nas férias",
    ],
    "bebidas": [
        "{t} tomei {n} quente na xícara",
        "o {n} gelado desceu bem",
        "servi o {n} no copo",
        "bebi um {n} no bar {t}",
        "abri a garrafa de {n}",
        "o {n} estava forte e quente",
        "pedi um {n} gelado no bar",
        "gostei do {n} servido na garrafa",
    ],
}

# frases que misturam categorias (cerca de 5% do corpus)
MISTURAS = [
    ("tomei {bebidas} e comi {frutas} {t}", "bebidas+frutas"),
    ("levei o {eletronicos} na viagem para {cidades}", "eletronicos+cidades"),
    ("em {cidades} a {frutas} é barata", "cidades+frutas"),
    ("suco de {frutas} gelado no copo", "frutas+bebidas"),
]


def _preencher(modelo: str, rng: random.Random, categoria: str | None = None) -> str:
    valores = {"t": rng.choice(TEMPO)}
    if categoria:
        palavra = rng.choice(CATEGORIAS[categoria])
        valores["n"] = palavra
        valores["N"] = palavra.capitalize()
    for cat, palavras in CATEGORIAS.items():
        if "{" + cat + "}" in modelo:
            p = rng.choice(palavras)
            valores[cat] = p.capitalize() if cat == "cidades" else p
    return modelo.format(**valores)


def gerar_frases(n: int = 2000, semente: int = 42) -> list[tuple[str, str]]:
    """Devolve n pares (frase, categoria), sempre os mesmos para a mesma semente."""
    rng = random.Random(semente)
    frases = []
    nomes = list(CATEGORIAS)
    for _ in range(n):
        if rng.random() < 0.05:
            modelo, rotulo = rng.choice(MISTURAS)
            frases.append((_preencher(modelo, rng), rotulo))
        else:
            cat = rng.choice(nomes)
            frases.append((_preencher(rng.choice(MODELOS[cat]), rng, cat), cat))
    return frases


# (id, categoria, frase): os "documentos" da busca. Repare que só a frase 1 contém "uva".
BASE_BUSCA = [
    (1, "frutas", "A uva estava fresca e suculenta"),
    (2, "frutas", "Comprei banana e pera na feira"),
    (3, "frutas", "A goiaba madura caiu do pomar"),
    (4, "frutas", "Maçã em fatias para a sobremesa"),
    (5, "frutas", "Laranja azeda não serve para sobremesa"),
    (6, "frutas", "A pera suculenta da quitanda"),
    (7, "frutas", "Descasquei a laranja fresca"),
    (8, "frutas", "Banana madura com goiaba na feira"),
    (9, "frutas", "A maçã veio do pomar"),
    (10, "frutas", "Goiaba fresca na quitanda"),
    (11, "eletronicos", "A bateria do celular acabou"),
    (12, "eletronicos", "O notebook travou depois da atualização"),
    (13, "eletronicos", "A tela do tablet trincou"),
    (14, "eletronicos", "Liguei o monitor na tomada"),
    (15, "eletronicos", "O teclado novo veio com garantia"),
    (16, "eletronicos", "Levei o roteador para o conserto"),
    (17, "eletronicos", "Celular lento com processador antigo"),
    (18, "eletronicos", "O tablet não carrega na tomada"),
    (19, "eletronicos", "Notebook com bateria nova"),
    (20, "eletronicos", "O monitor veio sem garantia"),
    (21, "cidades", "Viajei para Recife nas férias"),
    (22, "cidades", "A praia de Salvador estava cheia"),
    (23, "cidades", "O voo para Manaus atrasou"),
    (24, "cidades", "Hotel no centro de Curitiba"),
    (25, "cidades", "A orla de Fortaleza foi reformada"),
    (26, "cidades", "Vou morar num bairro de Belém"),
    (27, "cidades", "O turismo em Recife cresceu"),
    (28, "cidades", "Visitar Salvador e Fortaleza"),
    (29, "cidades", "A prefeitura de Manaus reformou o centro"),
    (30, "cidades", "Praia e hotel em Fortaleza"),
    (31, "bebidas", "Tomei café quente na xícara"),
    (32, "bebidas", "O chá gelado desceu bem"),
    (33, "bebidas", "Servi o vinho no copo"),
    (34, "bebidas", "Bebi um refrigerante no bar"),
    (35, "bebidas", "Abri a garrafa de vinho"),
    (36, "bebidas", "O chimarrão estava quente"),
    (37, "bebidas", "Leite gelado no copo"),
    (38, "bebidas", "Café forte e doce no bar"),
    (39, "bebidas", "Pedi um chá na xícara"),
    (40, "bebidas", "Refrigerante gelado na garrafa"),
]


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    frases = gerar_frases()
    print(f"{len(frases)} frases. As 12 primeiras:")
    for f, c in frases[:12]:
        print(f"  [{c}] {f}")
    print(f"\nbase de busca: {len(BASE_BUSCA)} frases")
