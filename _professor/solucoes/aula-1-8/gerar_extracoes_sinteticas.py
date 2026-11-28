"""Gera lab.extracoes SINTÉTICA (sem chamar o Claude) rodando o extrair.py com um falso chamar_claude."""
import asyncio, json, sys, random
from pathlib import Path
LAB = Path(sys.argv[1])
sys.path.insert(0, str(LAB))
import extrair
from pedidos import GABARITO

FULL = {
 "p01": ("Padaria Pão de Ouro Ltda", "12.345.678/0001-90", [("AUR-1001","Café torrado 1 kg",10,42.9),("AUR-1002","Açúcar cristal 5 kg",4,23.5)], 25.0),
 "p02": ("Restaurante Sabor do Sertão ME", "23.456.789/0001-01", [("AUR-1010","Copo descartável 200 ml",6,189.0),("AUR-1020","Guardanapo",12,64.0)], 120.0),
 "p03": ("Mercadinho Bom Preço Eireli", "34.567.890/0001-12", [("AUR-2003","Detergente 5 L",8,31.9),("AUR-2004","Papel toalha fardo",5,78.4)], 0.0),
 "p04": ("Café Esquina Ltda", "45.678.901/0001-23", [("AUR-3101","Suco de uva 1 L",2,59.7),("AUR-3100","Água mineral 500 ml",10,14.8)], 18.5),
 "p05": ("Hotel Mar Azul S.A.", "56.789.012/0001-34", [("AUR-1001","Café torrado 1 kg",20,42.9),("AUR-2004","Papel toalha (fardo)",10,78.4),("AUR-3100","Água mineral 500 ml (fardo)",30,14.8)], 95.0),
 "p06": ("Ateliê Fio de Linha", None, [("AUR-1001","Café torrado 1 kg",3,42.9),("AUR-1002","Açúcar cristal 5 kg",2,23.5)], 22.0),
 "p07": ("Lanchonete Ponto Certo Ltda", "67.890.123/0001-45", [("AUR-1010","Copo descartável 200 ml (cx)",2,189.0),("AUR-1020","Guardanapo (fardo)",3,64.0)], 30.0),
 "p08": ("Supermercado Vale Verde Ltda", "78.901.234/0001-56", [("AUR-3100","Água mineral 500 ml (fardo 12)",40,14.8),("AUR-3101","Suco de uva 1 L (cx 6)",15,59.7),("AUR-2003","Detergente 5 L",6,31.9)], 0.0),
}
def pedido(doc):
    g = GABARITO[doc]; rs, cnpj, itens, frete = FULL[doc]
    return {"numero_pedido": g["numero_pedido"], "data": g["data"], "cliente": {"razao_social": rs, "cnpj": cnpj, "uf": g["uf"]},
            "itens": [{"sku": s, "descricao": d, "quantidade": q, "preco_unitario": p} for s, d, q, p in itens],
            "frete": frete, "valor_total": g["valor_total"], "pagamento": g["pagamento"]}

rnd = random.Random(42)
async def falso(prompt):
    corpo = prompt.split("</exemplo>")[-1]
    doc = next(d for d in GABARITO if GABARITO[d]["numero_pedido"] in corpo.split("</documento>")[0])
    p = pedido(doc)
    retry = "<correcao>" in prompt
    if doc == "p02" and not retry:           # erro de formato na 1a tentativa
        p["data"] = "03/03/2026"; p["valor_total"] = "2.022,00"
    if doc == "p03" and not retry:           # cnpj sem pontuação + campo a mais
        p["cliente"]["cnpj"] = "34567890000112"; p["observacao"] = "frete grátis"
    texto = json.dumps(p, ensure_ascii=False)
    if doc == "p04":
        texto = "```json\n" + texto + "\n```"
    uso = {"input_tokens": 3 + rnd.randint(0, 5), "cache_creation_input_tokens": rnd.randint(0, 800),
           "cache_read_input_tokens": 14000 + len(prompt) // 3, "output_tokens": 180 + rnd.randint(0, 60)}
    return texto, uso, 2500 + rnd.randint(0, 2000), False
extrair.chamar_claude = falso
asyncio.run(extrair.main())
