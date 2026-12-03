"""Aula 2.1: as duas ferramentas do agente de vendas (SOLUÇÃO DE REFERÊNCIA)."""
import json
import re
from datetime import date

REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
CATEGORIAS = ["bebidas", "limpeza", "mercearia", "higiene", "frios"]
CANAIS = ["loja", "online", "televendas"]
AGRUPAMENTOS = {
    "mes": "strftime(p.data, '%Y-%m')",
    "regiao": "c.regiao",
    "categoria": "p.categoria",
    "canal": "p.canal",
}
CHAVES = {"inicio", "fim", "regiao", "categoria", "canal", "agrupar_por", "limite"}
LIMITE_PADRAO = 20
LIMITE_MAXIMO = 50


class ErroFerramenta(Exception):
    """Erro de entrada que o modelo consegue corrigir. A mensagem vai para o modelo."""


def _data(valor, campo):
    if not isinstance(valor, str):
        raise ErroFerramenta(f"'{campo}' deve ser uma data no formato AAAA-MM-DD, por exemplo 2026-01-31.")
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise ErroFerramenta(f"'{campo}' = {valor!r} não é uma data válida. Use AAAA-MM-DD, por exemplo 2026-01-31.")


def validar_filtros(filtros):
    if not isinstance(filtros, dict):
        raise ErroFerramenta("Os filtros devem ser um objeto JSON.")
    extras = set(filtros) - CHAVES
    if extras:
        raise ErroFerramenta(f"Filtro desconhecido: {', '.join(sorted(extras))}. Use apenas: {', '.join(sorted(CHAVES))}.")
    agrupar = filtros.get("agrupar_por")
    if agrupar not in AGRUPAMENTOS:
        raise ErroFerramenta(f"'agrupar_por' é obrigatório e deve ser um de: {', '.join(AGRUPAMENTOS)}.")
    norm = {"inicio": None, "fim": None, "regiao": None, "categoria": None, "canal": None,
            "agrupar_por": agrupar, "limite": LIMITE_PADRAO}
    if filtros.get("inicio") is not None:
        norm["inicio"] = _data(filtros["inicio"], "inicio")
    if filtros.get("fim") is not None:
        norm["fim"] = _data(filtros["fim"], "fim")
    if norm["inicio"] and norm["fim"] and norm["fim"] < norm["inicio"]:
        raise ErroFerramenta(f"'fim' ({norm['fim']}) é anterior a 'inicio' ({norm['inicio']}). Inverta as datas.")
    for campo, validos in (("regiao", REGIOES), ("categoria", CATEGORIAS), ("canal", CANAIS)):
        v = filtros.get(campo)
        if v is not None:
            if v not in validos:
                raise ErroFerramenta(f"'{campo}' = {v!r} não existe. Valores válidos: {', '.join(validos)}.")
            norm[campo] = v
    lim = filtros.get("limite", LIMITE_PADRAO)
    if isinstance(lim, bool) or not isinstance(lim, int) or not 1 <= lim <= LIMITE_MAXIMO:
        raise ErroFerramenta(f"'limite' deve ser um inteiro de 1 a {LIMITE_MAXIMO}.")
    norm["limite"] = lim
    return norm


def consultar_vendas(con, filtros):
    f = validar_filtros(filtros)
    onde, params = [], []
    if f["inicio"]:
        onde.append("p.data >= ?"); params.append(f["inicio"])
    if f["fim"]:
        onde.append("p.data <= ?"); params.append(f["fim"])
    for campo, coluna in (("regiao", "c.regiao"), ("categoria", "p.categoria"), ("canal", "p.canal")):
        if f[campo]:
            onde.append(f"{coluna} = ?"); params.append(f[campo])
    where = ("WHERE " + " AND ".join(onde)) if onde else ""
    grupo = AGRUPAMENTOS[f["agrupar_por"]]
    sql = f"""
        SELECT {grupo} AS grupo, count(*) AS n_pedidos, sum(p.valor) AS valor
        FROM lab.a21_pedidos p JOIN lab.a21_clientes c USING (id_cliente)
        {where}
        GROUP BY 1
        ORDER BY {'grupo' if f['agrupar_por'] == 'mes' else 'valor DESC, grupo'}"""
    linhas = con.execute(sql, params).fetchall()
    todas = [{"grupo": g, "n_pedidos": int(n), "valor": round(float(v), 2)} for g, n, v in linhas]
    return {
        "agrupar_por": f["agrupar_por"],
        "linhas": todas[: f["limite"]],
        "n_pedidos": sum(l["n_pedidos"] for l in todas),
        "total_valor": round(sum(l["valor"] for l in todas), 2),
        "truncado": len(todas) > f["limite"],
    }


def resumo_cliente(con, id_cliente):
    if not isinstance(id_cliente, str):
        raise ErroFerramenta("'id_cliente' deve ser um texto no formato C0001.")
    cid = id_cliente.strip().upper()
    if not re.fullmatch(r"C\d{4}", cid):
        raise ErroFerramenta(f"'id_cliente' = {id_cliente!r} está fora do formato. Use C seguido de 4 dígitos, como C0042.")
    cli = con.execute("SELECT nome, segmento, cidade, uf, regiao FROM lab.a21_clientes WHERE id_cliente = ?",
                      [cid]).fetchone()
    if cli is None:
        n = con.execute("SELECT count(*) FROM lab.a21_clientes").fetchone()[0]
        raise ErroFerramenta(f"O cliente {cid} não existe. Os ids vão de C0001 a C{n:04d}.")
    n_ped, total, primeira, ultima = con.execute(
        "SELECT count(*), coalesce(sum(valor), 0), min(data), max(data) FROM lab.a21_pedidos WHERE id_cliente = ?",
        [cid]).fetchone()
    fav = con.execute("""SELECT categoria FROM lab.a21_pedidos WHERE id_cliente = ?
                         GROUP BY categoria ORDER BY sum(valor) DESC, categoria LIMIT 1""", [cid]).fetchone()
    total = round(float(total), 2)
    return {
        "id_cliente": cid, "nome": cli[0], "segmento": cli[1], "cidade": cli[2], "uf": cli[3], "regiao": cli[4],
        "n_pedidos": int(n_ped), "valor_total": total,
        "ticket_medio": round(total / n_ped, 2) if n_ped else None,
        "primeira_compra": primeira.isoformat() if primeira else None,
        "ultima_compra": ultima.isoformat() if ultima else None,
        "categoria_principal": fav[0] if fav else None,
    }


def executar_ferramenta(con, nome, entrada):
    try:
        if nome == "consultar_vendas":
            resultado = consultar_vendas(con, entrada)
        elif nome == "resumo_cliente":
            if not isinstance(entrada, dict) or "id_cliente" not in entrada:
                raise ErroFerramenta("Parâmetro obrigatório 'id_cliente' ausente. Exemplo: {\"id_cliente\": \"C0042\"}.")
            resultado = resumo_cliente(con, entrada["id_cliente"])
        else:
            raise ErroFerramenta(f"Ferramenta {nome!r} não existe. Ferramentas disponíveis: consultar_vendas, resumo_cliente.")
    except ErroFerramenta as e:
        return {"conteudo": f"Erro: {e}", "is_error": True}
    except Exception as e:  # falha nossa: o loop não pode cair
        return {"conteudo": f"Erro interno ({type(e).__name__}): {e}. Tente outra consulta ou avise o usuário.",
                "is_error": True}
    return {"conteudo": json.dumps(resultado, ensure_ascii=False), "is_error": False}
