"""Aula 1.4: o seu amostrador (SOLUÇÃO DE REFERÊNCIA).

Do vetor de logits ao próximo token: softmax com temperatura, gulosa, top-k, top-p,
sorteio pela acumulada, geração autoregressiva, máscara de decodificação restrita,
memória do KV cache e as contas de latência.
"""
import math
import random

FIM = "<fim>"
INICIO = "<inicio>"
MENOS_INF = float("-inf")


def softmax_temperatura(logits: list[float], temperatura: float = 1.0) -> list[float]:
    if temperatura < 0:
        raise ValueError("A temperatura não pode ser negativa.")
    if not logits or all(z == MENOS_INF for z in logits):
        raise ValueError("É preciso pelo menos um logit finito.")
    maior = max(logits)
    if temperatura == 0:
        # limite de T -> 0: toda a massa nos maiores logits, dividida entre os empatados
        empatados = [i for i, z in enumerate(logits) if z == maior]
        return [1 / len(empatados) if i in empatados else 0.0 for i in range(len(logits))]
    # subtrair o maior logit não muda o resultado e evita overflow em math.exp
    exps = [math.exp((z - maior) / temperatura) for z in logits]
    soma = sum(exps)
    return [e / soma for e in exps]


def guloso(logits: list[float]) -> int:
    melhor = 0
    for i, z in enumerate(logits):
        if z > logits[melhor]:  # ">" estrito: no empate, fica o menor índice
            melhor = i
    return melhor


def _ordem_decrescente(probs: list[float]) -> list[int]:
    # maior probabilidade primeiro; empate: menor índice primeiro
    return sorted(range(len(probs)), key=lambda i: (-probs[i], i))


def _renormalizar(probs: list[float], manter: set[int]) -> list[float]:
    cortado = [p if i in manter else 0.0 for i, p in enumerate(probs)]
    soma = sum(cortado)
    return [p / soma for p in cortado]


def filtrar_top_k(probs: list[float], k: int | None) -> list[float]:
    if k is None:
        return list(probs)
    if k < 1:
        raise ValueError("top_k precisa ser pelo menos 1.")
    return _renormalizar(probs, set(_ordem_decrescente(probs)[:k]))


def filtrar_top_p(probs: list[float], p: float | None) -> list[float]:
    if p is None:
        return list(probs)
    if not 0 < p <= 1:
        raise ValueError("top_p precisa estar em (0, 1].")
    manter, acumulada = set(), 0.0
    for i in _ordem_decrescente(probs):
        manter.add(i)
        acumulada += probs[i]
        if acumulada >= p - 1e-12:  # inclui o token que cruza o limiar
            break
    return _renormalizar(probs, manter)


def amostrar(logits: list[float], temperatura: float = 1.0, top_k: int | None = None,
             top_p: float | None = None, rng: random.Random | None = None) -> int:
    if temperatura == 0:
        return guloso(logits)
    probs = softmax_temperatura(logits, temperatura)
    probs = filtrar_top_k(probs, top_k)
    probs = filtrar_top_p(probs, top_p)
    rng = rng or random.Random()
    u = rng.random()  # um único sorteio por chamada
    acumulada, ultimo = 0.0, None
    for i, q in enumerate(probs):  # ordem natural dos índices
        if q > 0:
            ultimo = i
            acumulada += q
            if acumulada > u:
                return i
    return ultimo  # arredondamento: a acumulada ficou um fio abaixo de u


def mascara_permitidos(logits: list[float], permitidos: set[int]) -> list[float]:
    if not permitidos:
        raise ValueError("O conjunto de tokens permitidos está vazio.")
    return [z if i in permitidos else MENOS_INF for i, z in enumerate(logits)]


def gerar(modelo, inicio: str = INICIO, n_max: int = 20, temperatura: float = 1.0,
          top_k: int | None = None, top_p: float | None = None, rng: random.Random | None = None,
          permitidos=None) -> list[str]:
    rng = rng or random.Random()
    saida, anterior = [], inicio
    for _ in range(n_max):
        logits = modelo.logits(anterior)
        if permitidos is not None:
            ids = {modelo.indice[t] for t in permitidos(saida)}
            logits = mascara_permitidos(logits, ids)
        i = amostrar(logits, temperatura, top_k, top_p, rng)
        token = modelo.vocab[i]
        if token == FIM:
            break
        saida.append(token)
        anterior = token
    return saida


def custo_kv_cache(n_camadas: int, n_cabecas_kv: int, dim_cabeca: int, n_tokens: int,
                   bytes_por_valor: int = 2, lote: int = 1) -> int:
    # 2 = uma chave e um valor por cabeça, por camada, por token
    return 2 * n_camadas * n_cabecas_kv * dim_cabeca * bytes_por_valor * n_tokens * lote


def tempo_resposta(ttft_s: float, n_tokens_saida: int, tokens_por_segundo: float) -> float:
    if tokens_por_segundo <= 0:
        raise ValueError("tokens_por_segundo precisa ser positivo.")
    return ttft_s + n_tokens_saida / tokens_por_segundo


def taxa_geracao(n_tokens_saida: int, total_ms: float, ttft_ms: float) -> float:
    if total_ms <= ttft_ms:
        raise ValueError("O tempo total precisa ser maior que o tempo até o primeiro token.")
    return n_tokens_saida / ((total_ms - ttft_ms) / 1000)
