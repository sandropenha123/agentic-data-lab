"""Aula 1.9: a sua busca lexical com BM25 (SOLUÇÃO DE REFERÊNCIA do professor)."""
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

import duckdb

BANCO = Path(__file__).resolve().parents[2] / "dados" / "curso.duckdb"
TAM_RADICAL = 5
K1, B = 1.2, 0.75
STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "em", "no", "na", "nos",
    "nas", "por", "para", "pra", "com", "sem", "ao", "aos", "e", "ou", "que", "se", "qual", "quais", "quanto",
    "quantos", "quanta", "quantas", "como", "onde", "quando", "eu", "meu", "minha", "meus", "minhas", "voce",
    "seu", "sua", "seus", "suas", "isso", "esse", "essa", "este", "esta", "ja", "ainda", "mais", "muito",
    "posso", "pode", "consigo", "preciso", "tem", "ha", "foi", "ser", "sao", "e", "ate", "apos", "depois",
}


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sem acento, só letras e dígitos, sem stopwords, cortado no radical de TAM_RADICAL letras."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    palavras = re.findall(r"[a-z0-9]+", sem_acento)
    return [p[:TAM_RADICAL] for p in palavras if p not in STOPWORDS]


def _documentos():
    con = duckdb.connect(str(BANCO), read_only=True)   # abre só para ler e fecha logo depois
    try:
        return con.execute("SELECT doc_id, titulo, texto FROM lab.documentos ORDER BY doc_id").fetchall()
    finally:
        con.close()


def recuperar(pergunta: str, k: int = 3) -> list[tuple[str, float]]:
    """Os k documentos com maior BM25 para a pergunta (score > 0), do maior para o menor."""
    docs = [(doc_id, normalizar(f"{titulo} {texto}")) for doc_id, titulo, texto in _documentos()]
    n_docs = len(docs)
    media = sum(len(t) for _, t in docs) / n_docs
    df = Counter(termo for _, termos in docs for termo in set(termos))
    consulta = set(normalizar(pergunta))
    resultado = []
    for doc_id, termos in docs:
        tf = Counter(termos)
        score = 0.0
        for termo in consulta:
            if tf[termo] == 0:
                continue
            idf = math.log(1 + (n_docs - df[termo] + 0.5) / (df[termo] + 0.5))
            score += idf * tf[termo] * (K1 + 1) / (tf[termo] + K1 * (1 - B + B * len(termos) / media))
        if score > 0:
            resultado.append((doc_id, score))
    resultado.sort(key=lambda par: (-par[1], par[0]))
    return resultado[:k]
