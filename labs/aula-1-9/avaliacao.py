"""Aula 1.9, missão 4: avalie a sua busca e o seu mini-RAG.

Escreva este script (pode usar o Claude Code como par). Rodar a partir da pasta labs:
    uv run aula-1-9/avaliacao.py

Ele deve imprimir, nesta ordem:

1. Para cada pergunta de base.PERGUNTAS_BUSCA: o id, a pergunta, o documento esperado, o top 3 do seu
   recuperar() e se acertou. A pergunta com sem_sobreposicao=True aparece, mas fica FORA das contas.
2. Exatamente estas duas linhas (contas só com as 9 perguntas com sem_sobreposicao=False):
       recall@3: N/9           (quantas têm o documento esperado no top 3)
       mrr@3: 0,94             (média de 1/posição do documento esperado no top 3; 0 se não aparece)
3. Para cada pergunta de base.PERGUNTAS_RAG, lidas de lab.rag (abra com read_only=True): o id, a
   pergunta, os documentos usados e as duas respostas, em linhas que comecem com "sem contexto:" e
   "com contexto:".
4. Exatamente esta linha:
       rag com citação: N/4
   N = quantas das 4 perguntas COM resposta na base (documento esperado diferente de None) têm, na
   variante com_contexto, a citação do documento esperado (por exemplo "[d01]") E o fato esperado
   (re.search da regex de base.PERGUNTAS_RAG, sem diferenciar maiúsculas).
"""
import re  # noqa: F401
import sys
from pathlib import Path

import duckdb  # noqa: F401

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from base import BANCO, PERGUNTAS_BUSCA, PERGUNTAS_RAG  # noqa: E402,F401
from busca import recuperar  # noqa: E402,F401


def main():
    raise NotImplementedError("Escreva o avaliacao.py (missão 4 do LAB.md)")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
