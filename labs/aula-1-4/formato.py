"""Aula 1.4: uma "gramática" mínima para decodificação restrita (fornecido, não edite).

O formato aceito é exatamente:   { status : <valor> }   com <valor> em VALORES.
permitidos_status(prefixo) diz quais tokens podem vir depois do que já foi gerado.
É o mesmo princípio da saída estruturada: a cada passo, o esquema define o conjunto de
tokens válidos, e o decodificador zera a probabilidade de todos os outros.
"""
FIM = "<fim>"
VALORES = ("aprovado", "pendente", "negado")
SEQUENCIA = ["{", "status", ":", VALORES, "}", FIM]


def permitidos_status(prefixo: list[str]) -> set[str]:
    """Tokens permitidos depois de `prefixo` (a lista de tokens já gerados, sem <inicio>)."""
    passo = len(prefixo)
    if passo >= len(SEQUENCIA):
        return {FIM}
    esperado = SEQUENCIA[passo]
    return set(esperado) if isinstance(esperado, tuple) else {esperado}


def valida_status(tokens: list[str]) -> bool:
    """True se os tokens formam exatamente { status : <valor> }."""
    return (len(tokens) == 5 and tokens[0] == "{" and tokens[1] == "status" and tokens[2] == ":"
            and tokens[3] in VALORES and tokens[4] == "}")
