"""Aula 1.8: o seu montador de contexto (SOLUÇÃO DE REFERÊNCIA do professor).

O montador decide o que entra no prompt quando nem tudo cabe no orçamento de tokens.
Os testes (uv run pytest aula-1-8 -k contexto) conferem cada regra descrita no docstring.
"""
import math

MIN_TRUNCAR = 20  # só vale truncar se sobrarem pelo menos estes tokens
AVISO_TRUNCADO = "\n[TRUNCADO: '{id}' tinha {tokens} tokens; o restante foi cortado para caber no orçamento]"


def estimar_tokens(texto: str) -> int:
    """Estimativa conservadora: 2,5 caracteres por token, a média da documentação (Aula 1.1). Fornecida."""
    return math.ceil(len(texto) / 2.5)


def _truncar(item, restante, estimar):
    """Maior prefixo do texto que, somado ao aviso, cabe em `restante`. None se nem 1 caractere cabe."""
    texto = item["texto"]
    aviso = AVISO_TRUNCADO.format(id=item["id"], tokens=estimar(texto))
    if estimar(texto[:1] + aviso) > restante:
        return None
    lo, hi = 1, len(texto) - 1          # o texto inteiro já não coube; procuramos o maior k que cabe
    while lo < hi:                      # busca binária: estimar é não decrescente no tamanho do prefixo
        meio = (lo + hi + 1) // 2
        if estimar(texto[:meio] + aviso) <= restante:
            lo = meio
        else:
            hi = meio - 1
    return texto[:lo] + aviso


def montar_contexto(itens, orcamento_tokens, estimar_tokens=estimar_tokens):
    """Escolhe o que entra no contexto sem nunca passar do orçamento. Veja o contrato no stub do aluno."""
    custo = {it["id"]: estimar_tokens(it["texto"]) for it in itens}
    obrigatorios = [it for it in itens if it.get("obrigatorio")]
    usado = sum(custo[it["id"]] for it in obrigatorios)
    if usado > orcamento_tokens:
        raise ValueError(f"os itens obrigatórios somam {usado} tokens e o orçamento é {orcamento_tokens}")

    incluido = {it["id"]: ("inteiro", it["texto"]) for it in obrigatorios}
    restante = orcamento_tokens - usado

    # decide pela prioridade (1 = mais importante); no empate, vale a ordem original
    opcionais = sorted(((i, it) for i, it in enumerate(itens) if not it.get("obrigatorio")),
                       key=lambda par: (par[1]["prioridade"], par[0]))
    for _, it in opcionais:
        resumo = it.get("resumo")
        if custo[it["id"]] <= restante:
            acao, texto = "inteiro", it["texto"]
        elif resumo and estimar_tokens(resumo) <= restante:
            acao, texto = "resumo", resumo
        elif restante >= MIN_TRUNCAR and (trecho := _truncar(it, restante, estimar_tokens)) is not None:
            acao, texto = "truncado", trecho
        else:
            acao, texto = "omitido", None
        if texto is not None:
            restante -= estimar_tokens(texto)
        incluido[it["id"]] = (acao, texto)

    # monta na ORDEM ORIGINAL: a ordem do prompt (instruções no topo, pergunta no fim) não muda
    blocos, relatorio = [], []
    for it in itens:
        acao, texto = incluido[it["id"]]
        relatorio.append({"id": it["id"], "acao": acao, "tokens": estimar_tokens(texto) if texto else 0})
        if texto is not None:
            blocos.append((it["id"], texto))
    return blocos, relatorio
