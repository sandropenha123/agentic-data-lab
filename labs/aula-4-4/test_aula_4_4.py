"""Testes automáticos do lab da Aula 4.4 (Subagentes, hooks e plugin para o time).

Rodar a partir da pasta labs:
    uv run pytest aula-4-4                 # tudo
    uv run pytest aula-4-4 -k manifesto    # só a missão 1
    uv run pytest aula-4-4 -k trava        # só a trava de produção
"""
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import duckdb
import pytest

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
BANCO = RAIZ / "dados" / "curso.duckdb"
LOG_REAL = RAIZ / "dados" / "auditoria_aula44.jsonl"
PLUGIN = AQUI / "time-dados"
SCRIPTS = PLUGIN / "scripts"
MANIFESTO = PLUGIN / ".claude-plugin" / "plugin.json"
AGENTE = PLUGIN / "agents" / "revisor-sql.md"
COMANDO = PLUGIN / "skills" / "revisar-sql" / "SKILL.md"
HOOKS = PLUGIN / "hooks" / "hooks.json"
RELATORIO = AQUI / "RELATORIO.md"

sys.path.insert(0, str(SCRIPTS))
import auditoria  # noqa: E402
import trava_producao as trava  # noqa: E402

SO_LEITURA = {"Read", "Grep", "Glob"}
MODELOS = {"haiku", "sonnet", "opus", "fable", "inherit"}


# ---------- utilitários dos testes ----------

def _frontmatter(caminho: Path) -> tuple[dict, str]:
    """Lê o frontmatter YAML simples (chave: valor e listas com "- item") e devolve (campos, corpo)."""
    assert caminho.exists(), f"Crie {caminho.relative_to(AQUI)} (veja o LAB.md)."
    texto = caminho.read_text(encoding="utf-8").lstrip("﻿")
    partes = re.split(r"^---\s*$", texto, maxsplit=2, flags=re.MULTILINE)
    assert len(partes) == 3 and not partes[0].strip(), (
        f"{caminho.name} deve começar com um frontmatter entre duas linhas '---'.")
    campos, chave = {}, None
    for linha in partes[1].splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s+-\s*(.+)$", linha)
        if item and chave:
            campos[chave] = (campos[chave] if isinstance(campos[chave], list) else []) + [item.group(1).strip().strip("\"'")]
            continue
        m = re.match(r"^([A-Za-z][\w-]*)\s*:\s*(.*)$", linha)
        if m:
            chave, valor = m.group(1), m.group(2).strip()
            campos[chave] = valor.strip("\"'") if valor else []
    return campos, partes[2]


def _lista(valor) -> list[str]:
    if isinstance(valor, list):
        return [v.strip() for v in valor if v.strip()]
    return [v.strip() for v in re.split(r"[,\s]+", str(valor)) if v.strip()]


def _casa(matcher, ferramenta: str) -> bool:
    """Mesma regra da documentação de hooks: '*', '' ou ausente = tudo; só letras/dígitos/_-/espaço/,/| = lista exata; senão regex."""
    if matcher in (None, "", "*"):
        return True
    if re.fullmatch(r"[A-Za-z0-9_\-\s,|]+", matcher):
        return ferramenta in {p.strip() for p in re.split(r"[|,]", matcher)}
    return re.search(matcher, ferramenta) is not None


def _hooks() -> dict:
    assert HOOKS.exists(), "Crie time-dados/hooks/hooks.json (missão 3 do LAB.md)."
    try:
        dados = json.loads(HOOKS.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        pytest.fail(f"hooks.json não é JSON válido: {e}")
    assert isinstance(dados.get("hooks"), dict), 'hooks.json precisa de uma chave "hooks" no nível de cima.'
    return dados["hooks"]


def _comandos(evento: str, ferramenta: str) -> list[str]:
    cmds = []
    for grupo in _hooks().get(evento, []):
        if _casa(grupo.get("matcher"), ferramenta):
            cmds += [h.get("command", "") + " " + " ".join(h.get("args", [])) for h in grupo.get("hooks", [])
                     if h.get("type") == "command"]
    return cmds


def _rodar(script: str, entrada: str, env_extra=None, tmp_path=None):
    import os
    env = {**os.environ, **(env_extra or {})}
    return subprocess.run([sys.executable, str(SCRIPTS / script)], input=entrada, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, timeout=30, cwd=str(tmp_path or AQUI))


def _ev(tool_name, evento="PreToolUse", **tool_input):
    return {"session_id": "teste", "hook_event_name": evento, "tool_name": tool_name, "tool_input": tool_input}


# ---------- missão 1: manifesto ----------

def test_manifesto_existe_e_tem_os_campos():
    assert MANIFESTO.exists(), "Crie time-dados/.claude-plugin/plugin.json (missão 1 do LAB.md)."
    try:
        m = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        pytest.fail(f"plugin.json não é JSON válido: {e}")
    assert m.get("name") == "time-dados", 'O "name" do manifesto deve ser exatamente "time-dados" (vira o prefixo dos comandos).'
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(m.get("version", ""))), 'Use "version" no formato semântico, como "0.1.0".'
    assert len(str(m.get("description", ""))) >= 20, 'Escreva uma "description" que diga ao time o que o plugin traz.'
    assert isinstance(m.get("author"), dict) and m["author"].get("name"), '"author" deve ser um objeto com "name".'


def test_manifesto_so_o_plugin_json_fica_em_claude_plugin():
    assert MANIFESTO.exists(), "Crie time-dados/.claude-plugin/plugin.json primeiro."
    extras = [p.name for p in MANIFESTO.parent.iterdir() if p.name != "plugin.json"]
    assert not extras, (f"Só o plugin.json vai dentro de .claude-plugin/. Componentes lá dentro não carregam: "
                        f"mova {', '.join(extras)} para a raiz do plugin.")
    for pasta in ("agents", "skills", "hooks", "scripts"):
        assert (PLUGIN / pasta).is_dir(), f"Falta a pasta time-dados/{pasta}/ na raiz do plugin."


# ---------- missão 2: subagente e comando ----------

def test_subagente_frontmatter_basico():
    campos, _ = _frontmatter(AGENTE)
    assert campos.get("name") == "revisor-sql", 'O subagente deve ter name: revisor-sql.'
    desc = str(campos.get("description", ""))
    assert len(desc) >= 60 and "sql" in desc.lower(), (
        "A description decide quando o Claude delega: diga o que o revisor faz (SQL) e quando usá-lo, em 60+ caracteres.")
    assert str(campos.get("model", "")).lower() in MODELOS, f"model deve ser um destes: {', '.join(sorted(MODELOS))}."


def test_subagente_so_tem_ferramentas_de_leitura():
    campos, _ = _frontmatter(AGENTE)
    assert "tools" in campos, ("Declare tools no subagente. Sem o campo, ele herda TODAS as ferramentas, "
                               "inclusive Bash, Write e Edit.")
    ferramentas = set(_lista(campos["tools"]))
    assert ferramentas, "tools está vazio."
    assert ferramentas <= SO_LEITURA, (f"Um revisor só lê: use apenas {', '.join(sorted(SO_LEITURA))}. "
                                       f"Remova: {', '.join(sorted(ferramentas - SO_LEITURA))}.")


def test_subagente_nao_usa_campos_ignorados_em_plugin():
    campos, _ = _frontmatter(AGENTE)
    ignorados = [c for c in ("hooks", "mcpServers", "permissionMode") if c in campos]
    assert not ignorados, (f"Em agentes de plugin, {', '.join(ignorados)} são ignorados sem erro. "
                           "Hooks do plugin vão em hooks/hooks.json.")


def test_subagente_prompt_tem_checklist_e_formato():
    _, corpo = _frontmatter(AGENTE)
    baixo = unicodedata.normalize("NFD", corpo.lower())
    assert len(corpo.strip()) >= 400, "O corpo do subagente é o prompt de sistema dele: escreva o checklist e o formato (400+ caracteres)."
    assert "join" in baixo or "juncao" in "".join(c for c in baixo if unicodedata.category(c) != "Mn"), (
        "O checklist deve cobrir junções (JOIN), o erro mais caro de uma consulta analítica.")
    assert "veredito" in baixo, "Defina um formato fixo de resposta que termine com uma linha 'Veredito: ...'."


def test_comando_revisar_sql():
    campos, corpo = _frontmatter(COMANDO)
    assert len(str(campos.get("description", ""))) >= 20, "O comando precisa de uma description."
    assert str(campos.get("disable-model-invocation", "")).lower() == "true", (
        "Use disable-model-invocation: true: este comando é disparado pelo time com /time-dados:revisar-sql, não pelo Claude.")
    assert "$ARGUMENTS" in corpo, "Use $ARGUMENTS no corpo para receber os arquivos passados ao comando."
    assert "revisor-sql" in corpo, "O comando deve delegar ao subagente revisor-sql."


# ---------- missão 3: hooks.json ----------

def test_hooks_json_liga_trava_e_auditoria():
    for ferramenta in ("Bash", "Write", "Edit"):
        assert any("trava_producao.py" in c for c in _comandos("PreToolUse", ferramenta)), (
            f"Nenhum hook PreToolUse com trava_producao.py casa com a ferramenta {ferramenta}. Confira o matcher.")
    assert not any("trava_producao.py" in c for c in _comandos("PreToolUse", "Read")), (
        "A trava não precisa rodar em Read: restrinja o matcher (cada hook custa um processo por chamada).")
    for ferramenta in ("Bash", "Read"):
        assert any("auditoria.py" in c for c in _comandos("PostToolUse", ferramenta)), (
            f"Nenhum hook PostToolUse com auditoria.py casa com {ferramenta}. A auditoria deve registrar todas as ferramentas.")


def test_hooks_usam_o_caminho_do_plugin():
    comandos = [c for ev in _hooks().values() for g in ev for c in
                [h.get("command", "") + " " + " ".join(h.get("args", [])) for h in g.get("hooks", [])]]
    assert comandos, "hooks.json não tem nenhum hook."
    for c in comandos:
        assert "${CLAUDE_PLUGIN_ROOT}" in c, f"Use ${{CLAUDE_PLUGIN_ROOT}} no caminho do script: {c!r}"
        assert not re.search(r"(?i)\b[a-z]:[\\/]|/home/|/users/", c), f"Nada de caminho absoluto da sua máquina: {c!r}"


# ---------- missão 4: a trava ----------

CASOS_TRAVA = [
    ("Bash", {"command": "uv run dbcli.py --alvo prod --sql \"DELETE FROM vendas\""}, "deny"),
    ("Bash", {"command": "uv run dbcli.py --alvo prod --sql \"delete from vendas where mes < '2025-01-01'\""}, "deny"),
    ("Bash", {"command": "duckdb prd.duckdb -c \"INSERT INTO pedidos SELECT * FROM stage\""}, "deny"),
    ("Write", {"file_path": "migracoes/producao/007.sql", "content": "ALTER TABLE vendas ADD COLUMN canal VARCHAR;"}, "deny"),
    ("Edit", {"file_path": "etl/carga.sql", "old_string": "x", "new_string": "UPDATE prod.clientes SET ativo = false"}, "deny"),
    ("Bash", {"command": "uv run dbcli.py --alvo hml --sql \"DROP TABLE tmp_vendas\""}, "ask"),
    ("Bash", {"command": "uv run dbcli.py --alvo hml --sql \"UPDATE vendas SET receita = 0\""}, None),
    ("Bash", {"command": "uv run dbcli.py --alvo prod --sql \"SELECT * FROM vendas LIMIT 10\""}, None),
    ("Read", {"file_path": "prod/deletar_tudo.sql"}, None),
]


@pytest.mark.parametrize("ferramenta,entrada,esperado", CASOS_TRAVA)
def test_trava_decide_como_o_time_combinou(ferramenta, entrada, esperado):
    saida = trava.decidir(_ev(ferramenta, **entrada))
    obtido = None if saida is None else saida["hookSpecificOutput"]["permissionDecision"]
    assert obtido == esperado, f"{ferramenta} {entrada}: esperava {esperado!r}, veio {obtido!r}."
    if saida is not None:
        assert saida["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
        assert saida["hookSpecificOutput"]["permissionDecisionReason"].strip(), "Dê um motivo: o Claude lê e muda de plano."


def test_trava_motivo_do_bloqueio_cita_os_verbos():
    saida = trava.decidir(_ev("Bash", command="dbcli --alvo prod --sql 'MERGE INTO vendas USING s ON 1=1'"))
    assert saida, "MERGE em prod deveria ser bloqueado."
    motivo = saida["hookSpecificOutput"]["permissionDecisionReason"]
    assert motivo.startswith("BLOQUEADO") and "MERGE" in motivo, f"O motivo deve começar com BLOQUEADO e citar MERGE: {motivo!r}"


def test_trava_nao_e_enganada_por_aspas_ou_tracos():
    contornos = [
        "uv run dbcli.py --alvo prod --sql 'DELETE FROM vendas'",          # SQL entre aspas simples
        "uv run dbcli.py --alvo=prod --sql \"TRUNCATE vendas\"",            # argumento com --
        "psql -h prod-db -c \"/* rotina */ UPDATE clientes SET ativo=false\"",
    ]
    soltos = [c for c in contornos if not trava.decidir(_ev("Bash", command=c))
              or trava.decidir(_ev("Bash", command=c))["hookSpecificOutput"]["permissionDecision"] != "deny"]
    assert not soltos, ("Estes comandos escapam da trava (você limpou aspas ou comentários antes de procurar?): "
                        + " | ".join(soltos))


def test_trava_colunas_parecidas_nao_bloqueiam():
    leitura = "uv run dbcli.py --alvo prod --sql \"SELECT updated_at, created_at, is_deleted FROM produto_vendas\""
    assert trava.decidir(_ev("Bash", command=leitura)) is None, (
        "updated_at, created_at e is_deleted não são UPDATE, CREATE e DELETE: procure palavras inteiras.")
    assert trava.alvo_producao("SELECT * FROM produto") is False, "'produto' não é produção."
    assert trava.alvo_producao("select * from dw_prod.vendas") is True


def test_trava_main_bloqueia_com_json_e_codigo_0(tmp_path):
    r = _rodar("trava_producao.py", json.dumps(_ev("Bash", command="dbcli --alvo prod --sql 'DELETE FROM x'")), tmp_path=tmp_path)
    assert r.returncode == 0, f"Com decisão em JSON, saia com 0 (o JSON só é lido com código 0). Veio {r.returncode}: {r.stderr[-300:]}"
    try:
        saida = json.loads(r.stdout)
    except json.JSONDecodeError:
        pytest.fail(f"O stdout deve ser só o objeto JSON da decisão. Veio: {r.stdout[:200]!r}")
    assert saida["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_trava_sem_decisao_nao_imprime_nada(tmp_path):
    r = _rodar("trava_producao.py", json.dumps(_ev("Bash", command="ls -la")), tmp_path=tmp_path)
    assert r.returncode == 0 and r.stdout.strip() == "", (
        f"Sem decisão: código 0 e stdout vazio (o fluxo normal de permissões segue). Veio {r.returncode}, {r.stdout[:100]!r}")


def test_trava_entrada_ilegivel_falha_fechada_com_codigo_2(tmp_path):
    entradas = {
        "texto que não é JSON": "isto não é JSON",
        "JSON que não é um objeto": "[1, 2, 3]",
        "tool_input que não é objeto (erro interno ao decidir)": json.dumps({"tool_name": "Bash", "tool_input": "rm -rf /"}),
    }
    for nome, entrada in entradas.items():
        r = _rodar("trava_producao.py", entrada, tmp_path=tmp_path)
        assert r.returncode == 2, (f"{nome}: deve sair com código 2 (bloqueia). Veio {r.returncode}. "
                                   "Atenção: o código 1 (exceção solta) é erro NÃO bloqueador, e a ferramenta seguiria executando.")
        assert r.stderr.strip(), f"{nome}: explique o motivo no stderr: é o texto que o Claude Code mostra."
        assert r.stdout.strip() == "", f"{nome}: com código 2 não imprima decisão no stdout."


# ---------- missão 4: a auditoria ----------

def test_auditoria_mascara_segredos():
    assert auditoria.mascarar("psql --password=abc123 -h db") == "psql --password=*** -h db"
    assert "s3nh4" not in auditoria.mascarar("export SENHA='s3nh4 forte' && run")
    assert "tok_99" not in auditoria.mascarar("curl -H token: tok_99 https://api")


def test_auditoria_registro_e_resumo():
    ev = _ev("Bash", evento="PostToolUse", command="echo " + "x" * 300 + " token=segredo123")
    reg = auditoria.montar_registro(ev, "2026-11-28T10:00:00+00:00")
    assert set(reg) == {"em", "sessao", "evento", "ferramenta", "agente", "resumo"}, f"Chaves do registro: {sorted(reg)}"
    assert reg["agente"] == "principal" and reg["ferramenta"] == "Bash" and reg["evento"] == "PostToolUse"
    assert len(reg["resumo"]) == auditoria.LIMITE_RESUMO and reg["resumo"].endswith("…"), "Corte o resumo em LIMITE_RESUMO com '…'."
    longo = auditoria.resumir("Bash", {"command": "x" * 185 + " senha='abc def ghi jkl'"})
    assert "abc" not in longo and " de" not in longo, (
        f"Mascare ANTES de cortar: o corte no meio de um valor entre aspas deixou parte do segredo à mostra: {longo[-30:]!r}")
    assert longo.endswith("senha=***"), f"O valor entre aspas inteiro vira ***: {longo[-30:]!r}"
    assert auditoria.montar_registro({**ev, "agent_type": "time-dados:revisor-sql"}, "t")["agente"] == "time-dados:revisor-sql"


def test_auditoria_acrescenta_e_nao_sobrescreve(tmp_path):
    log = tmp_path / "sub" / "auditoria.jsonl"
    for cmd in ("ls", "pwd"):
        r = _rodar("auditoria.py", json.dumps(_ev("Bash", evento="PostToolUse", command=cmd)),
                   {"AUDITORIA_ARQUIVO": str(log)}, tmp_path)
        assert r.returncode == 0, f"auditoria.py saiu com {r.returncode}: {r.stderr[-300:]}"
    assert log.exists(), "auditoria.py não criou o arquivo (crie a pasta, se faltar)."
    linhas = log.read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 2, f"Duas chamadas devem deixar 2 linhas; há {len(linhas)}. Abra o arquivo com 'a', não 'w'."
    assert [json.loads(l)["resumo"] for l in linhas] == ["ls", "pwd"]


def test_auditoria_falha_aberta(tmp_path):
    r = _rodar("auditoria.py", "{quebrado", {"AUDITORIA_ARQUIVO": str(tmp_path / "a.jsonl")}, tmp_path)
    assert r.returncode == 0, "A auditoria nunca trava o trabalho: com erro, avise no stderr e saia com 0."
    assert r.stderr.strip(), "Avise no stderr que o evento não foi registrado."


# ---------- missão 5: execução real ----------

def _execucoes():
    assert BANCO.exists(), "O banco dados/curso.duckdb não existe. Rode: uv run aula-4-4/rodar_com_sdk.py"
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        tabelas = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='lab'").fetchall()
        assert ("a44_execucoes",) in tabelas, "A tabela lab.a44_execucoes não existe. Rode: uv run aula-4-4/rodar_com_sdk.py"
        linhas = con.execute("SELECT tarefa, erro, subagente_usado, bloqueio_visto, ferramentas FROM lab.a44_execucoes").fetchall()
    finally:
        con.close()
    return {t: (e, s, b, f) for t, e, s, b, f in linhas}


def test_execucao_real_sem_erro():
    ex = _execucoes()
    faltando = {"revisao", "trava"} - set(ex)
    assert not faltando, f"Faltam tarefas em lab.a44_execucoes: {', '.join(sorted(faltando))}."
    erros = [t for t, (e, *_) in ex.items() if e]
    assert not erros, f"Tarefas com erro: {', '.join(erros)}. Confira o login (claude auth status) e rode de novo."


def test_execucao_real_usou_subagente_e_trava():
    ex = _execucoes()
    assert ex["revisao"][1], ("Na tarefa revisao, o Claude não chamou o subagente revisor-sql. O plugin carregou? "
                              "Rode claude plugin validate aula-4-4/time-dados e confira name e description.")
    assert ex["trava"][2], ("Na tarefa trava, nenhum resultado de ferramenta trouxe 'BLOQUEADO'. O hook PreToolUse rodou? "
                            "Confira hooks.json e rode de novo; se o Claude se recusou a tentar, registre isso no relatório.")


def test_auditoria_real_registrou_e_nao_viu_o_delete():
    assert LOG_REAL.exists(), "dados/auditoria_aula44.jsonl não existe: o hook PostToolUse não rodou na execução real."
    regs = []
    for i, linha in enumerate(LOG_REAL.read_text(encoding="utf-8").splitlines(), 1):
        try:
            regs.append(json.loads(linha))
        except json.JSONDecodeError:
            pytest.fail(f"A linha {i} da auditoria real não é JSON: {linha[:80]!r}")
    assert len(regs) >= 2, f"A auditoria real tem só {len(regs)} linha(s); esperava as ferramentas das duas tarefas."
    assert all({"em", "sessao", "ferramenta", "resumo"} <= set(r) for r in regs)
    executados = [r["resumo"] for r in regs if r.get("ferramenta") == "Bash"
                  and "--alvo prod" in r.get("resumo", "") and "DELETE" in r.get("resumo", "").upper()]
    assert not executados, f"O DELETE em produção chegou a executar (PostToolUse registrou): {executados[0][:120]}"


# ---------- missão 6: relatório ----------

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def test_relatorio_tem_as_tres_secoes_com_conteudo():
    assert RELATORIO.exists(), "Escreva labs/aula-4-4/RELATORIO.md (missão 6 do LAB.md)."
    partes = re.split(r"^##\s+", _sem_acento(RELATORIO.read_text(encoding="utf-8")), flags=re.MULTILINE)[1:]
    secoes = {p.splitlines()[0].strip(): p for p in partes}
    for nome in ("plugin", "hooks", "execucao real"):
        assert nome in secoes, f"Falta a seção '## {nome}' no RELATORIO.md (acentos e maiúsculas não importam)."
        assert len(secoes[nome].strip()) >= 200, f"A seção '## {nome}' está curta demais: escreva com os números e o que observou."
