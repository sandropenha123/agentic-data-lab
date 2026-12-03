"""Aula 2.2: os dados e os prompts do rodar_real.py (cenário fictício: ocorrências da Loja Aurora).

Nada aqui precisa ser editado. Os prompts mostram o que cada padrão recebe:
- ETAPAS_CADEIA: o encadeamento de 3 etapas, com gates programáticos entre elas;
- ROTAS: as rotas do roteamento (a rota "outros" é a padrão);
- PROMPT_RESUMIR / PROMPT_URGENCIA / TAREFA_RESUMO_EXECUTIVO: paralelização, votação e avaliador-otimizador.
"""
import json
import re

OCORRENCIAS = [
    {"id": "O1", "texto": "Pedido P00412 do cliente C0042 chegou com 2 caixas de detergente amassadas. "
                          "O cliente pede a troca. Valor do pedido: R$ 187,50."},
    {"id": "O2", "texto": "Cobrança em duplicidade no pedido P01977: R$ 342,10 foram debitados duas vezes "
                          "no cartão do cliente C0107."},
    {"id": "O3", "texto": "O caminhão atrasou 3 dias na entrega do pedido P02210 em Manaus. "
                          "O cliente C0015 ameaça cancelar o contrato."},
    {"id": "O4", "texto": "O cliente C0088 pergunta se o sabão em pó da marca Brisa pode ser usado "
                          "em máquina de lavar de carga frontal."},
    {"id": "O5", "texto": "A nota fiscal do pedido P01530 saiu com o CNPJ errado e o cliente C0150 "
                          "não consegue lançar a mercadoria no estoque."},
]


def json_da_saida(texto: str):
    """Lê um JSON de dentro da resposta do modelo (tolera cercas de código ```json). Devolve None se não houver."""
    limpo = re.sub(r"```(?:json)?", "", texto).strip()
    ini, fim = limpo.find("{"), limpo.rfind("}")
    if ini < 0 or fim <= ini:
        return None
    try:
        return json.loads(limpo[ini:fim + 1])
    except ValueError:
        return None


def gate_extracao(saida: str):
    """Gate da etapa 1: JSON válido com as quatro chaves. Devolve None se estiver bom, ou o motivo."""
    dados = json_da_saida(saida)
    if not isinstance(dados, dict):
        return "a saída não é um JSON válido"
    faltam = [k for k in ("pedido", "cliente", "problema", "valor") if k not in dados]
    return f"faltam as chaves: {', '.join(faltam)}" if faltam else None


def gate_gravidade(saida: str):
    """Gate da etapa 2: o JSON precisa ter 'gravidade' inteira de 1 a 5."""
    dados = json_da_saida(saida)
    if not isinstance(dados, dict):
        return "a saída não é um JSON válido"
    g = dados.get("gravidade")
    if isinstance(g, bool) or not isinstance(g, int) or not 1 <= g <= 5:
        return f"gravidade inválida: {g!r} (esperado inteiro de 1 a 5)"
    return None


# O prompt da etapa 1 tem chaves LITERAIS (o exemplo de JSON): é de propósito. Quem usa str.format quebra aqui.
ETAPAS_CADEIA = [
    {"nome": "extrair",
     "prompt": "Extraia da ocorrência abaixo os dados em JSON, neste formato: "
               '{"pedido": "P00000", "cliente": "C0000", "problema": "texto curto", "valor": 0.0}. '
               "Use null para o que não aparecer. Responda só com o JSON.\n\n<ocorrencia>{entrada}</ocorrencia>",
     "gate": gate_extracao},
    {"nome": "gravidade",
     "prompt": "Abaixo há o JSON de uma ocorrência. Devolva o mesmo JSON com uma chave nova, \"gravidade\", "
               "um inteiro de 1 (baixa) a 5 (crítica). Responda só com o JSON.\n\n<json>{entrada}</json>",
     "gate": gate_gravidade},
    {"nome": "mensagem",
     "prompt": "Com base no JSON abaixo, escreva uma mensagem de duas frases ao cliente: reconheça o problema e "
               "diga o próximo passo. Se a gravidade for 4 ou 5, peça desculpas explicitamente.\n\n"
               "<json>{entrada}</json>",
     "gate": None},
]

ROTAS = {
    "financeiro": "Você é do time financeiro da Loja Aurora. Em uma frase, diga o próximo passo para resolver "
                  "esta ocorrência:\n<ocorrencia>{entrada}</ocorrencia>",
    "logistica": "Você é do time de logística da Loja Aurora. Em uma frase, diga o próximo passo para resolver "
                 "esta ocorrência:\n<ocorrencia>{entrada}</ocorrencia>",
    "produto": "Você é do time de produto da Loja Aurora. Responda a dúvida do cliente em uma frase:\n"
               "<ocorrencia>{entrada}</ocorrencia>",
    "outros": "Você é do atendimento geral da Loja Aurora. Em uma frase, diga a qual time encaminhar esta "
              "ocorrência:\n<ocorrencia>{entrada}</ocorrencia>",
}

PROMPT_RESUMIR = ("Resuma a ocorrência em até 12 palavras, sem perder o número do pedido nem o valor, se houver:\n"
                  "<ocorrencia>{item}</ocorrencia>")

PROMPT_URGENCIA = ("Classifique a urgência da ocorrência como baixa, media ou alta. "
                   "Responda só com uma palavra.\n<ocorrencia>{entrada}</ocorrencia>")

TAREFA_RESUMO_EXECUTIVO = (
    "Escreva um resumo executivo de no máximo 30 palavras sobre as ocorrências de entrega abaixo. "
    "Critérios: citar pelo menos dois números (valores em R$ ou dias) e terminar com uma ação recomendada.\n\n"
    + "\n".join(f"- {o['id']}: {o['texto']}" for o in OCORRENCIAS)
)
