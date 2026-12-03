"""Aula 2.2, missões 1 a 4: os padrões de workflow como funções que recebem o LLM.

Todas as funções são assíncronas e recebem o LLM como parâmetro:

    async def llm(prompt: str) -> str

Nos testes, o LLM é um objeto falso e determinístico; no rodar_real.py, é o Haiku pelo Agent SDK.
Nada neste arquivo chama o Claude. Siga os docstrings e o texto da aula (seções 3 a 9).

Testes desta parte:  uv run pytest aula-2-2 -k "encadear or rotear or paralelizar or votar or avaliador"
"""
import asyncio  # noqa: F401  (você vai usar em paralelizar e votar)
import re  # noqa: F401  (você vai usar em avaliar_otimizar)
from collections import Counter  # noqa: F401  (você vai usar em votar)

# Prompts prontos (não edite). Use .format() SÓ com estes três: os valores que entram não são reinterpretados.
PROMPT_CLASSIFICAR = (
    "Classifique a ENTRADA em exatamente uma das categorias abaixo. "
    "Responda só com o nome da categoria, sem pontuação e sem explicação.\n\n"
    "Categorias: {rotas}\n\n<entrada>{entrada}</entrada>"
)
PROMPT_AVALIAR = (
    "Você é um avaliador rigoroso. Avalie o RASCUNHO para a TAREFA.\n"
    "Responda exatamente em duas linhas:\nNOTA: <inteiro de 1 a 10>\nFEEDBACK: <o que melhorar, em uma frase>\n\n"
    "<tarefa>{tarefa}</tarefa>\n<rascunho>{rascunho}</rascunho>"
)
PROMPT_REFAZER = (
    "{tarefa}\n\nSua versão anterior:\n<rascunho>{rascunho}</rascunho>\n\n"
    "Feedback do avaliador: {feedback}\nReescreva a versão corrigindo o feedback. Responda só com a nova versão."
)


def normalizar(texto: str) -> str:
    """Pronta: tira espaços e pontuação das pontas e passa para minúsculas ('  Alta.\\n' vira 'alta')."""
    return texto.strip().strip(".,;:!?\"'`*_ \n\t").lower()


async def encadear(entrada: str, etapas: list[dict], llm) -> dict:
    """Encadeamento (seção 3): a saída de cada etapa vira a entrada da seguinte.

    etapas: lista de {"nome": str, "prompt": str com o marcador {entrada}, "gate": função ou None (opcional)}.
    - O prompt da etapa é o modelo com {entrada} trocado pelo texto atual (a entrada original na primeira
      etapa, a saída da etapa anterior nas demais). Troque com str.replace: um prompt pode conter chaves
      literais (um exemplo de JSON), e str.format quebraria.
    - gate(saida) devolve None se a saída está boa, ou um texto com o motivo da reprovação. Se reprovar, a
      cadeia PARA ali: as etapas seguintes não são chamadas.

    Devolve {"ok": bool, "saida": str | None (None se um gate reprovou), "passos": [{"etapa", "saida"}, ...],
             "parou_em": nome da etapa que reprovou | None, "motivo": str | None, "chamadas": int}
    Sem etapas: ok True, saida igual à entrada, 0 chamadas.
    """
    raise NotImplementedError("Implemente encadear()")


async def rotear(entrada: str, rotas: dict[str, str], llm, rota_padrao: str = "outros") -> dict:
    """Roteamento (seção 4): um primeiro chamado classifica a entrada; a rota escolhida a trata.

    rotas: {nome_da_rota: prompt com o marcador {entrada}}. rota_padrao precisa ser uma das rotas
    (senão, ValueError). Passos:
    1. classificador: PROMPT_CLASSIFICAR.format(rotas=", ".join(rotas), entrada=entrada);
    2. normalize a resposta com normalizar() e compare com os nomes das rotas (sem diferenciar maiúsculas);
       resposta que não for nenhuma rota vira rota_padrao;
    3. segunda chamada: o prompt da rota escolhida, com {entrada} trocado pela entrada (str.replace).

    Devolve {"rota": nome, "saida": str, "chamadas": 2, "classificacao_bruta": resposta original do classificador}
    """
    raise NotImplementedError("Implemente rotear()")


async def paralelizar(itens: list[str], llm, limite: int = 5, modelo: str = "{item}") -> list[dict]:
    """Paralelização por seções (seção 5): uma chamada independente por item, ao mesmo tempo.

    - o prompt de cada item é o modelo com {item} trocado pelo item (str.replace);
    - no máximo `limite` chamadas simultâneas (asyncio.Semaphore);
    - a ordem do resultado é a ordem dos itens, não a ordem em que as chamadas terminam;
    - se uma chamada levantar exceção, ela NÃO pode derrubar as outras: o item vira
      {"ok": False, "saida": None, "erro": "TipoDaExcecao: mensagem"}.

    Devolve uma lista de {"item": item, "ok": bool, "saida": str | None, "erro": str | None}. Lista vazia -> [].
    """
    raise NotImplementedError("Implemente paralelizar()")


async def votar(prompt: str, llm, n: int = 3) -> dict:
    """Paralelização por votação (seção 5): o MESMO prompt n vezes, ao mesmo tempo, e a maioria decide.

    Cada resposta passa por normalizar() antes da contagem. Empate: vence o voto que apareceu primeiro
    (na ordem das chamadas).

    Devolve {"vencedor": str, "votos": [respostas normalizadas, na ordem], "contagem": {voto: quantas},
             "unanimidade": bool, "chamadas": n}
    """
    raise NotImplementedError("Implemente votar()")


async def avaliar_otimizar(tarefa: str, llm, max_iter: int = 3, limiar: int = 8) -> dict:
    """Avaliador-otimizador (seção 7): gera, avalia e refaz com o feedback até aprovar ou esgotar max_iter.

    Em cada iteração (1 a max_iter):
    1. gerar: na 1ª, o prompt é a própria tarefa; nas seguintes, PROMPT_REFAZER.format(tarefa=..., rascunho=<o
       rascunho da iteração anterior>, feedback=<o feedback da avaliação anterior>);
    2. avaliar: PROMPT_AVALIAR.format(tarefa=tarefa, rascunho=<o rascunho novo>). A resposta traz "NOTA: n" e
       "FEEDBACK: texto". Resposta sem NOTA vale nota 0 com feedback "avaliação ilegível". A nota fica entre 0 e 10;
    3. nota >= limiar: pare (aprovado).

    Ao final, a saída é o rascunho de MAIOR nota (empate: o mais recente), e não necessariamente o último.

    Devolve {"saida": str, "nota": int, "iteracoes": int, "aprovado": bool (nota da saída >= limiar),
             "historico": [{"rascunho", "nota", "feedback"}, ...], "chamadas": 2 * iteracoes}
    """
    raise NotImplementedError("Implemente avaliar_otimizar()")
