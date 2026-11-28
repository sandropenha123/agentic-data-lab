"""Aula 1.8: o seu validador de JSON Schema.

Um subconjunto do JSON Schema, o suficiente para o contrato do pedido (pedidos.py):
type, enum, minimum, maximum, pattern, minItems, items, properties, required e
additionalProperties: false. Implemente validar() seguindo a seção 11 do texto da aula.
Os testes (uv run pytest aula-1-8 -k esquema) conferem cada regra do docstring.
"""
import re  # noqa: F401  (você vai precisar para o pattern)


def validar(obj, esquema: dict, caminho: str = "$") -> list[str]:
    """Confere obj contra o esquema e devolve a lista de TODOS os erros (lista vazia = válido).

    Formato de cada erro: "<caminho>: <o que está errado>", em que o caminho começa em "$",
    entra num campo com ".campo" e num item de lista com "[i]". Exemplo: "$.itens[1].quantidade: ...".
    A mensagem vai ser lida pelo modelo na nova tentativa: diga o que era esperado e o que veio.

    Palavras-chave e onde cada erro aponta:
    - type: "object", "array", "string", "integer", "number", "boolean", "null", ou uma lista deles
      (["string", "null"] aceita os dois). bool NÃO conta como integer nem como number (em Python,
      True é um int!). integer é int; number é int ou float. Se o tipo estiver errado, devolva só esse
      erro para este valor (não confira as outras regras dele). Erro no caminho do valor, citando o
      tipo esperado (ex.: "$.frete: esperado number, veio string").
    - enum: o valor precisa ser um dos da lista. Erro no caminho do valor.
    - minimum / maximum (só para números): limites inclusivos. Erro no caminho do valor.
    - pattern (só para strings): expressão regular com re.search, ou seja, uma BUSCA, como no
      JSON Schema: "\\d{3}" aceita "abc123def"; para exigir o texto inteiro, o esquema usa ^ e $.
    - minItems e items (só para listas): items é o esquema de cada elemento, no caminho "<caminho>[i]".
    - required (só para objetos): erro no caminho do OBJETO, citando o nome do campo que falta.
    - properties: confira cada campo presente com o seu subesquema, no caminho "<caminho>.campo".
    - additionalProperties: False: erro no caminho do OBJETO para cada campo que não está em properties,
      citando o nome do campo.
    """
    raise NotImplementedError("Implemente validar()")
