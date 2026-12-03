"""Aula 2.1, missão 3: o loop do agente, escrito à mão (seção 4 do texto).

É o mesmo ciclo que o Agent SDK roda por você, com mensagens no formato da Messages API.
O modelo é injetado como função: nos testes, um LLM falso e determinístico; nada aqui chama o Claude.

Testes desta parte:  uv run pytest aula-2-1 -k loop
"""


def rodar_loop(llm, executar, pergunta: str, max_turnos: int = 8) -> dict:
    """Roda o ciclo pensar-agir-observar até a resposta final ou até estourar max_turnos.

    Contratos:
    - llm(mensagens) -> {"stop_reason": str, "content": [blocos], "usage": {"input_tokens": int, "output_tokens": int}}
      blocos: {"type": "text", "text": ...} ou {"type": "tool_use", "id": ..., "name": ..., "input": {...}}
    - executar(nome, entrada) -> {"conteudo": str, "is_error": bool}  (pode levantar exceção: trate)

    Algoritmo:
    1. mensagens = [{"role": "user", "content": pergunta}].
    2. Em cada turno (no máximo max_turnos chamadas a llm):
       a. chame llm(mensagens); some usage.input_tokens e usage.output_tokens;
       b. anexe {"role": "assistant", "content": <content da resposta, sem alterar>};
       c. se não houver nenhum bloco tool_use: FIM com subtipo "success" e resposta = textos concatenados;
       d. se este já era o turno número max_turnos: FIM com subtipo "error_max_turns", resposta None,
          SEM executar as ferramentas pedidas neste turno;
       e. execute cada tool_use, na ordem; se executar levantar exceção, o resultado vira
          {"conteudo": "Erro: <TipoDaExcecao>: <mensagem>", "is_error": True};
       f. anexe UMA mensagem {"role": "user", "content": [resultados]}, um bloco por tool_use, na mesma ordem:
          {"type": "tool_result", "tool_use_id": <id do tool_use>, "content": conteudo}
          com "is_error": True só quando houve erro (não inclua a chave nos sucessos).

    Devolve:
        {"subtipo": "success" | "error_max_turns", "resposta": str | None, "turnos": int (chamadas feitas a llm),
         "mensagens": list, "chamadas": [{"nome", "entrada", "is_error"}, ...] (só as executadas),
         "tokens_entrada": int, "tokens_saida": int}
    """
    raise NotImplementedError("Implemente rodar_loop()")
