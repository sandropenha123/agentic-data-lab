"""Abre o portal do Agentic Data Lab no navegador, servido pela sua máquina.

Assim o portal mostra o seu progresso (guardado no navegador) e as notas dos labs
que o Claude Code grava em meu-progresso/notas.json.

Uso, na pasta raiz do curso:
    uv run --no-project portal/abrir.py          (porta 8000)
    uv run --no-project portal/abrir.py 8123     (outra porta)

Para parar: Ctrl+C no terminal.
"""
import functools
import http.server
import sys
import threading
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
URL = f"http://localhost:{PORTA}/docs/"

if not (RAIZ / "docs" / "index.html").exists():
    sys.exit("Não achei docs/index.html. Rode antes: python portal/build.py")


class Handler(http.server.SimpleHTTPRequestHandler):
    PERMITIDOS = ("/docs/", "/meu-progresso/notas.json")

    def do_GET(self):
        caminho = self.path.split("?", 1)[0]
        if caminho in ("/", "/docs"):
            self.send_response(302); self.send_header("Location", "/docs/"); self.end_headers(); return
        if not caminho.startswith(self.PERMITIDOS) or ".." in caminho:
            self.send_error(404); return  # só o portal e as notas: nada de .env, dados ou código
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # notas novas aparecem ao recarregar
        super().end_headers()

    def log_message(self, *args):  # silencioso
        pass


servidor = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), functools.partial(Handler, directory=str(RAIZ)))
print(f"Portal em {URL}  (Ctrl+C para parar)")
threading.Timer(0.8, lambda: webbrowser.open(URL)).start()
try:
    servidor.serve_forever()
except KeyboardInterrupt:
    print("\nPortal encerrado.")
