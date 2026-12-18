"""Monta o portal publicável: embute curso.json e todas as aulas liberadas em dist/index.html.

Uso: python build.py
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
conteudo = BASE / "conteudo"
curso = json.loads((conteudo / "curso.json").read_text(encoding="utf-8"))

aulas = {}
for mod in curso["modulos"]:
    for aula in mod["aulas"]:
        arq = conteudo / f"aula-{aula['id']}.json"
        if aula.get("liberada"):
            if not arq.exists():
                raise SystemExit(f"Aula {aula['id']} está liberada, mas {arq.name} não existe")
            dados_aula = json.loads(arq.read_text(encoding="utf-8"))
            # Texto longo pode ficar num HTML à parte (mais fácil de escrever e revisar)
            texto = conteudo / f"aula-{aula['id']}.texto.html"
            if texto.exists():
                dados_aula["texto"] = texto.read_text(encoding="utf-8")
            # narração gravada no estúdio do app: conteudo/audio/<id>/<cena>-<trecho>.webm
            pasta_audio = conteudo / "audio" / aula["id"]
            if pasta_audio.is_dir():
                dados_aula["audio"] = {p.stem: f"audio/{aula['id']}/{p.name}?v={int(p.stat().st_mtime)}"
                                       for p in sorted(pasta_audio.glob("*.webm"))}
            aulas[aula["id"]] = dados_aula

dados = json.dumps({"curso": curso, "aulas": aulas}, ensure_ascii=False)
dados = dados.replace("</", "<\\/")  # não fechar o <script> por acidente

modelo = (BASE / "index.html").read_text(encoding="utf-8")
if modelo.count("__DADOS__") != 1:
    raise SystemExit("index.html precisa ter exatamente um marcador __DADOS__")

pagina = modelo.replace("__DADOS__", dados)
# dist/ é a cópia publicada no claude.ai; docs/ é a do GitHub Pages e do uso local (portal/abrir.py)
# copia as gravações para docs/audio (GitHub Pages e app); dist/ recebe os áudios na publicação do artefato
import shutil
destino_audio = BASE.parent / "docs" / "audio"
shutil.rmtree(destino_audio, ignore_errors=True)
if (conteudo / "audio").is_dir():
    shutil.copytree(conteudo / "audio", destino_audio, ignore=shutil.ignore_patterns("*.tmp"))

ICONE = '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2040%2040%22%3E%3Crect%20x%3D%221%22%20y%3D%221%22%20width%3D%2238%22%20height%3D%2238%22%20rx%3D%2210%22%20fill%3D%22%230b1222%22%20stroke%3D%22%233d7dff%22%20stroke-width%3D%221.5%22/%3E%3Cpath%20d%3D%22M15.5%2014.5c-1.2-1.4-3.3-1.9-5-1.1-1.8.8-2%203.1-.3%204.1l3.4%201.9c1.9%201.1%201.7%203.6-.4%204.4-1.8.7-3.8.1-5-1.3%22%20fill%3D%22none%22%20stroke%3D%22%23eaf0f8%22%20stroke-width%3D%222.4%22%20stroke-linecap%3D%22round%22/%3E%3Cpath%20d%3D%22M21%2031V13.4m0%200h4.6a4.3%204.3%200%201%201%200%208.6H21%22%20fill%3D%22none%22%20stroke%3D%22%233d7dff%22%20stroke-width%3D%222.4%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22/%3E%3Ccircle%20cx%3D%2231.5%22%20cy%3D%2229.5%22%20r%3D%222.2%22%20fill%3D%22%233d7dff%22/%3E%3C/svg%3E">\n'
CABECA = '<!DOCTYPE html>\n<html lang="pt-BR">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n' + ICONE
for saida in (BASE / "dist" / "index.html", BASE.parent / "docs" / "index.html"):
    saida.parent.mkdir(exist_ok=True)
    # docs/ é servido fora do claude.ai (GitHub Pages e uso local): precisa declarar UTF-8 e o viewport
    saida.write_text(pagina if saida.parent.name == "dist" else CABECA + pagina, encoding="utf-8")
    print(f"ok: {saida} ({saida.stat().st_size // 1024} KB, aulas embutidas: {', '.join(aulas) or 'nenhuma'})")
