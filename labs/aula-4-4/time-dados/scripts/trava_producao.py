"""Hook PreToolUse do plugin time-dados: trava de escrita em produção.

O Claude Code chama este script ANTES de cada uso de Bash, Write ou Edit e manda o evento como
JSON pela entrada padrão (stdin). Exemplo de evento (campos que importam aqui):

    {"session_id": "abc123", "hook_event_name": "PreToolUse", "tool_name": "Bash",
     "tool_input": {"command": "python dbcli.py --alvo prod --sql 'DELETE FROM vendas'"}}

Regras do time:
- escrita (um verbo de ESCRITA) num alvo de produção        -> decisão "deny" (bloqueia);
- DROP ou TRUNCATE em qualquer alvo                          -> decisão "ask"  (um humano confirma);
- qualquer outra coisa                                       -> nenhuma decisão (fluxo normal de permissões).

Implemente as funções marcadas com NotImplementedError. Teste sem o Claude Code:
    uv run aula-4-4/simular_hook.py
    uv run pytest aula-4-4 -k trava
"""
import json
import re
import sys

ESCRITA = ("insert", "update", "delete", "merge", "drop", "truncate", "alter", "create", "replace", "grant", "revoke")
DESTRUTIVOS = ("drop", "truncate")
# "prod" e variações como pedaço de identificador: prod.vendas, dw_prod e --alvo=prd casam; produto não.
RE_PRODUCAO = re.compile(r"(?<![a-z0-9])(prod|producao|produção|prd)(?![a-z0-9à-ú])", re.IGNORECASE)


def verbos(texto: str, lista: tuple[str, ...]) -> list[str]:
    """Devolve, em MAIÚSCULAS e na ordem de `lista`, as palavras da lista que aparecem inteiras no texto.

    - Sem diferenciar maiúsculas: "delete from" conta como DELETE.
    - "Inteira" = sem letra, dígito ou "_" colado antes ou depois: updated_at, created_at e
      is_deleted NÃO contam. Dica: re.search(rf"(?<![a-z0-9_]){p}(?![a-z0-9_])", texto, re.IGNORECASE).
    - NÃO remova aspas nem comentários antes de procurar: no Bash o SQL costuma vir entre aspas
      simples e os argumentos começam com "--" (a seção 10 do texto explica a brecha).
    Ex.: verbos("delete from prod.vendas; DROP TABLE x", ESCRITA) == ["DELETE", "DROP"]
    """
    raise NotImplementedError("Implemente verbos()")


def alvo_producao(texto: str) -> bool:
    """True se o texto aponta para produção (use RE_PRODUCAO). Ex.: "prod.vendas" -> True; "produto" -> False."""
    raise NotImplementedError("Implemente alvo_producao()")


def extrair_texto(tool_name: str, tool_input: dict) -> str:
    """O texto que a ferramenta vai executar ou gravar.

    - Bash  -> tool_input["command"]
    - Write -> file_path + "\n" + content
    - Edit  -> file_path + "\n" + new_string
    - qualquer outra ferramenta -> ""
    Campos ausentes valem "" (use .get).
    """
    raise NotImplementedError("Implemente extrair_texto()")


def _saida(decisao: str, motivo: str) -> dict:
    """Fornecida: o JSON que o Claude Code espera de um hook PreToolUse que decide."""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": decisao,
                                   "permissionDecisionReason": motivo}}


def decidir(evento: dict) -> dict | None:
    """Aplica as regras do time ao evento e devolve _saida(...) ou None.

    - escrita em produção -> _saida("deny", motivo); o motivo deve começar com "BLOQUEADO" e
      dizer quais verbos foram encontrados (o Claude lê esse texto e muda de plano);
    - senão, DROP/TRUNCATE em qualquer alvo -> _saida("ask", motivo);
    - senão -> None.
    O evento pode vir sem tool_input (use evento.get("tool_input") or {}).
    """
    raise NotImplementedError("Implemente decidir()")


def main() -> int:
    """Lê o evento do stdin, decide e devolve o código de saída.

    - JSON válido (um objeto, cujo tool_input também é um objeto): imprime json.dumps(decisão) no
      stdout se houver decisão; devolve 0.
    - Entrada ilegível, que não é um objeto JSON, com tool_input que não é objeto, ou QUALQUER erro
      interno ao decidir: escreve o motivo no stderr e devolve 2 (falha FECHADA: o Claude Code
      bloqueia a ferramenta). Atenção: o código 1 (o de uma exceção solta) NÃO bloqueia: a
      ferramenta executaria. Capture a exceção e devolva 2.
    """
    raise NotImplementedError("Implemente main()")


if __name__ == "__main__":
    for fluxo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
