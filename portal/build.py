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

import urllib.parse
ICONE = '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,' + urllib.parse.quote((BASE.parent / "app" / "icone.svg").read_text(encoding="utf-8").strip()) + '">\n'
CABECA = '<!DOCTYPE html>\n<html lang="pt-BR">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n' + ICONE
for saida in (BASE / "dist" / "index.html", BASE.parent / "docs" / "index.html"):
    saida.parent.mkdir(exist_ok=True)
    # docs/ é servido fora do claude.ai (GitHub Pages e uso local): precisa declarar UTF-8 e o viewport
    saida.write_text(pagina if saida.parent.name == "dist" else CABECA + pagina, encoding="utf-8")
    print(f"ok: {saida} ({saida.stat().st_size // 1024} KB, aulas embutidas: {', '.join(aulas) or 'nenhuma'})")
