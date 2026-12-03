"""Aula 4.1, missão 4: o agente de inteligência de mercado com o Agent SDK.

Três peças, todas suas:
- definir_ferramentas(con): embrulha as 4 funções de ferramentas.py com @tool (nome, descrição, esquema);
- montar_opcoes(con, max_turns): o ClaudeAgentOptions do agente (modelo, prompt, ferramentas, permissões);
- rodar_pergunta(pergunta, opcoes): o runner que consome o fluxo de mensagens, mostra cada passo
  ao vivo e devolve os eventos do trace.

Nada aqui é executado na importação: os testes importam este módulo sem chamar o modelo.
Quem chama o Claude é o rodar_lab.py (missão 5).
"""
import time
from typing import Any, Callable

from claude_agent_sdk import ClaudeAgentOptions, ToolAnnotations, create_sdk_mcp_server, query, tool

import ferramentas as f
import registro

SERVIDOR = "mercado"
MODELO = "haiku"

SISTEMA = """Você é o analista de inteligência de mercado da Vale Verde Bebidas, uma fabricante de sucos,
água, isotônicos e chás que vende em cinco regiões do Brasil. Quem pergunta é o time comercial.

Como trabalhar:
- Responda só com números que vieram das ferramentas. Nunca estime nem invente valores.
- Se não souber quais regiões, categorias ou meses existem, chame catalogo primeiro.
- Prefira poucas chamadas bem filtradas a muitas chamadas genéricas.
- Se uma ferramenta devolver erro, leia a mensagem, corrija os argumentos e tente de novo uma vez.
- Os dados vão de 2025-07 a 2026-06. Não faça previsões para fora desse período: diga que não há dados.
- Lembre que dezembro a fevereiro é alta estação: compare participação, e não só receita, antes de concluir.

Formato da resposta: até 8 linhas, em português, com os números principais e o período de cada um.
Termine com uma linha "Fonte:" listando as ferramentas usadas."""

ENUM_REGIAO = {"type": "string", "enum": f.REGIOES}
ENUM_CATEGORIA = {"type": "string", "enum": f.CATEGORIAS}
MES = {"type": "string", "pattern": r"^\d{4}-\d{2}$"}
SO_LEITURA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def definir_ferramentas(con) -> list:
    """Devolve as 4 ferramentas do agente (objetos SdkMcpTool criados com @tool), nesta ordem:
    catalogo, participacao_mercado, comparar_precos, variacao_vendas.

    Contrato (os testes conferem):
    - o nome de cada uma é exatamente o de ferramentas.FERRAMENTAS;
    - a descrição tem pelo menos 120 caracteres e diz o que a ferramenta devolve e QUANDO usá-la;
    - o esquema é JSON Schema completo: {"type": "object", "properties": {...}, "required": [...],
      "additionalProperties": False}; regiao e categoria usam "enum" com f.REGIOES e f.CATEGORIAS;
      campos de mês têm "description" com o formato AAAA-MM; required igual ao de ferramentas.py;
    - annotations=ToolAnnotations(readOnlyHint=True, ...): todas só leem o banco;
    - o handler é async, chama f.executar(con, <nome>, args) e devolve o dict dele sem alterar.
    """
    raise NotImplementedError("Implemente definir_ferramentas()")


def montar_opcoes(con, max_turns: int = 8) -> ClaudeAgentOptions:
    """O ClaudeAgentOptions do agente. Contrato (os testes conferem):
    - model = MODELO ("haiku") e system_prompt = SISTEMA;
    - mcp_servers = {SERVIDOR: create_sdk_mcp_server(name=SERVIDOR, version="1.0.0", tools=definir_ferramentas(con))};
    - tools = []  (nenhuma ferramenta embutida do Claude Code: nada de Bash, Read, Write...);
    - allowed_tools = os 4 nomes completos "mcp__mercado__<nome>", na ordem de ferramentas.FERRAMENTAS;
    - permission_mode = "dontAsk"  (o que não foi pré-aprovado é negado, sem perguntar a ninguém);
    - max_turns = o parâmetro;
    - setting_sources = []  (não carrega as configurações de usuário, projeto e local: CLAUDE.md, skills...);
    - strict_mcp_config = True  (só o servidor passado aqui: sem os conectores MCP da sua conta do claude.ai);
    - env = {"ENABLE_TOOL_SEARCH": "false",            (4 ferramentas cabem no contexto; sem busca de ferramentas)
             "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}   (sem a memória automática da sua máquina no prompt).
    """
    raise NotImplementedError("Implemente montar_opcoes()")


def descrever(ev: dict) -> str:
    """Uma linha legível para cada evento (fornecida: use no rodar_pergunta)."""
    t = ev["tipo"]
    if t == "inicio":
        return f"  [início] modelo {ev['modelo']} · ferramentas: {', '.join(ev['ferramentas'])}"
    if t == "pensamento":
        return f"  [pensa] ({ev['caracteres']} caracteres)"
    if t == "texto":
        return "  [texto] " + " ".join(ev["texto"].split())[:160]
    if t == "chamada":
        return f"  [chama] {ev['ferramenta']}({ev['entrada']})"
    if t == "resultado":
        return f"  [{'ERRO' if ev['erro'] else 'ok'}] {ev['caracteres']} caracteres de resultado"
    if t == "fim":
        return (f"  [fim] {ev['subtipo']} · {ev['turnos']} turnos · {ev['duracao_ms'] / 1000:.1f} s · "
                f"US$ {ev['custo_usd']:.4f} (estimativa do SDK)")
    return f"  [{t}]"


async def rodar_pergunta(pergunta: str, opcoes: ClaudeAgentOptions, mostrar: Callable[[str], None] = print) -> tuple[list[dict], float]:
    """Roda UMA pergunta e devolve (eventos, segundos de relógio).

    - consuma `query(prompt=pergunta, options=opcoes)` com `async for`;
    - para cada mensagem, gere os eventos com registro.eventos_da_mensagem, guarde-os na ordem e
      mostre cada um na hora com mostrar(descrever(ev)) (é o "streaming" do lab);
    - uma query() de uma única vez LEVANTA exceção depois de entregar um resultado de erro
      (ex.: error_max_turns): capture a exceção, mostre-a e devolva os eventos já coletados
      (o evento "fim" com o subtipo de erro já estará na lista);
    - se a exceção vier sem nenhum evento "fim" (falha de conexão, Claude Code fora do PATH),
      acrescente {"tipo": "fim", "subtipo": "falha", "turnos": 0, "duracao_ms": 0, "custo_usd": 0.0,
      "tokens_entrada": 0, "tokens_saida": 0, "cache_leitura": 0, "cache_gravacao": 0, "resposta": None}
      e um evento {"tipo": "texto", "texto": "<TipoDaExcecao>: <mensagem>"} antes dele;
    - meça os segundos com time.perf_counter().
    """
    raise NotImplementedError("Implemente rodar_pergunta()")
