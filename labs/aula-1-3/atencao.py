"""Aula 1.3: a atenção do transformer, peça por peça, em NumPy.

Implemente as oito funções abaixo, seguindo as seções do texto indicadas em cada docstring.
Os testes (uv run pytest aula-1-3) conferem cada contrato. Para testar por partes:
    uv run pytest aula-1-3 -k "softmax or mascara"     # missão 1
    uv run pytest aula-1-3 -k atencao                  # missão 2
    uv run pytest aula-1-3 -k "posicional or cabecas"  # missão 3
    uv run pytest aula-1-3 -k "cache or bloco"         # missão 4

Convenções: cada LINHA de uma matriz é um token (formato (n, d)); use só NumPy;
aceite listas ou arrays na entrada (np.asarray(x, dtype=float) resolve).
"""
import numpy as np


def softmax(x, eixo: int = -1) -> np.ndarray:
    """Softmax estável ao longo de `eixo` (seção 6).

    - Subtraia o máximo de cada linha antes do exp, para não estourar com valores grandes:
      softmax([1000, 1001, 1002]) deve dar o mesmo que softmax([0, 1, 2]), sem aviso de overflow.
    - Valores -inf (posições mascaradas) viram peso 0: softmax([0, -inf, 0]) == [0.5, 0, 0.5].
    - Cada linha do resultado soma 1. Ex.: softmax([1, 2, 3]) ≈ [0.090, 0.245, 0.665].
    """
    raise NotImplementedError("Implemente softmax()")


def mascara_causal(n: int) -> np.ndarray:
    """Matriz booleana (n, n) que diz quem pode olhar para quem (seção 7).

    mascara[i, j] é True quando a posição i PODE olhar a posição j, ou seja, quando j <= i.
    Ex.: mascara_causal(3) == [[True, False, False], [True, True, False], [True, True, True]].
    """
    raise NotImplementedError("Implemente mascara_causal()")


def atencao(Q, K, V, mascara=None) -> tuple[np.ndarray, np.ndarray]:
    """Atenção de produto escalar com escala (seções 4 e 5).

    Q tem formato (n, d), K tem (m, d) e V tem (m, d_v).
    - notas = Q @ K.T dividido por raiz(d), em que d é o número de colunas de Q;
    - se houver mascara (booleana, formato (n, m)), as notas onde ela é False viram -inf
      ANTES da softmax;
    - pesos = softmax das notas em cada linha (formato (n, m)); saida = pesos @ V (formato (n, d_v)).
    Devolva (saida, pesos).
    """
    raise NotImplementedError("Implemente atencao()")


def codificacao_posicional(n: int, d: int) -> np.ndarray:
    """A codificação senoidal do artigo original (seção 2), formato (n, d).

    Para a posição pos e a coluna c:
    - colunas pares (c = 2i):   sin(pos / 10000 ** (2i / d))
    - colunas ímpares (c = 2i+1): cos(pos / 10000 ** (2i / d))
    Repare: as colunas 2i e 2i+1 usam o MESMO ângulo. Ex.: com d = 4, a posição 1 vale
    [sin(1), cos(1), sin(0.01), cos(0.01)] ≈ [0.841, 0.540, 0.010, 1.000].
    """
    raise NotImplementedError("Implemente codificacao_posicional()")


def multi_cabeca(X, Wq, Wk, Wv, Wo, n_cabecas: int, mascara=None) -> tuple[np.ndarray, np.ndarray]:
    """Atenção com várias cabeças (seção 8).

    X tem formato (n, d_model); Wq, Wk, Wv e Wo têm formato (d_model, d_model).
    - Q = X @ Wq, K = X @ Wk, V = X @ Wv;
    - se d_model não for divisível por n_cabecas, levante ValueError;
    - com dk = d_model // n_cabecas, a cabeça h usa as colunas h*dk até (h+1)*dk de Q, K e V
      e chama a SUA atencao() com a mesma mascara;
    - concatene as saídas das cabeças, na ordem, e multiplique por Wo.
    Devolva (saida com formato (n, d_model), pesos com formato (n_cabecas, n, n)).
    """
    raise NotImplementedError("Implemente multi_cabeca()")


def passo_com_cache(x, Wq, Wk, Wv, cache: dict) -> np.ndarray:
    """Um passo de geração com KV cache (seção 12): processa UM token novo.

    x é o vetor do token novo (formato (d,)). Calcule q = x @ Wq, k = x @ Wk e v = x @ Wv,
    ACRESCENTE k e v às listas cache["K"] e cache["V"] (crie as listas se não existirem)
    e devolva a atenção de q sobre todas as chaves e valores guardados (formato (d_v,)).
    Não precisa de máscara: o cache só tem o passado e o próprio token.
    Chamando para cada token, em ordem, o resultado tem de bater com a atenção causal completa.
    """
    raise NotImplementedError("Implemente passo_com_cache()")


def normalizar_camada(X, eps: float = 1e-5) -> np.ndarray:
    """Normalização de camada sem parâmetros aprendidos (seção 9).

    Para cada linha: (x - média da linha) / raiz(variância da linha + eps),
    com a variância populacional (np.var, que divide por d). Ex.: [1, 2, 3] -> ≈ [-1.2247, 0, 1.2247].
    """
    raise NotImplementedError("Implemente normalizar_camada()")


def bloco(X, params: dict, n_cabecas: int, mascara=None) -> np.ndarray:
    """Um bloco do transformer com normalização antes (pre-norm, seção 9).

    params tem Wq, Wk, Wv, Wo (d x d), W1 (d x 4d) e W2 (4d x d). Faça, nesta ordem:
        a = multi_cabeca(normalizar_camada(X), Wq, Wk, Wv, Wo, n_cabecas, mascara)[0]
        X = X + a                                        # 1a conexão residual
        h = max(0, normalizar_camada(X) @ W1) @ W2       # MLP com ReLU, posição por posição
        X = X + h                                        # 2a conexão residual
    Devolva X (mesmo formato da entrada). Com todos os pesos zerados, o bloco devolve a própria X.
    """
    raise NotImplementedError("Implemente bloco()")
