"""Aula 1.4: o seu amostrador.

Implemente as funções abaixo seguindo as seções 3 a 12 do texto da aula.
Os testes (uv run pytest aula-1-4 -k "not claude and not relatorio") conferem cada contrato.

Convenções que valem para todo o arquivo:
- "logits" é uma lista de floats, um por token do vocabulário; o índice é o id do token;
  um logit igual a float("-inf") significa "este token é proibido" (probabilidade zero);
- "probs" é uma lista de probabilidades que soma 1;
- em todo empate entre tokens, vence o de MENOR índice;
- use só a biblioteca padrão (math, random). Nada de numpy aqui: a ideia é ver cada conta.
"""
import math  # noqa: F401  (você vai precisar)
import random

FIM = "<fim>"
INICIO = "<inicio>"
MENOS_INF = float("-inf")


def softmax_temperatura(logits: list[float], temperatura: float = 1.0) -> list[float]:
    """Converte logits em probabilidades: p_i = exp(z_i / T) / soma_j exp(z_j / T).

    - temperatura < 0: levante ValueError;
    - temperatura == 0: devolva o LIMITE de T -> 0, ou seja, probabilidade 1 dividida
      igualmente entre os índices que têm o maior logit e 0 nos demais
      (ex.: [1, 3, 3] -> [0.0, 0.5, 0.5]);
    - estabilidade: subtraia o maior logit antes do exp (o resultado é o mesmo e não há
      overflow com logits como [1000, 999]);
    - logits -inf viram probabilidade 0 (math.exp(-inf) == 0.0); se todos forem -inf,
      levante ValueError.
    Ex.: softmax_temperatura([2, 1, 0]) ~ [0.665, 0.245, 0.090].
    """
    raise NotImplementedError("Implemente softmax_temperatura()")


def guloso(logits: list[float]) -> int:
    """Decodificação gulosa: o índice do maior logit (empate: o menor índice).
    Ex.: guloso([1, 3, 3]) == 1.
    """
    raise NotImplementedError("Implemente guloso()")


def filtrar_top_k(probs: list[float], k: int | None) -> list[float]:
    """Mantém só os k tokens mais prováveis, zera o resto e renormaliza para somar 1.

    - k None: devolva uma cópia sem mudança; k < 1: ValueError; k >= len(probs): nada é cortado;
    - empate na fronteira: fica o de menor índice (o resultado tem no máximo k valores > 0).
    Ex.: filtrar_top_k([0.5, 0.2, 0.2, 0.1], 2) ~ [0.714, 0.286, 0.0, 0.0].
    """
    raise NotImplementedError("Implemente filtrar_top_k()")


def filtrar_top_p(probs: list[float], p: float | None) -> list[float]:
    """Top-p (núcleo): mantém o MENOR conjunto de tokens mais prováveis cuja soma é >= p.

    Ordene do mais provável para o menos provável (empate: menor índice primeiro), vá somando
    e pare no primeiro token em que a soma acumulada chega a p. Esse token ENTRA no núcleo.
    Zere o resto e renormalize. Use uma folga de 1e-12 na comparação (acumulada >= p - 1e-12).
    - p None: cópia sem mudança; p fora de (0, 1]: ValueError.
    Ex.: com probs [0.563, 0.207, 0.126, 0.076, 0.028] e p = 0.8, ficam os 3 primeiros
    (0.563 + 0.207 = 0.770 ainda não chega a 0.8).
    """
    raise NotImplementedError("Implemente filtrar_top_p()")


def amostrar(logits: list[float], temperatura: float = 1.0, top_k: int | None = None,
             top_p: float | None = None, rng: random.Random | None = None) -> int:
    """Sorteia o índice do próximo token.

    - temperatura == 0: devolva guloso(logits) (sem sortear);
    - senão, NESTA ORDEM: softmax_temperatura -> filtrar_top_k -> filtrar_top_p;
    - sorteio pela acumulada: chame rng.random() UMA única vez (u em [0, 1)), percorra os
      índices em ordem crescente somando as probabilidades e devolva o primeiro índice em que
      a soma acumulada fica MAIOR que u. Se, por arredondamento, nenhum índice for escolhido,
      devolva o último índice com probabilidade > 0;
    - rng None: use random.Random() (sem semente).
    Ex.: com probs [0.563, 0.207, ...] e u = 0.6, a acumulada passa de 0.6 no índice 1.
    """
    raise NotImplementedError("Implemente amostrar()")


def mascara_permitidos(logits: list[float], permitidos: set[int]) -> list[float]:
    """Decodificação restrita: devolve uma NOVA lista em que todo índice fora de `permitidos`
    vale -inf (os permitidos mantêm o logit original). Não altere a lista recebida.
    Conjunto vazio: ValueError.
    """
    raise NotImplementedError("Implemente mascara_permitidos()")


def gerar(modelo, inicio: str = INICIO, n_max: int = 20, temperatura: float = 1.0,
          top_k: int | None = None, top_p: float | None = None, rng: random.Random | None = None,
          permitidos=None) -> list[str]:
    """Geração autoregressiva, um token por passo, com um modelo como o ModeloBigramas.

    anterior = inicio; repita no máximo n_max vezes:
      1. logits = modelo.logits(anterior);
      2. se `permitidos` não for None, ele é uma função: permitidos(saida_ate_agora) devolve um
         conjunto de TOKENS (strings); converta para índices com modelo.indice e aplique
         mascara_permitidos;
      3. i = amostrar(logits, temperatura, top_k, top_p, rng); token = modelo.vocab[i];
      4. se token == FIM, pare (o FIM não entra na saída); senão, acrescente-o à saída e
         faça anterior = token.
    Devolva a lista de tokens gerados (sem o `inicio`). Use o MESMO rng em todos os passos
    (rng None: crie um random.Random() no começo).
    """
    raise NotImplementedError("Implemente gerar()")


def custo_kv_cache(n_camadas: int, n_cabecas_kv: int, dim_cabeca: int, n_tokens: int,
                   bytes_por_valor: int = 2, lote: int = 1) -> int:
    """Bytes ocupados pelo KV cache: para cada token, cada camada guarda UMA chave e UM valor
    por cabeça de chave/valor, cada um com dim_cabeca números de bytes_por_valor bytes.
    Multiplique pelo número de tokens e pelo lote (sequências atendidas ao mesmo tempo).
    Ex.: 32 camadas, 8 cabeças kv, dimensão 128, 2 bytes -> 131.072 bytes (128 KiB) por token.
    """
    raise NotImplementedError("Implemente custo_kv_cache()")


def tempo_resposta(ttft_s: float, n_tokens_saida: int, tokens_por_segundo: float) -> float:
    """Tempo total estimado, em segundos: tempo até o primeiro token + tokens / taxa.
    tokens_por_segundo <= 0: ValueError. Ex.: tempo_resposta(0.8, 350, 70) == 5.8.
    """
    raise NotImplementedError("Implemente tempo_resposta()")


def taxa_geracao(n_tokens_saida: int, total_ms: float, ttft_ms: float) -> float:
    """Tokens por segundo na fase de geração: n_tokens_saida / ((total_ms - ttft_ms) / 1000).
    total_ms <= ttft_ms: ValueError. Ex.: taxa_geracao(420, 6900, 900) == 70.0.
    """
    raise NotImplementedError("Implemente taxa_geracao()")
