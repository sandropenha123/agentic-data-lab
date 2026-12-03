"""Hook PostToolUse do plugin time-dados: registro de auditoria.

Depois de cada ferramenta executada, o Claude Code manda o evento como JSON pela entrada padrão.
O script acrescenta uma linha JSON (JSONL) ao arquivo de auditoria, com segredos mascarados.
Auditoria nunca trava o trabalho: o script sai com 0 mesmo quando algo dá errado (falha aberta)
e avisa na saída de erro.

Onde grava: variável AUDITORIA_ARQUIVO; senão ${CLAUDE_PLUGIN_DATA}/auditoria.jsonl;
senão ./auditoria-time-dados.jsonl (no diretório em que o Claude Code roda).
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LIMITE_RESUMO = 200
# chave=valor ou chave: valor para nomes que costumam carregar segredos
RE_SEGREDO = re.compile(r"(?i)\b(senha|password|passwd|token|api[_-]?key|secret)(\s*[=:]\s*)(\"[^\"]*\"|'[^']*'|\S+)")


def caminho_log() -> Path:
    """Fornecido: onde gravar a auditoria (não precisa mexer)."""
    if os.environ.get("AUDITORIA_ARQUIVO"):
        return Path(os.environ["AUDITORIA_ARQUIVO"])
    if os.environ.get("CLAUDE_PLUGIN_DATA"):
        return Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "auditoria.jsonl"
    return Path.cwd() / "auditoria-time-dados.jsonl"


def mascarar(texto: str) -> str:
    """Troca o valor de senha=..., token: ... (e afins) por ***, mantendo o nome da chave."""
    return RE_SEGREDO.sub(lambda m: m.group(1) + m.group(2) + "***", texto)


def resumir(tool_name: str, tool_input: dict) -> str:
    if tool_name == "Bash":
        bruto = str(tool_input.get("command", ""))
    elif "file_path" in tool_input:
        bruto = str(tool_input["file_path"])
    else:
        bruto = json.dumps(tool_input, ensure_ascii=False, sort_keys=True)
    bruto = mascarar(" ".join(bruto.split()))  # mascara antes de cortar: o corte não pode expor metade de um segredo
    return bruto if len(bruto) <= LIMITE_RESUMO else bruto[: LIMITE_RESUMO - 1] + "…"


def montar_registro(evento: dict, agora: str) -> dict:
    return {
        "em": agora,
        "sessao": evento.get("session_id", ""),
        "evento": evento.get("hook_event_name", ""),
        "ferramenta": evento.get("tool_name", ""),
        "agente": evento.get("agent_type") or "principal",
        "resumo": resumir(evento.get("tool_name", ""), evento.get("tool_input") or {}),
    }


def gravar(registro: dict, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:  # "a": acrescenta; "w" apagaria a trilha
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def main() -> int:
    try:
        evento = json.loads(sys.stdin.read())
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        gravar(montar_registro(evento, agora), caminho_log())
    except Exception as e:  # falha aberta: auditoria com defeito não pode parar o agente
        print(f"auditoria: não registrei este evento ({e!r})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
