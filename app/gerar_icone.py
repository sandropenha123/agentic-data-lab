"""Gera app/icone.ico a partir de app/icone.svg, renderizando com o Edge (ou Chrome) sem janela.

Uso (só quando a marca mudar): python app/gerar_icone.py
"""
import os, shutil, struct, subprocess, tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SVG = (AQUI / "icone.svg").read_text(encoding="utf-8")


def navegador():
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        for rel in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
            if base and (Path(base) / rel).exists():
                return str(Path(base) / rel)
    return shutil.which("msedge") or shutil.which("chrome")


def png(tamanho, pasta):
    html = pasta / f"i{tamanho}.html"
    html.write_text(f'<html><body style="margin:0;background:transparent">'
                    f'<div style="width:{tamanho}px;height:{tamanho}px">{SVG.replace("<svg ", f"<svg width={tamanho} height={tamanho} ")}</div></body></html>',
                    encoding="utf-8")
    saida = pasta / f"i{tamanho}.png"
    subprocess.run([navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                    f"--window-size={tamanho},{tamanho}", f"--screenshot={saida}", html.as_uri()],
                   check=True, capture_output=True, timeout=60)
    return saida.read_bytes()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        imgs = [(t, png(t, Path(tmp))) for t in (256, 64, 48, 32, 16)]
    cab = struct.pack("<HHH", 0, 1, len(imgs))
    dirs, dados, desloc = b"", b"", 6 + 16 * len(imgs)
    for t, b in imgs:
        dirs += struct.pack("<BBBBHHII", t % 256, t % 256, 0, 0, 1, 32, len(b), desloc)
        dados += b; desloc += len(b)
    (AQUI / "icone-adl.ico").write_bytes(cab + dirs + dados)
    (AQUI / "icone.png").write_bytes(imgs[0][1])
    print("ok:", AQUI / "icone-adl.ico")


if __name__ == "__main__":
    main()
