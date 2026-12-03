"""Hook PreToolUse do plugin time-dados: trava de escrita em produção.

O Claude Code chama este script antes de cada uso de Bash, Write ou Edit e manda o evento
como JSON pela entrada padrão. O script decide:

- escrita (INSERT, UPDATE, DELETE...) num alvo de produção   -> "deny" (bloqueia);
- DROP ou TRUNCATE em qualquer alvo                            -> "ask"  (pede confirmação humana);
- qualquer outra coisa                                         -> sem decisão (fluxo normal de permissões).

A decisão sai como JSON na saída padrão, com código de saída 0. Entrada ilegível ou qualquer
erro interno é tratado como perigo: o script falha fechado (código 2, motivo na saída de erro).

Teste sem o Claude Code (a partir da pasta labs):
    uv run aula-4-4/simular_hook.py
"""
import json
import re
import sys

ESCRITA = ("insert", "update", "delete", "merge", "drop", "truncate", "alter", "create", "replace", "grant", "revoke")
DESTRUTIVOS = ("drop", "truncate")
# "prod" e variações como pedaço de identificador: prod.vendas, dw_prod e --alvo=prd casam; produto não.
RE_PRODUCAO = re.compile(r"(?<![a-z0-9])(prod|producao|produção|prd)(?![a-z0-9à-ú])", re.IGNORECASE)


def verbos(texto: str, lista: tuple[str, ...]) -> list[str]:
    """Palavras da lista que aparecem inteiras no texto (sem diferenciar maiúsculas).

    "Inteira" quer dizer sem letra, dígito ou "_" colado: updated_at e created_at não contam.
    De propósito, NÃO removemos aspas nem comentários: no Bash, o SQL costuma vir entre aspas
    simples e os argumentos começam com "--". Limpar o texto abriria brechas; um falso positivo
    (bloquear um SELECT que cita 'DELETE' num literal) é o preço aceito de uma trava.
    """
    return [p.upper() for p in lista
            if re.search(rf"(?<![a-z0-9_]){p}(?![a-z0-9_])", texto, flags=re.IGNORECASE)]


def alvo_producao(texto: str) -> bool:
    return bool(RE_PRODUCAO.search(texto))


def extrair_texto(tool_name: str, tool_input: dict) -> str:
    """O texto que a ferramenta vai executar ou gravar ("" para ferramentas que não interessam)."""
    if tool_name == "Bash":
        return str(tool_input.get("command", ""))
    if tool_name == "Write":
        return f"{tool_input.get('file_path', '')}\n{tool_input.get('content', '')}"
    if tool_name == "Edit":
        return f"{tool_input.get('file_path', '')}\n{tool_input.get('new_string', '')}"
    return ""


def _saida(decisao: str, motivo: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": decisao,
                                   "permissionDecisionReason": motivo}}


def decidir(evento: dict) -> dict | None:
    texto = extrair_texto(evento.get("tool_name", ""), evento.get("tool_input") or {})
    escrita = verbos(texto, ESCRITA)
    if escrita and alvo_producao(texto):
        return _saida("deny", f"BLOQUEADO pela trava do time-dados: escrita ({', '.join(escrita)}) em produção. "
                              "Use o ambiente de homologação ou peça a alguém com acesso.")
    if verbos(texto, DESTRUTIVOS):
        return _saida("ask", "Comando destrutivo (DROP/TRUNCATE): confirme antes de executar.")
    return None


def main() -> int:
    try:
        evento = json.loads(sys.stdin.read())
        if not isinstance(evento, dict) or not isinstance(evento.get("tool_input") or {}, dict):
            raise ValueError("o evento não é um objeto JSON com tool_input em forma de objeto")
        saida = decidir(evento)
    except Exception as e:  # entrada ilegível ou qualquer erro interno: na dúvida, não executa
        print(f"trava_producao: não consegui avaliar o evento ({e}); bloqueando por segurança.", file=sys.stderr)
        return 2  # falha FECHADA. O código 1 (o de uma exceção solta) deixaria a ferramenta executar.
    if saida is not None:
        print(json.dumps(saida, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
