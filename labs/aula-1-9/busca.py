"""Aula 1.9: a sua busca lexical (BM25).

Implemente normalizar() e recuperar() seguindo as seções 3 e 4 do texto da aula.
Os testes (uv run pytest aula-1-9 -k busca) conferem cada contrato descrito nos docstrings.
"""
import math  # noqa: F401  (você vai precisar para o log do IDF)
import re  # noqa: F401
import unicodedata  # noqa: F401  (para tirar os acentos)
from collections import Counter  # noqa: F401
from pathlib import Path

import duckdb  # noqa: F401

BANCO = Path(__file__).resolve().parents[2] / "dados" / "curso.duckdb"
TAM_RADICAL = 5          # o radical de cada palavra: os primeiros 5 caracteres
K1, B = 1.2, 0.75        # parâmetros do BM25
STOPWORDS = {            # já sem acento: compare DEPOIS de tirar os acentos
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "em", "no", "na", "nos",
    "nas", "por", "para", "pra", "com", "sem", "ao", "aos", "e", "ou", "que", "se", "qual", "quais", "quanto",
    "quantos", "quanta", "quantas", "como", "onde", "quando", "eu", "meu", "minha", "meus", "minhas", "voce",
    "seu", "sua", "seus", "suas", "isso", "esse", "essa", "este", "esta", "ja", "ainda", "mais", "muito",
    "posso", "pode", "consigo", "preciso", "tem", "ha", "foi", "ser", "sao", "e", "ate", "apos", "depois",
}


def normalizar(texto: str) -> list[str]:
    """Transforma um texto na lista de termos usada pela busca, na ordem em que aparecem.

    1. minúsculas e sem acentos ("Devolução" vira "devolucao"; use unicodedata.normalize("NFD", ...)
       e descarte os caracteres da categoria "Mn");
    2. palavras = sequências de letras e dígitos (re.findall(r"[a-z0-9]+", ...));
    3. descarte as que estão em STOPWORDS;
    4. corte cada palavra no radical: os primeiros TAM_RADICAL caracteres ("devolver" e "devolucao" viram "devol").
    Exemplo: normalizar("Qual é o prazo para devolver um produto?") == ["prazo", "devol", "produ"].
    """
    raise NotImplementedError("Implemente normalizar()")


def recuperar(pergunta: str, k: int = 3) -> list[tuple[str, float]]:
    """Devolve os k documentos de lab.documentos com maior BM25 para a pergunta: [(doc_id, score), ...].

    - Leia lab.documentos (doc_id, titulo, texto) DENTRO desta função, com
      duckdb.connect(str(BANCO), read_only=True), e feche a conexão antes de sair (with ou try/finally).
      Uma conexão esquecida aberta impede o rag.py de gravar no banco.
    - O texto de cada documento é titulo + " " + texto, passado por normalizar().
    - Cada termo DISTINTO da pergunta (normalizar(pergunta)) soma, em cada documento:
          idf(t) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * tamanho_do_doc / tamanho_medio))
      com idf(t) = log(1 + (N - n_t + 0.5) / (n_t + 0.5)), em que N é o número de documentos,
      n_t o número de documentos que contêm t, tf a contagem de t no documento e os tamanhos
      contados em termos (depois de normalizar).
    - Só entram documentos com score > 0. Ordem: score decrescente; no empate, doc_id crescente.
    - No máximo k pares. Pergunta sem nenhum termo conhecido devolve [].
    """
    raise NotImplementedError("Implemente recuperar()")
