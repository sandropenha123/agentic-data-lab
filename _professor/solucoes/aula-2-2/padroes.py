"""Aula 2.2: os padrões de workflow como funções que recebem o LLM (SOLUÇÃO DE REFERÊNCIA)."""
import asyncio
import re
from collections import Counter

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


async def encadear(entrada, etapas, llm):
    atual, passos = entrada, []
    for etapa in etapas:
        saida = await llm(etapa["prompt"].replace("{entrada}", atual))
        passos.append({"etapa": etapa["nome"], "saida": saida})
        gate = etapa.get("gate")
        motivo = gate(saida) if gate else None
        if motivo:
            return {"ok": False, "saida": None, "passos": passos, "parou_em": etapa["nome"],
                    "motivo": motivo, "chamadas": len(passos)}
        atual = saida
    return {"ok": True, "saida": atual, "passos": passos, "parou_em": None, "motivo": None, "chamadas": len(passos)}


async def rotear(entrada, rotas, llm, rota_padrao="outros"):
    if rota_padrao not in rotas:
        raise ValueError(f"rota_padrao {rota_padrao!r} precisa ser uma das rotas: {', '.join(rotas)}")
    bruta = await llm(PROMPT_CLASSIFICAR.format(rotas=", ".join(rotas), entrada=entrada))
    por_nome = {nome.lower(): nome for nome in rotas}
    rota = por_nome.get(normalizar(bruta), rota_padrao)
    saida = await llm(rotas[rota].replace("{entrada}", entrada))
    return {"rota": rota, "saida": saida, "chamadas": 2, "classificacao_bruta": bruta}


async def paralelizar(itens, llm, limite=5, modelo="{item}"):
    vagas = asyncio.Semaphore(limite)

    async def um(item):
        async with vagas:
            try:
                saida = await llm(modelo.replace("{item}", str(item)))
            except Exception as e:  # uma falha não pode derrubar as outras
                return {"item": item, "ok": False, "saida": None, "erro": f"{type(e).__name__}: {e}"}
            return {"item": item, "ok": True, "saida": saida, "erro": None}

    return list(await asyncio.gather(*(um(i) for i in itens)))


async def votar(prompt, llm, n=3):
    respostas = await asyncio.gather(*(llm(prompt) for _ in range(n)))
    votos = [normalizar(r) for r in respostas]
    contagem = Counter(votos)
    topo = max(contagem.values())
    vencedor = next(v for v in votos if contagem[v] == topo)  # empate: o primeiro a aparecer
    return {"vencedor": vencedor, "votos": votos, "contagem": dict(contagem),
            "unanimidade": topo == n, "chamadas": n}


def _ler_avaliacao(texto):
    achou = re.search(r"NOTA:\s*(\d+)", texto)
    if not achou:
        return 0, "avaliação ilegível"
    fb = re.search(r"FEEDBACK:\s*(.+)", texto, re.S)
    return max(0, min(10, int(achou.group(1)))), (fb.group(1).strip() if fb else "")


async def avaliar_otimizar(tarefa, llm, max_iter=3, limiar=8):
    historico, rascunho, feedback = [], None, None
    for _ in range(max_iter):
        prompt = tarefa if rascunho is None else PROMPT_REFAZER.format(tarefa=tarefa, rascunho=rascunho,
                                                                       feedback=feedback)
        rascunho = await llm(prompt)
        nota, feedback = _ler_avaliacao(await llm(PROMPT_AVALIAR.format(tarefa=tarefa, rascunho=rascunho)))
        historico.append({"rascunho": rascunho, "nota": nota, "feedback": feedback})
        if nota >= limiar:
            break
    melhor = max(reversed(historico), key=lambda h: h["nota"])  # empate: o mais recente
    return {"saida": melhor["rascunho"], "nota": melhor["nota"], "iteracoes": len(historico),
            "aprovado": melhor["nota"] >= limiar, "historico": historico, "chamadas": 2 * len(historico)}
