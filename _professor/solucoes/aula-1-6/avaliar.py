"""Aula 1.6: o seu avaliador de modelos.

Você implementa as funções abaixo (missões 1 e 3 do LAB.md). Os testes conferem cada contrato:
    uv run pytest aula-1-6 -k "corrigir or numero or json or normalizar"   # missão 1
    uv run pytest aula-1-6 -k "custo or resumir or escolher"               # missão 1
    uv run pytest aula-1-6                                                 # tudo

Depois de rodar o bench.py (missão 2), este arquivo lê lab.benchmark e imprime o resumo:
    uv run aula-1-6/avaliar.py

Regras gerais:
- não importe claude_agent_sdk aqui: este arquivo não chama o modelo, só lê o que o bench.py gravou;
- abra o banco em modo somente leitura (read_only=True).
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from tarefas import GABARITOS  # noqa: E402,F401  (id da tarefa -> (tipo, gabarito))

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

# Preços em US$ por milhão de tokens (seção 9 da Aula 1.6). "leitura" é o multiplicador da leitura de cache
# sobre o preço de entrada. O Haiku 5.5 muda de faixa quando o prompt passa de 100 mil tokens.
PRECOS = {
    "haiku": {"entrada": 0.10, "saida": 0.50, "leitura": 0.10,
              "limite_longo": 100_000, "entrada_longo": 0.50, "saida_longo": 2.50},
    "sonnet": {"entrada": 2.00, "saida": 10.00, "leitura": 0.05},
    "opus": {"entrada": 4.00, "saida": 20.00, "leitura": 0.05},
    "fable": {"entrada": 8.00, "saida": 40.00, "leitura": 0.025},
}
GRAVACAO_5M = 1.25  # gravação no cache de 5 minutos: 1,25x o preço de entrada
GRAVACAO_1H = 2.0   # gravação no cache de 1 hora: 2x o preço de entrada

# Regra de decisão usada no fim do main(). Você pode mudar os valores (e explicar no relatório).
REQUISITOS = {"taxa_minima": 0.9, "latencia_maxima_ms": 20_000}


# ---------------------------------------------------------------- missão 1: corrigir respostas

def normalizar(texto: str) -> str:
    """Prepara um texto para comparação.

    Passa para minúsculas, remove acentos (unicodedata NFD, tirando as marcas combinantes), tira os
    espaços das pontas e, depois, os caracteres . , ; : ! ? " ' ` * das pontas (não do meio).
    Ex.: normalizar("  Relatório. ") == "relatorio";  normalizar("**Pipeline**") == "pipeline".
    """
    import unicodedata
    t = unicodedata.normalize("NFD", str(texto).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t.strip().strip(".,;:!?\"'`*").strip()


def ler_json(texto: str) -> dict | None:
    """Lê o objeto JSON de uma resposta do modelo, tolerando o que costuma vir em volta.

    Pegue o trecho entre o primeiro "{" e o último "}" (isso já descarta cercas ```json e frases em volta)
    e tente json.loads. Devolva o dict, ou None se não houver chaves, se o JSON for inválido ou se o
    resultado não for um dict. Nunca levante exceção.
    """
    import json
    if not texto:
        return None
    ini, fim = texto.find("{"), texto.rfind("}")
    if ini < 0 or fim <= ini:
        return None
    try:
        obj = json.loads(texto[ini:fim + 1])
    except (ValueError, TypeError):
        return None
    return obj if isinstance(obj, dict) else None


def extrair_numero(texto: str) -> float | None:
    """Devolve o ÚLTIMO número do texto, lendo o formato brasileiro. None se não houver número.

    Um número é uma sequência de dígitos que pode ter "." e "," no meio (regex sugerida: \\d[\\d.,]*\\d|\\d).
    O sinal de menos é ignorado. Conversão:
    - com vírgula: os pontos são separadores de milhar e a vírgula é a decimal ("1.234,56" -> 1234.56);
    - sem vírgula e no padrão de milhar com ponto (1 a 3 dígitos, depois grupos ".ddd"): "1.200" -> 1200.0;
    - caso contrário, o ponto é decimal: "12.5" -> 12.5, "30" -> 30.0.
    Ex.: extrair_numero("Margem de 30%.") == 30.0; extrair_numero("Em 2026: 1.380,50") == 1380.5.
    """
    import re
    if not texto:
        return None
    achados = re.findall(r"\d[\d.,]*\d|\d", str(texto))
    if not achados:
        return None
    tok = achados[-1]
    if "," in tok:
        tok = tok.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", tok):
        tok = tok.replace(".", "")
    try:
        return float(tok)
    except ValueError:  # ex.: "1.2.3"
        return None


def corrigir(tipo: str, resposta: str, gabarito) -> bool:
    """Diz se a resposta do modelo acerta o gabarito, segundo o tipo da tarefa.

    - "classificacao": normalizar(resposta) == normalizar(gabarito);
    - "extracao": ler_json(resposta) precisa ser um dict com TODAS as chaves do gabarito (chaves a mais
      são ignoradas). Valor numérico no gabarito: o da resposta pode vir como número ou texto
      (use extrair_numero no texto) e precisa estar a no máximo 0,01 do gabarito. Valor de texto:
      normalizar(str(valor)) == normalizar(gabarito);
    - "conta": extrair_numero(resposta) precisa existir e estar a no máximo 0,01 do gabarito;
    - outro tipo: levante ValueError.
    Resposta None ou vazia é erro (False), nunca exceção.
    """
    if tipo not in ("classificacao", "extracao", "conta"):
        raise ValueError(f"tipo de tarefa desconhecido: {tipo!r}")
    if not resposta:
        return False
    if tipo == "classificacao":
        return normalizar(resposta) == normalizar(gabarito)
    if tipo == "conta":
        x = extrair_numero(resposta)
        return x is not None and abs(x - float(gabarito)) <= 0.01
    obj = ler_json(resposta)
    if obj is None:
        return False
    for chave, esperado in gabarito.items():
        if chave not in obj:
            return False
        valor = obj[chave]
        if isinstance(esperado, (int, float)) and not isinstance(esperado, bool):
            if isinstance(valor, (int, float)) and not isinstance(valor, bool):
                x = float(valor)
            else:
                x = extrair_numero(str(valor))
            if x is None or abs(x - float(esperado)) > 0.01:
                return False
        elif normalizar(str(valor)) != normalizar(str(esperado)):
            return False
    return True


# ---------------------------------------------------------------- missão 1: custo e decisão

def custo_chamada(uso: dict, modelo: str) -> float:
    """Custo de uma chamada em US$, a partir do usage e da tabela PRECOS.

    `uso` pode ter as chaves (as que faltarem valem 0):
    - input_tokens: entrada sem cache (preço de entrada);
    - cache_read_input_tokens: lidos do cache (preço de entrada x PRECOS[modelo]["leitura"]);
    - cache_creation_input_tokens: gravados no cache, no total;
    - cache_creation_1h_input_tokens: a PARTE das gravações que foi para o cache de 1 hora (GRAVACAO_1H);
      o resto das gravações é de 5 minutos (GRAVACAO_5M);
    - output_tokens: saída, incluindo o pensamento (preço de saída).

    Faixa longa: se o modelo tem "limite_longo" e o prompt inteiro (input + leitura + gravação) passa
    desse limite, use "entrada_longo" e "saida_longo" no lugar de "entrada" e "saida" (os multiplicadores
    de cache valem sobre o novo preço de entrada). Modelo fora de PRECOS: levante ValueError.
    Ex.: custo_chamada({"input_tokens": 1500, "output_tokens": 250}, "haiku") == 0.000275
    """
    if modelo not in PRECOS:
        raise ValueError(f"modelo desconhecido: {modelo!r} (use um de {sorted(PRECOS)})")
    p = PRECOS[modelo]
    entrada = int(uso.get("input_tokens") or 0)
    saida = int(uso.get("output_tokens") or 0)
    lidos = int(uso.get("cache_read_input_tokens") or 0)
    gravados = int(uso.get("cache_creation_input_tokens") or 0)
    gravados_1h = int(uso.get("cache_creation_1h_input_tokens") or 0)
    preco_in, preco_out = p["entrada"], p["saida"]
    if "limite_longo" in p and entrada + lidos + gravados > p["limite_longo"]:
        preco_in, preco_out = p["entrada_longo"], p["saida_longo"]
    total = (entrada * preco_in
             + lidos * preco_in * p["leitura"]
             + (gravados - gravados_1h) * preco_in * GRAVACAO_5M
             + gravados_1h * preco_in * GRAVACAO_1H
             + saida * preco_out)
    return total / 1_000_000


def resumir(linhas: list[dict]) -> dict:
    """Agrupa as chamadas por configuração e calcula as métricas de cada uma.

    Cada linha é um dict com, pelo menos: "config" (ex.: "haiku/medium"), "modelo" ("haiku"), "tipo",
    "resposta", "gabarito", "erro" (bool), "duracao_api_ms" e as chaves de tokens de custo_chamada().
    Uma linha com erro=True conta como resposta errada, mas o custo dela entra na conta.

    Devolve {config: {"n", "acertos", "taxa_acerto", "custo_total", "custo_por_acerto",
    "latencia_mediana_ms"}}, em que custo_por_acerto = custo_total / acertos (None se acertos == 0) e
    latencia_mediana_ms é a mediana (statistics.median) de duracao_api_ms.
    """
    import statistics
    grupos = {}
    for l in linhas:
        grupos.setdefault(l["config"], []).append(l)
    resumo = {}
    for config, ls in grupos.items():
        acertos = sum(1 for l in ls if not l.get("erro") and corrigir(l["tipo"], l.get("resposta"), l["gabarito"]))
        custo = sum(custo_chamada(l, l["modelo"]) for l in ls)
        resumo[config] = {
            "n": len(ls),
            "acertos": acertos,
            "taxa_acerto": acertos / len(ls),
            "custo_total": custo,
            "custo_por_acerto": custo / acertos if acertos else None,
            "latencia_mediana_ms": statistics.median(l.get("duracao_api_ms") or 0 for l in ls),
        }
    return resumo


def escolher_modelo(resumo: dict, requisitos: dict) -> str | None:
    """Regra de decisão: entre as configurações que atendem aos requisitos, a de menor custo por acerto.

    requisitos pode ter (as que faltarem não restringem):
    - "taxa_minima": taxa_acerto >= valor;
    - "latencia_maxima_ms": latencia_mediana_ms <= valor;
    - "custo_maximo_por_acerto": custo_por_acerto <= valor.
    Configurações sem acerto (custo_por_acerto None) nunca são escolhidas. Desempate: menor latência
    mediana e, depois, ordem alfabética da config. Devolva None se nenhuma atender.
    """
    inf = float("inf")
    candidatos = []
    for config, r in resumo.items():
        if r["custo_por_acerto"] is None:
            continue
        if r["taxa_acerto"] < requisitos.get("taxa_minima", 0):
            continue
        if r["latencia_mediana_ms"] > requisitos.get("latencia_maxima_ms", inf):
            continue
        if r["custo_por_acerto"] > requisitos.get("custo_maximo_por_acerto", inf):
            continue
        candidatos.append((r["custo_por_acerto"], r["latencia_mediana_ms"], config))
    return min(candidatos)[2] if candidatos else None


# ---------------------------------------------------------------- missão 3: ler o banco e imprimir

def carregar_linhas(banco: Path = BANCO) -> list[dict]:
    """Lê lab.benchmark (read_only=True) e devolve uma lista de dicts, um por chamada.

    Cada dict tem todas as colunas da tabela e mais a chave "gabarito", tirada de GABARITOS pelo
    id da tarefa (coluna "tarefa").
    """
    import duckdb
    con = duckdb.connect(str(banco), read_only=True)
    try:
        cur = con.execute("SELECT * FROM lab.benchmark ORDER BY config, tarefa")
        nomes = [d[0] for d in cur.description]
        linhas = [dict(zip(nomes, r)) for r in cur.fetchall()]
    finally:
        con.close()
    for l in linhas:
        l["gabarito"] = GABARITOS[l["tarefa"]][1]
    return linhas


def main():
    """Imprime o resumo do benchmark. Os testes leem estas linhas, então mantenha o formato.

    1. Uma tabela legível, com uma linha por config: n, acertos, taxa, custo total, custo por acerto e
       latência mediana (o formato da tabela é livre).
    2. Para cada config, duas linhas exatamente assim (valores com vírgula decimal):
           acertos [haiku/medium]: 9/10
           custo por acerto [haiku/medium]: US$ 0,000137
       com o custo por acerto em 6 casas decimais (ou "-" se não houve acerto).
    3. Uma linha final com a escolha de escolher_modelo(resumo, REQUISITOS):
           modelo escolhido: haiku/medium
       ou "modelo escolhido: nenhum".
    """
    def br(x, casas):
        return f"{x:.{casas}f}".replace(".", ",")
    resumo = resumir(carregar_linhas())
    print(f"{'config':<16}{'n':>4}{'acertos':>9}{'taxa':>7}{'custo total':>14}{'custo/acerto':>14}{'lat. mediana':>14}")
    for config, r in sorted(resumo.items()):
        cpa = br(r["custo_por_acerto"], 6) if r["custo_por_acerto"] is not None else "-"
        print(f"{config:<16}{r['n']:>4}{r['acertos']:>9}{r['taxa_acerto']:>7.0%}{br(r['custo_total'], 6):>14}"
              f"{cpa:>14}{r['latencia_mediana_ms']:>11.0f} ms")
    print()
    for config, r in sorted(resumo.items()):
        cpa = "US$ " + br(r["custo_por_acerto"], 6) if r["custo_por_acerto"] is not None else "-"
        print(f"acertos [{config}]: {r['acertos']}/{r['n']}")
        print(f"custo por acerto [{config}]: {cpa}")
    escolha = escolher_modelo(resumo, REQUISITOS)
    print()
    print(f"modelo escolhido: {escolha or 'nenhum'}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
