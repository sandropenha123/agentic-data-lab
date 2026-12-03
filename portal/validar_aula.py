"""Valida uma aula do Agentic Data Lab contra o padrão do COMO-CRIAR-AULA.md.

Uso (na pasta portal):  python validar_aula.py 1-2 [1-3 ...]
Saída: linhas ERRO / AVISO / OK. Código de saída 1 se houver algum ERRO.
"""
import json
import re
import sys
from html import unescape
from pathlib import Path

BASE = Path(__file__).parent
CONTEUDO = BASE / "conteudo"
LABS = BASE.parent / "labs"

TIPOS = {"texto", "caixa", "circulo", "elipse", "linha", "seta", "icone", "marca", "lista", "barras"}
ICONES = {"pessoa", "notebook", "banco", "nuvem", "cadeado", "alerta", "documento", "robo", "chave", "terminal",
          "relogio", "lupa", "predio", "casa", "balao", "grafico", "check", "xis"}
CORES = {None, "tinta", "azul", "verde", "vermelho", "laranja", "cinza"}
OBRIG = {"texto": ["x", "y", "txt"], "caixa": ["x", "y", "w", "h"], "circulo": ["x", "y", "d"], "elipse": ["x", "y", "w", "h"],
         "linha": ["de", "para"], "seta": ["de", "para"], "icone": ["nome", "x", "y"], "marca": ["x", "y", "w", "h"],
         "lista": ["x", "y", "itens"], "barras": ["x", "y", "w", "h", "valores"]}


def largura(txt, tam):
    """Estimativa da largura do texto na fonte manuscrita do quadro."""
    return max(len(l) for l in str(txt).split("\n")) * tam * 0.5


def validar(aid):
    erros, avisos = [], []
    E, A = erros.append, avisos.append
    arq = CONTEUDO / f"aula-{aid}.json"
    if not arq.exists():
        return [f"{arq.name} não existe"], []
    try:
        a = json.loads(arq.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{arq.name} não é JSON válido: {e}"], []

    # ---- metadados ----
    if a.get("id") != aid: E(f"id = {a.get('id')!r}, esperado {aid!r}")
    if a.get("modulo") != aid.split("-")[0]: E(f"modulo = {a.get('modulo')!r}, esperado {aid.split('-')[0]!r}")
    for k in ("titulo", "horas", "objetivos", "video", "quiz", "lab", "leituras"):
        if k not in a: E(f"falta a chave {k!r}")
    if "texto" in a: A("a chave 'texto' no JSON é ignorada quando existe aula-<id>.texto.html; remova-a")
    if not 3 <= len(a.get("objetivos", [])) <= 6: A(f"objetivos: {len(a.get('objetivos', []))} (esperado 3 a 6)")

    # ---- texto ----
    th = CONTEUDO / f"aula-{aid}.texto.html"
    ids = set()
    if not th.exists():
        E(f"{th.name} não existe")
    else:
        html = th.read_text(encoding="utf-8")
        ids = set(re.findall(r'id="(s-[a-z0-9-]+)"', html))
        palavras = len(unescape(re.sub(r"<[^>]+>", " ", html)).split())
        if palavras < 5000: E(f"texto com {palavras} palavras (mínimo 5.000; meta 7.000 a 9.000)")
        elif palavras < 6500: A(f"texto com {palavras} palavras (meta 7.000 a 9.000)")
        for obrig in ("s-exercicios", "s-resumo"):
            if obrig not in ids: E(f"falta a seção id={obrig!r}")
        if html.count("<details") < 5: A(f"só {html.count('<details')} exercícios com <details> (esperado 5 ou 6)")
        links = set(re.findall(r'href="#(s-[a-z0-9-]+)"', html))
        if links - ids: E(f"sumário aponta para ids inexistentes: {sorted(links - ids)}")
        if 'class="toc"' not in html: A("sem sumário (div class=\"toc\")")
        if "—" in html: A(f"o texto tem {html.count('—')} travessões (—); prefira vírgula, dois-pontos ou parênteses")
        n_h2 = len(re.findall(r"<h2 ", html))
        if n_h2 < 10: A(f"só {n_h2} seções <h2> (esperado 12 a 17)")

    # ---- vídeo ----
    cenas = a.get("video", {}).get("cenas", [])
    beats = [b for c in cenas for b in c.get("beats", [])]
    falas = " ".join(b.get("fala", "") for b in beats)
    nw = len(falas.split())
    if not 14 <= len(cenas) <= 18: A(f"{len(cenas)} cenas (esperado 14 a 18)")
    if len(beats) < 60: E(f"{len(beats)} beats (mínimo 60; meta 65 a 80)")
    elif not 65 <= len(beats) <= 80: A(f"{len(beats)} beats (meta 65 a 80)")
    if nw < 1700: E(f"{nw} palavras narradas (mínimo 1.700; meta 1.900 a 2.400)")
    elif not 1900 <= nw <= 2400: A(f"{nw} palavras narradas (meta 1.900 a 2.400)")
    for ci, c in enumerate(cenas, 1):
        if not c.get("titulo"): E(f"cena {ci} sem título")
        for bi, b in enumerate(c.get("beats", []), 1):
            onde = f"cena {ci} beat {bi}"
            if not b.get("fala"): E(f"{onde}: fala vazia")
            elif len(b["fala"]) > 420: A(f"{onde}: fala com {len(b['fala'])} caracteres (máx. ~400)")
            for d in b.get("desenhar", []):
                t = d.get("t")
                if t not in TIPOS: E(f"{onde}: tipo {t!r} inválido"); continue
                falta = [k for k in OBRIG[t] if k not in d]
                if falta: E(f"{onde}: {t} sem {falta}")
                if d.get("cor") not in CORES: E(f"{onde}: cor {d.get('cor')!r} inválida")
                if t == "icone" and d.get("nome") not in ICONES: E(f"{onde}: ícone {d.get('nome')!r} não existe")
                pts = []
                if "x" in d and "y" in d:
                    x, y = d["x"], d["y"]
                    pts.append((x, y))
                    # elipse e círculo são desenhados a partir do CENTRO; caixa e marca, do canto
                    if t == "elipse" and "w" in d and "h" in d:
                        pts += [(x - d["w"] / 2, y - d["h"] / 2), (x + d["w"] / 2, y + d["h"] / 2)]
                    elif t == "circulo" and "d" in d:
                        pts += [(x - d["d"] / 2, y - d["d"] / 2), (x + d["d"] / 2, y + d["d"] / 2)]
                    elif "w" in d and "h" in d: pts.append((x + d["w"], y + d["h"]))
                    if t == "texto":
                        w = largura(d.get("txt", ""), d.get("tam", 34))
                        anc = d.get("anc")
                        x0 = x - w / 2 if anc == "meio" else x - w if anc == "fim" else x
                        pts += [(x0, y), (x0 + w, y)]
                    if t == "lista":
                        tam = d.get("tam", 34)
                        itens = d.get("itens", [])
                        pts.append((x + 24 + max([largura(i, tam) for i in itens] or [0]), y + (len(itens) - 1) * tam * 1.5))
                    if t == "barras": pts.append((x, y + d.get("h", 0) + 40))
                for k in ("de", "para"):
                    if k in d: pts.append(tuple(d[k]))
                for px, py in pts:
                    if not (20 <= px <= 1265) or not (125 <= py <= 712):
                        A(f"{onde}: {t} {str(d.get('txt') or d.get('rot') or '')[:30]!r} sai do quadro ({px:.0f}, {py:.0f})")
                        break

    # ---- quiz ----
    quiz = a.get("quiz", [])
    if len(quiz) != 12: A(f"{len(quiz)} questões (esperado 12)")
    pos = [q.get("correta") for q in quiz]
    for i, q in enumerate(quiz, 1):
        for k in ("topico", "secao", "pergunta", "opcoes", "correta", "explicacao"):
            if k not in q: E(f"questão {i}: falta {k!r}")
        if len(q.get("opcoes", [])) != 4: A(f"questão {i}: {len(q.get('opcoes', []))} opções (esperado 4)")
        if not isinstance(q.get("correta"), int) or not 0 <= q.get("correta", -1) < len(q.get("opcoes", [])):
            E(f"questão {i}: 'correta' fora das opções")
        if ids and q.get("secao") not in ids: E(f"questão {i}: secao {q.get('secao')!r} não existe no texto")
    if quiz and max(pos.count(p) for p in set(pos)) > 5: A(f"respostas corretas concentradas numa posição: {pos}")

    # ---- leituras ----
    ls = a.get("leituras", [])
    if len(ls) < 4: A(f"só {len(ls)} leituras (esperado 5 a 8)")
    if sum(1 for l in ls if l.get("idioma") == "pt") < 2: A("menos de 2 leituras em português")
    for l in ls:
        if not str(l.get("url", "")).startswith("https://"): E(f"leitura sem URL https: {l.get('titulo')!r}")

    # ---- lab ----
    lab = a.get("lab", {})
    if lab.get("pasta") != f"labs/aula-{aid}": E(f"lab.pasta = {lab.get('pasta')!r}, esperado 'labs/aula-{aid}'")
    if lab.get("comando") != f"corrige a aula {aid.replace('-', '.')}": E(f"lab.comando = {lab.get('comando')!r}")
    if len(lab.get("missao", [])) < 3: E("lab com menos de 3 missões")
    if not lab.get("criterios"): E("lab sem criterios")
    pasta = LABS / f"aula-{aid}"
    if not pasta.is_dir(): E(f"pasta {pasta} não existe")
    else:
        if not (pasta / "LAB.md").exists(): E("falta LAB.md")
        teste = pasta / f"test_aula_{aid.replace('-', '_')}.py"
        if not teste.exists(): E(f"falta {teste.name}")
        else:
            n = len(re.findall(r"^def test_", teste.read_text(encoding="utf-8"), re.M))
            if n < 10: A(f"só {n} testes (esperado 12 a 25)")
    return erros, avisos


def main():
    ids = sys.argv[1:]
    if not ids:
        print(__doc__); sys.exit(2)
    falhou = False
    for aid in ids:
        erros, avisos = validar(aid)
        for e in erros: print(f"ERRO  [{aid}] {e}")
        for w in avisos: print(f"AVISO [{aid}] {w}")
        if not erros: print(f"OK    [{aid}] sem erros ({len(avisos)} avisos)")
        falhou |= bool(erros)
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
