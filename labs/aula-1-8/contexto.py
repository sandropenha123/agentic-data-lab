"""Aula 1.8: o seu montador de contexto.

O montador decide o que entra no prompt quando nem tudo cabe no orçamento de tokens.
Implemente montar_contexto() seguindo a seção 6 do texto da aula. Os testes
(uv run pytest aula-1-8 -k contexto) conferem cada regra descrita no docstring.
"""
import math

MIN_TRUNCAR = 20  # só vale truncar se sobrarem pelo menos estes tokens
AVISO_TRUNCADO = "\n[TRUNCADO: '{id}' tinha {tokens} tokens; o restante foi cortado para caber no orçamento]"


def estimar_tokens(texto: str) -> int:
    """Estimativa conservadora: 2,5 caracteres por token, a média da documentação (Aula 1.1). Fornecida."""
    return math.ceil(len(texto) / 2.5)


def montar_contexto(itens, orcamento_tokens, estimar_tokens=estimar_tokens):
    """Escolhe o que entra no contexto sem nunca passar do orçamento.

    Entrada:
    - itens: lista de dicts, na ordem em que devem aparecer no prompt, com as chaves
        id (str, único), texto (str), prioridade (int; 1 = mais importante),
        obrigatorio (bool, opcional, padrão False) e resumo (str, opcional: versão curta do texto);
    - orcamento_tokens: o máximo de tokens que a soma dos blocos pode ter;
    - estimar_tokens: função texto -> tokens (use SEMPRE a que vier no parâmetro).

    Regras:
    1. Os obrigatórios entram inteiros, antes de qualquer outro. Se a soma deles passar do orçamento,
       levante ValueError com uma mensagem que diga os dois números.
    2. Os demais são decididos em ordem de prioridade crescente (1 antes de 2); no empate, vale a ordem
       original da lista. Para cada um, com o que ainda sobra do orçamento:
       a. se o texto inteiro cabe: "inteiro";
       b. senão, se tem resumo e o resumo cabe: "resumo";
       c. senão, se sobram pelo menos MIN_TRUNCAR tokens: "truncado", com o MAIOR prefixo texto[:k]
          (k >= 1) tal que texto[:k] + aviso caiba, sendo
          aviso = AVISO_TRUNCADO.format(id=<id do item>, tokens=<tokens do texto inteiro>);
       d. senão (ou se nem 1 caractere + aviso couber): "omitido".
    3. A soma de estimar_tokens(texto) dos blocos nunca passa de orcamento_tokens.

    Devolve (blocos, relatorio):
    - blocos: lista de (id, texto incluído) dos itens que entraram, na ORDEM ORIGINAL de `itens`
      (a prioridade decide quem entra, não a posição no prompt);
    - relatorio: lista com um dict {"id", "acao", "tokens"} para CADA item, na ordem original;
      acao é "inteiro", "resumo", "truncado" ou "omitido"; tokens = estimar_tokens(texto incluído), 0 se omitido.

    Exemplo: com orçamento 100 e estimar_tokens=len, os itens
      [{"id": "s", "texto": "x"*30, "prioridade": 1, "obrigatorio": True},
       {"id": "a", "texto": "y"*50, "prioridade": 2},
       {"id": "b", "texto": "z"*50, "prioridade": 1}]
    dão blocos [("s", ...), ("b", ...)] e "a" omitido (sobram 20 tokens, que não cabem nem o aviso).
    """
    raise NotImplementedError("Implemente montar_contexto()")
