"""Aula 2.1: o loop do agente, escrito à mão (SOLUÇÃO DE REFERÊNCIA)."""


def rodar_loop(llm, executar, pergunta, max_turnos=8):
    mensagens = [{"role": "user", "content": pergunta}]
    chamadas, tok_in, tok_out = [], 0, 0
    for turno in range(1, max_turnos + 1):
        resposta = llm(mensagens)
        uso = resposta.get("usage") or {}
        tok_in += int(uso.get("input_tokens", 0))
        tok_out += int(uso.get("output_tokens", 0))
        conteudo = resposta["content"]
        mensagens.append({"role": "assistant", "content": conteudo})
        pedidos = [b for b in conteudo if b.get("type") == "tool_use"]
        if not pedidos:
            texto = "".join(b.get("text", "") for b in conteudo if b.get("type") == "text")
            return {"subtipo": "success", "resposta": texto, "turnos": turno, "mensagens": mensagens,
                    "chamadas": chamadas, "tokens_entrada": tok_in, "tokens_saida": tok_out}
        if turno == max_turnos:
            break
        resultados = []
        for b in pedidos:
            try:
                r = executar(b["name"], b.get("input", {}))
            except Exception as e:
                r = {"conteudo": f"Erro: {type(e).__name__}: {e}", "is_error": True}
            bloco = {"type": "tool_result", "tool_use_id": b["id"], "content": r["conteudo"]}
            if r.get("is_error"):
                bloco["is_error"] = True
            resultados.append(bloco)
            chamadas.append({"nome": b["name"], "entrada": b.get("input", {}), "is_error": bool(r.get("is_error"))})
        mensagens.append({"role": "user", "content": resultados})
    return {"subtipo": "error_max_turns", "resposta": None, "turnos": max_turnos, "mensagens": mensagens,
            "chamadas": chamadas, "tokens_entrada": tok_in, "tokens_saida": tok_out}
