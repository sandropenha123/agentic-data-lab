"""Hook PostToolUse do plugin time-dados: registro de auditoria.

Depois de cada ferramenta executada, o Claude Code manda o evento como JSON pela entrada padrão.
O script acrescenta UMA linha JSON (formato JSONL) ao arquivo de auditoria, com segredos mascarados.
Auditoria nunca trava o trabalho: main() devolve 0 mesmo quando algo dá errado (falha aberta).

Implemente as funções marcadas com NotImplementedError. Teste:
    uv run aula-4-4/simular_hook.py
    uv run pytest aula-4-4 -k auditoria
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LIMITE_RESUMO = 200
# chave=valor ou chave: valor para nomes que costumam carregar segredos (grupos: nome, separador, valor)
RE_SEGREDO = re.compile(r"(?i)\b(senha|password|passwd|token|api[_-]?key|secret)(\s*[=:]\s*)(\"[^\"]*\"|'[^']*'|\S+)")


def caminho_log() -> Path:
    """Fornecida: onde gravar. AUDITORIA_ARQUIVO; senão ${CLAUDE_PLUGIN_DATA}/auditoria.jsonl; senão ./auditoria-time-dados.jsonl."""
    if os.environ.get("AUDITORIA_ARQUIVO"):
        return Path(os.environ["AUDITORIA_ARQUIVO"])
    if os.environ.get("CLAUDE_PLUGIN_DATA"):
        return Path(os.environ["CLAUDE_PLUGIN_DATA"]) / "auditoria.jsonl"
    return Path.cwd() / "auditoria-time-dados.jsonl"


def mascarar(texto: str) -> str:
    """Troca o VALOR de senha=..., password: ..., token=... (e afins, veja RE_SEGREDO) por ***.

    O nome e o separador ficam: mascarar("psql --password=abc123") == "psql --password=***".
    """
    raise NotImplementedError("Implemente mascarar()")


def resumir(tool_name: str, tool_input: dict) -> str:
    """Uma linha curta que diz o que a ferramenta fez.

    - Bash: o comando; ferramentas com "file_path": o caminho; outras: json.dumps(tool_input, sort_keys=True).
    - Junte espaços em branco repetidos (" ".join(texto.split())).
    - Mascare ANTES de cortar (o corte não pode deixar metade de um segredo à mostra).
    - Se passar de LIMITE_RESUMO caracteres, corte para LIMITE_RESUMO - 1 e acrescente "…".
    """
    raise NotImplementedError("Implemente resumir()")


def montar_registro(evento: dict, agora: str) -> dict:
    """O registro de auditoria, com exatamente estas chaves:

    em (agora), sessao (session_id), evento (hook_event_name), ferramenta (tool_name),
    agente (agent_type, ou "principal" se ausente) e resumo (resumir(...)). Campos ausentes viram "".
    """
    raise NotImplementedError("Implemente montar_registro()")


def gravar(registro: dict, caminho: Path) -> None:
    """Acrescenta o registro como uma linha JSON (ensure_ascii=False) ao fim do arquivo.

    Crie a pasta se não existir. Duas chamadas = duas linhas: nunca sobrescreva a trilha.
    """
    raise NotImplementedError("Implemente gravar()")


def main() -> int:
    """Lê o evento do stdin, monta o registro (agora em UTC, ISO 8601) e grava em caminho_log().

    Qualquer erro: escreva o motivo no stderr e devolva 0 mesmo assim (falha aberta).
    """
    raise NotImplementedError("Implemente main()")


if __name__ == "__main__":
    for fluxo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
