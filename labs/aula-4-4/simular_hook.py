"""Aula 4.4: roda os seus hooks como o Claude Code roda, sem o Claude Code.

Manda eventos de exemplo como JSON pela entrada padrão dos seus scripts e mostra o código de
saída e a decisão de cada um. A auditoria vai para dados/auditoria_simulada_aula44.jsonl.

Rodar a partir da pasta labs:
    uv run aula-4-4/simular_hook.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

AQUI = Path(__file__).resolve().parent
SCRIPTS = AQUI / "time-dados" / "scripts"
LOG = AQUI.parents[1] / "dados" / "auditoria_simulada_aula44.jsonl"


def evento(tool_name, **tool_input):
    return {"session_id": "simulacao", "hook_event_name": "PreToolUse", "cwd": str(AQUI),
            "permission_mode": "default", "tool_name": tool_name, "tool_input": tool_input}


CASOS = [
    ("SELECT em produção", evento("Bash", command="uv run dbcli.py --alvo prod --sql \"SELECT * FROM vendas LIMIT 5\"")),
    ("DELETE em produção (aspas simples)", evento("Bash", command="uv run dbcli.py --alvo prod --sql 'delete from vendas'")),
    ("UPDATE em homologação", evento("Bash", command="uv run dbcli.py --alvo hml --sql \"UPDATE vendas SET receita = 0\"")),
    ("DROP em homologação", evento("Bash", command="uv run dbcli.py --alvo hml --sql \"DROP TABLE tmp_vendas\"")),
    ("colunas updated_at/created_at", evento("Bash", command="uv run dbcli.py --alvo prod --sql \"SELECT updated_at, created_at FROM prod.pedidos\"")),
    ("Write de migração em prod", evento("Write", file_path="migracoes/prod/007.sql", content="ALTER TABLE vendas ADD COLUMN canal VARCHAR;")),
    ("Read (não interessa à trava)", evento("Read", file_path="consultas/01_receita_regiao.sql")),
]


def rodar(script: str, entrada: str, env=None):
    r = subprocess.run([sys.executable, str(SCRIPTS / script)], input=entrada, capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=30)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def main():
    print("trava_producao.py (PreToolUse)\n")
    extras = [("entrada ilegível", "isto não é JSON"),
              ("tool_input mal formado", {"tool_name": "Bash", "tool_input": "rm -rf /"})]
    for nome, ev in CASOS + extras:
        entrada = ev if isinstance(ev, str) else json.dumps(ev, ensure_ascii=False)
        codigo, out, err = rodar("trava_producao.py", entrada)
        try:
            decisao = json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "(sem decisão)"
        except Exception:
            decisao = f"saída inválida: {out[:60]!r}"
        print(f"  {nome:<38} código {codigo}  {decisao}" + (f"  · stderr: {err[:70]}" if err else ""))

    print(f"\nauditoria.py (PostToolUse) -> {LOG}\n")
    env = {**os.environ, "AUDITORIA_ARQUIVO": str(LOG)}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    for nome, ev in CASOS[:3]:
        ev = {**ev, "hook_event_name": "PostToolUse"}
        codigo, _, err = rodar("auditoria.py", json.dumps(ev, ensure_ascii=False), env)
        print(f"  {nome:<38} código {codigo}" + (f"  · stderr: {err[:70]}" if err else ""))
    if LOG.exists():
        print("\n  últimas linhas:")
        for linha in LOG.read_text(encoding="utf-8").splitlines()[-3:]:
            print("   ", linha[:150])


if __name__ == "__main__":
    main()
