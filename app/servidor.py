"""App local do Agentic Data Lab.

Abre o curso numa janela própria e liga o que o site estático não consegue fazer sozinho:
- professor no chat, pelo Claude Code/Agent SDK com a SUA assinatura (sem chave de API);
- progresso salvo em arquivo (meu-progresso/progresso.json), junto com as notas dos labs;
- estúdio de narração: grava a sua voz trecho a trecho em portal/conteudo/audio/.

Uso, na pasta raiz do curso (ou pelo atalho criado por app/criar_atalho.ps1):
    uv run --project labs app/servidor.py

Tudo fica no seu computador: o servidor só atende 127.0.0.1 e encerra sozinho
alguns minutos depois que a janela do curso é fechada.
"""
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
AUDIO = RAIZ / "portal" / "conteudo" / "audio"
PROG_DIR = RAIZ / "meu-progresso"
PROG = PROG_DIR / "progresso.json"
NOTAS = PROG_DIR / "notas.json"
LOG = PROG_DIR / "app.log"

PORTA = int(os.environ.get("ADL_PORTA", "8770"))
URL = f"http://127.0.0.1:{PORTA}/docs/"
ORIGENS = {f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}"}
ID_AULA = re.compile(r"^\d{1,2}(-\d{1,2})?$")
TRECHO = re.compile(r"^(\d{1,3})-(\d{1,3})$")
COLECOES = {"progresso", "entregas", "notas"}
OCIOSO_S = 10 * 60          # encerra 10 min depois do último sinal da janela
MAX_AUDIO = 15 * 1024 * 1024

_trava = threading.Lock()
_ultimo_sinal = time.time()


def log(msg):
    try:
        PROG_DIR.mkdir(exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


# ---------------- progresso ----------------

def _ler_json(p, padrao):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def ler_progresso():
    with _trava:
        base = _ler_json(PROG, {})
        notas = _ler_json(NOTAS, {})
    out = {c: dict(base.get(c) or {}) for c in COLECOES}
    out["notas"].update(notas.get("notas") or {})        # a correção do lab (skill "lab") manda
    out["entregas"].update(notas.get("entregas") or {})
    return out


def gravar_progresso(col, aid, doc):
    with _trava:
        base = _ler_json(PROG, {})
        base.setdefault(col, {})[aid] = doc
        PROG_DIR.mkdir(exist_ok=True)
        tmp = PROG.with_suffix(".tmp")
        tmp.write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(PROG)


# ---------------- professor ----------------

def _montar_prompt(mensagens):
    """O portal manda [contexto do curso, ...conversa]. O contexto vira o prompt de sistema."""
    if isinstance(mensagens, str):
        return "", mensagens
    msgs = [m for m in mensagens if isinstance(m, dict) and isinstance(m.get("content"), str)]
    sistema = msgs[0]["content"] if msgs and msgs[0].get("role") == "user" and len(msgs) > 1 else ""
    conversa = msgs[1:] if sistema else msgs
    if len(conversa) == 1:
        return sistema, conversa[0]["content"]
    linhas = [("Aluno: " if m.get("role") == "user" else "Professor: ") + m["content"] for m in conversa]
    return sistema, "Conversa até aqui:\n\n" + "\n\n".join(linhas) + "\n\nResponda à última mensagem do aluno."


async def professor(mensagens, escrever):
    from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, query
    try:
        from claude_agent_sdk.types import StreamEvent
    except ImportError:
        StreamEvent = None
    contexto, prompt = _montar_prompt(mensagens)
    # O prompt de sistema vira argumento de linha de comando, e o Windows limita o tamanho dela:
    # o contexto da aula (dezenas de milhares de caracteres) vai na mensagem, que segue pela entrada padrão.
    if contexto:
        prompt = f"<regras_e_contexto_do_curso>\n{contexto}\n</regras_e_contexto_do_curso>\n\n{prompt}"
    opcoes = ClaudeAgentOptions(
        model=os.environ.get("ADL_MODELO_PROFESSOR", "sonnet"), max_turns=1,
        system_prompt="Você é o professor do curso Agentic Data Lab. Siga as regras e use o contexto enviados no início da mensagem.",
        tools=[], setting_sources=[], strict_mcp_config=True,
        env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}, include_partial_messages=True,
    )
    enviou = False
    async for msg in query(prompt=prompt, options=opcoes):
        if StreamEvent is not None and isinstance(msg, StreamEvent):
            ev = msg.event or {}
            if ev.get("type") == "content_block_delta" and (ev.get("delta") or {}).get("type") == "text_delta":
                escrever(ev["delta"].get("text", "")); enviou = True
        elif isinstance(msg, AssistantMessage) and not enviou:
            escrever("".join(getattr(b, "text", "") for b in msg.content)); enviou = True
        elif isinstance(msg, ResultMessage) and getattr(msg, "is_error", False) and not enviou:
            escrever("Não consegui falar com o Claude agora. Confira o login com `claude auth status --text`.")


# ---------------- servidor ----------------

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"     # a resposta do professor sai em partes e fecha no fim
    server_version = "AgenticDataLab/1"

    def log_message(self, *args):
        pass

    # util
    def _json(self, obj, status=200):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _corpo(self, limite):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > limite:
            return None
        return self.rfile.read(n)

    def _api_ok(self):
        """Só a própria janela do curso fala com a API (protege contra sites de fora)."""
        origem = self.headers.get("Origin")
        if self.headers.get("X-ADL") != "1" or (origem and origem not in ORIGENS):
            self._json({"erro": "proibido"}, 403)
            return False
        return True

    def _arquivo(self, p, tipo):
        try:
            dados = p.read_bytes()
        except OSError:
            self.send_error(404); return
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    # rotas
    def do_GET(self):
        global _ultimo_sinal
        caminho = unquote(urlparse(self.path).path)
        if caminho in ("/", "/docs"):
            self.send_response(302); self.send_header("Location", "/docs/"); self.end_headers(); return
        if caminho == "/docs/":
            return self._arquivo(DOCS / "index.html", "text/html; charset=utf-8")
        m = re.match(r"^/docs/audio/([\d-]+)/(\d{1,3}-\d{1,3})\.webm$", caminho)
        if m and ID_AULA.match(m.group(1)):
            p = AUDIO / m.group(1) / (m.group(2) + ".webm")
            return self._arquivo(p if p.exists() else DOCS / "audio" / m.group(1) / (m.group(2) + ".webm"), "audio/webm")
        if not caminho.startswith("/api/"):
            self.send_error(404); return
        if not self._api_ok():
            return
        if caminho == "/api/estado":
            _ultimo_sinal = time.time()
            return self._json({"app": True, "versao": 1})
        if caminho == "/api/progresso":
            return self._json(ler_progresso())
        m = re.match(r"^/api/audio/([\d-]+)$", caminho)
        if m and ID_AULA.match(m.group(1)):
            pasta = AUDIO / m.group(1)
            arqs = {p.stem: int(p.stat().st_mtime) for p in pasta.glob("*.webm")} if pasta.is_dir() else {}
            return self._json({"arquivos": arqs})
        self._json({"erro": "rota desconhecida"}, 404)

    def do_PUT(self):
        caminho = unquote(urlparse(self.path).path)
        if not self._api_ok():
            return
        m = re.match(r"^/api/progresso/(\w+)/([\d-]+)$", caminho)
        if not (m and m.group(1) in COLECOES and ID_AULA.match(m.group(2))):
            return self._json({"erro": "caminho inválido"}, 400)
        corpo = self._corpo(256 * 1024)
        try:
            doc = json.loads(corpo or b"")
            assert isinstance(doc, dict)
        except (ValueError, AssertionError):
            return self._json({"erro": "JSON inválido"}, 400)
        gravar_progresso(m.group(1), m.group(2), doc)
        self._json({"ok": True})

    def do_DELETE(self):
        caminho = unquote(urlparse(self.path).path)
        if not self._api_ok():
            return
        m = re.match(r"^/api/audio/([\d-]+)/(\d{1,3}-\d{1,3})$", caminho)
        if not (m and ID_AULA.match(m.group(1))):
            return self._json({"erro": "caminho inválido"}, 400)
        p = AUDIO / m.group(1) / (m.group(2) + ".webm")
        if p.exists():
            p.unlink()
        self._json({"ok": True})

    def do_POST(self):
        caminho = unquote(urlparse(self.path).path)
        if not self._api_ok():
            return
        m = re.match(r"^/api/audio/([\d-]+)/(\d{1,3}-\d{1,3})$", caminho)
        if m and ID_AULA.match(m.group(1)):
            if not (self.headers.get("Content-Type") or "").startswith("audio/webm"):
                return self._json({"erro": "envie áudio webm"}, 415)
            dados = self._corpo(MAX_AUDIO)
            if not dados:
                return self._json({"erro": "áudio vazio ou grande demais"}, 400)
            pasta = AUDIO / m.group(1)
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / (m.group(2) + ".webm")).write_bytes(dados)
            return self._json({"ok": True, "mtime": int(time.time())})
        if caminho == "/api/professor":
            try:
                pedido = json.loads(self._corpo(2 * 1024 * 1024) or b"")
            except ValueError:
                return self._json({"erro": "JSON inválido"}, 400)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            def escrever(txt):
                if txt:
                    self.wfile.write(txt.encode("utf-8")); self.wfile.flush()
            try:
                asyncio.run(professor(pedido.get("mensagens") or "", escrever))
            except (BrokenPipeError, ConnectionResetError):
                pass                                    # o aluno interrompeu
            except Exception as e:                      # noqa: BLE001
                log(f"professor: {e!r}")
                try:
                    escrever(f"\n\n(Não consegui falar com o Claude: {type(e).__name__}. "
                             "Confira se o Claude Code está instalado e logado: claude auth status --text)")
                except OSError:
                    pass
            return
        self._json({"erro": "rota desconhecida"}, 404)


def abrir_janela():
    """Abre o curso numa janela própria (modo app do Edge ou do Chrome); senão, no navegador padrão."""
    cands = []
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if base:
            cands += [Path(base) / "Microsoft/Edge/Application/msedge.exe", Path(base) / "Google/Chrome/Application/chrome.exe"]
    for nome in ("msedge", "google-chrome", "chromium", "chrome"):
        achado = shutil.which(nome)
        if achado:
            cands.append(Path(achado))
    for exe in cands:
        if exe.exists():
            subprocess.Popen([str(exe), f"--app={URL}", "--window-size=1400,900"])
            return
    webbrowser.open(URL)


def ja_rodando():
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORTA}/api/estado", headers={"X-ADL": "1"})
        with urllib.request.urlopen(req, timeout=1.5) as r:
            return json.loads(r.read()).get("app") is True
    except Exception:                                    # noqa: BLE001
        return False


def vigia(servidor):
    while True:
        time.sleep(30)
        if time.time() - _ultimo_sinal > OCIOSO_S:
            log("janela fechada há um tempo: encerrando")
            servidor.shutdown()
            return


def main():
    if not (DOCS / "index.html").exists():
        sys.exit("Não achei docs/index.html. Rode antes: python portal/build.py")
    if ja_rodando():
        abrir_janela()
        return
    servidor = ThreadingHTTPServer(("127.0.0.1", PORTA), Handler)
    servidor.daemon_threads = True
    threading.Thread(target=vigia, args=(servidor,), daemon=True).start()
    log(f"app iniciado em {URL}")
    print(f"Agentic Data Lab em {URL} (Ctrl+C para encerrar)")
    if "--sem-janela" not in sys.argv:
        threading.Timer(0.6, abrir_janela).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
