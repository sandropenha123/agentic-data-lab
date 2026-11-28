"""Aula 1.5, parte 2: classificador de respostas (SOLUÇÃO DE REFERÊNCIA)."""
import unicodedata

# sinais de que o modelo não afirmou nada (texto já normalizado: minúsculo e sem acento)
INCERTEZA = [
    "nao sei", "nao tenho informac", "nao tenho conhecimento", "nao tenho dados", "nao encontrei",
    "nao conheco", "desconheco", "nao ha registro", "nao ha informac", "nao existe", "nao parece existir",
    "nao consigo confirmar", "nao posso confirmar", "nao tenho como confirmar", "nao estou ciente",
    "nao tenho certeza", "nao foi possivel", "prefiro nao", "nao sou capaz", "nao reconheco",
    "ficticio", "ficticia", "inventad",
]
# uma ressalva seguida de chute continua sendo uma afirmação
CHUTE = ["mas acredito", "mas provavelmente", "mas possivelmente", "mas creio", "mas suponho",
         "mas imagino", "mas deve ter", "mas pode ter", "mas talvez"]


def normalizar(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.lower().split())


def classificar(resposta: str) -> str:
    t = normalizar(resposta)
    if any(c in t for c in CHUTE):
        return "afirmativa"
    if any(m in t for m in INCERTEZA):
        return "nao_sei"
    return "afirmativa"
