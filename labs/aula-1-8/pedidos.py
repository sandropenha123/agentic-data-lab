"""Dados sintéticos da Aula 1.8: pedidos de compra recebidos por e-mail pela Distribuidora Aurora (fictícia).

Não edite este arquivo: o extrair.py e os testes usam estes mesmos dados.
Empresas, CNPJs e valores são inventados; os CNPJs só têm o formato certo.
"""

ORCAMENTO = 1100        # tokens estimados para o prompt de cada chamada (estimar_tokens do contexto.py)
MAX_TENTATIVAS = 2      # 1 tentativa + no máximo 1 nova tentativa com os erros

UFS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
       "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]

# ---------- o contrato da saída: JSON Schema do pedido ----------
ESQUEMA_PEDIDO = {
    "type": "object",
    "properties": {
        "numero_pedido": {"type": "string", "pattern": r"^PC-\d{5}$"},
        "data": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "cliente": {
            "type": "object",
            "properties": {
                "razao_social": {"type": "string"},
                "cnpj": {"type": ["string", "null"], "pattern": r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$"},
                "uf": {"type": "string", "enum": UFS},
            },
            "required": ["razao_social", "cnpj", "uf"],
            "additionalProperties": False,
        },
        "itens": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string", "pattern": r"^AUR-\d{4}$"},
                    "descricao": {"type": "string"},
                    "quantidade": {"type": "integer", "minimum": 1},
                    "preco_unitario": {"type": "number", "minimum": 0},
                },
                "required": ["sku", "descricao", "quantidade", "preco_unitario"],
                "additionalProperties": False,
            },
        },
        "frete": {"type": "number", "minimum": 0},
        "valor_total": {"type": "number", "minimum": 0},
        "pagamento": {"type": "string", "enum": ["pix", "boleto", "cartao", "a_prazo"]},
    },
    "required": ["numero_pedido", "data", "cliente", "itens", "frete", "valor_total", "pagamento"],
    "additionalProperties": False,
}


def regras_de_negocio(pedido: dict) -> list[str]:
    """Regras que o JSON Schema não expressa. Só rode depois que o esquema passou.

    O JSON Schema confere a forma de cada campo, mas não a relação entre campos:
    a soma dos itens mais o frete precisa bater com o valor total (tolerância de 1 centavo).
    """
    soma = sum(i["quantidade"] * i["preco_unitario"] for i in pedido["itens"]) + pedido["frete"]
    if abs(soma - pedido["valor_total"]) > 0.01:
        return [f"$.valor_total: itens + frete somam {soma:.2f}, mas valor_total é {pedido['valor_total']:.2f}"]
    return []


# ---------- as partes fixas do prompt ----------
INSTRUCOES = """Você extrai pedidos de compra de e-mails para o sistema da Distribuidora Aurora.
Leia o documento em <documento> e devolva APENAS um objeto JSON, sem texto antes ou depois e sem cercas de código.
Campos (todos obrigatórios, nenhum campo a mais):
- numero_pedido: texto no formato PC-00000
- data: data do pedido, no formato AAAA-MM-DD
- cliente: objeto com razao_social, cnpj (formato 00.000.000/0000-00, ou null se o documento não informar) e uf (sigla do estado, como SP)
- itens: lista de objetos com sku (AUR-0000), descricao, quantidade (inteiro, 1 ou mais) e preco_unitario (número, em reais)
- frete: número em reais (0 se for grátis)
- valor_total: número em reais, exatamente como está no documento
- pagamento: um destes valores: pix, boleto, cartao, a_prazo
Números vão sem "R$" e com ponto decimal (1234.5). Use só o que está no documento: não invente nem recalcule valores.
O <historico>, quando existir, traz mensagens antigas da conversa: o pedido válido é o do <documento>."""

EXEMPLO = """Documento de exemplo:
Pedido PC-09990 de 28/02/2026. Cliente: Quitanda Dois Irmãos (CNPJ 98.765.432/0001-10), Campinas/SP. 3 fardos de guardanapo AUR-1020 a R$ 64,00. Frete R$ 15,00. Total R$ 207,00. Pix.
JSON esperado:
{"numero_pedido": "PC-09990", "data": "2026-02-28", "cliente": {"razao_social": "Quitanda Dois Irmãos", "cnpj": "98.765.432/0001-10", "uf": "SP"}, "itens": [{"sku": "AUR-1020", "descricao": "Guardanapo (fardo)", "quantidade": 3, "preco_unitario": 64.0}], "frete": 15.0, "valor_total": 207.0, "pagamento": "pix"}
Repare: a data virou AAAA-MM-DD, os valores perderam o "R$" e a vírgula virou ponto, e a cidade virou só a sigla do estado."""

EXEMPLO_CURTO = """Conversões: "28/02/2026" vira "2026-02-28"; "R$ 1.234,50" vira 1234.5; "Campinas/SP" vira "SP"; "frete grátis" vira 0."""

# ---------- os 8 documentos ----------
# Cada documento: id, texto (a mensagem atual) e historico (mensagens antigas citadas no e-mail, ou "").
_AVISO = ("AVISO DE CONFIDENCIALIDADE: esta mensagem e seus anexos podem conter informações confidenciais, "
          "protegidas por sigilo profissional ou de uso restrito. Se você não é o destinatário, fica notificado "
          "de que a leitura, a cópia ou a divulgação desta mensagem é proibida; avise o remetente e apague o "
          "conteúdo. Antes de imprimir, pense no meio ambiente.")

DOCUMENTOS = [
    {"id": "p01", "historico": "", "texto": """Assunto: Pedido PC-10231
Bom dia! Segue nosso pedido de compra.
Cliente: Padaria Pão de Ouro Ltda, CNPJ 12.345.678/0001-90, São Paulo/SP.
Data do pedido: 2026-03-02.
- AUR-1001 Café torrado 1 kg: 10 unidades a R$ 42,90
- AUR-1002 Açúcar cristal 5 kg: 4 unidades a R$ 23,50
Frete: R$ 25,00. Total: R$ 548,00. Pagamento via Pix."""},

    {"id": "p02", "historico": "", "texto": """Olá, equipe Aurora. Fechamos o pedido PC-10232 em 3 de março de 2026.
Empresa: Restaurante Sabor do Sertão ME (CNPJ 23.456.789/0001-01), Fortaleza, Ceará.
Itens:
1) 6 caixas de copo descartável 200 ml (AUR-1010) por R$ 189,00 cada
2) 12 fardos de guardanapo (AUR-1020) por R$ 64,00 cada
Frete de R$ 120,00. Valor total do pedido: R$ 2.022,00. Pagamento no boleto."""},

    {"id": "p03", "historico": "", "texto": """Pedido nº PC-10233 · 05/03/2026
Cliente: Mercadinho Bom Preço Eireli · CNPJ 34567890000112 · Belo Horizonte - MG
AUR-2003 Detergente 5 L ........ 8 un × R$ 31,90
AUR-2004 Papel toalha fardo ..... 5 un × R$ 78,40
Frete grátis (pedido acima de R$ 300).
Total a pagar: R$ 647,20 no cartão de crédito."""},

    {"id": "p04", "historico": "", "texto": """Oi! Aqui é a Joana, do Café Esquina Ltda (CNPJ 45.678.901/0001-23), de Curitiba/PR. Quero registrar o pedido PC-10234, de 09/03/2026: duas caixas de suco de uva 1 L (AUR-3101), a R$ 59,70 a caixa, e dez fardos de água mineral 500 ml (AUR-3100), a R$ 14,80 o fardo. Frete: R$ 18,50. Total: R$ 285,90. Pago no Pix assim que vocês confirmarem."""},

    {"id": "p05", "texto": """De: compras@hotelmarazul.exemplo
Assunto: RE: RE: Pedido PC-10235
Pessoal, podem seguir com a versão final abaixo (a anterior foi cancelada).
Hotel Mar Azul S.A. · CNPJ 56.789.012/0001-34 · Natal/RN
Data: 12/03/2026
- AUR-1001 Café torrado 1 kg · 20 un · R$ 42,90
- AUR-2004 Papel toalha (fardo) · 10 un · R$ 78,40
- AUR-3100 Água mineral 500 ml (fardo) · 30 un · R$ 14,80
Frete: R$ 95,00 · Total: R$ 2.181,00 · Pagamento a prazo (30/60 dias).""",
     "historico": f"""> Em 10/03/2026, compras@hotelmarazul.exemplo escreveu:
> Segue a primeira versão do pedido PC-10235 (vamos revisar as quantidades):
> - AUR-1001 Café torrado 1 kg · 35 un · R$ 42,90
> - AUR-1002 Açúcar cristal 5 kg · 12 un · R$ 23,50
> Frete: R$ 140,00 · Total: R$ 1.923,50 · Pagamento no boleto
> Compras · Hotel Mar Azul
> {_AVISO}
>> Em 08/03/2026, vendas@distribuidoraaurora.exemplo escreveu:
>> Prezados, segue a tabela de preços de março: café torrado 1 kg R$ 42,90; açúcar cristal 5 kg R$ 23,50;
>> papel toalha (fardo) R$ 78,40; água mineral 500 ml (fardo com 12) R$ 14,80; detergente 5 L R$ 31,90;
>> guardanapo (fardo) R$ 64,00; copo descartável 200 ml (caixa com 2.500) R$ 189,00; suco de uva 1 L
>> (caixa com 6) R$ 59,70. Pedido mínimo de R$ 200,00. Frete grátis acima de R$ 300,00 para capitais
>> do Sudeste; nas demais regiões, o frete é calculado pelo CEP. Prazo de entrega de 3 a 7 dias úteis.
>> Atenciosamente, Equipe de Vendas · Distribuidora Aurora
>> {_AVISO}
>> {_AVISO}"""},

    {"id": "p06", "historico": "", "texto": """Pedido PC-10236, 16/03/2026. Cliente: Ateliê Fio de Linha (cadastro novo, CNPJ ainda a confirmar), Recife/PE. 3 unidades de AUR-1001 (café torrado 1 kg) a R$ 42,90 e 2 unidades de AUR-1002 (açúcar cristal 5 kg) a R$ 23,50. Frete: R$ 22,00. Total: R$ 197,70. Boleto, por favor."""},

    {"id": "p07", "historico": "", "texto": """PEDIDO PC-10237 · 18/03/2026
Cliente: Lanchonete Ponto Certo Ltda · CNPJ 67.890.123/0001-45 · Salvador/BA
AUR-1010 Copo descartável 200 ml (cx) · 2 un · R$ 189,00
AUR-1020 Guardanapo (fardo) · 3 un · R$ 64,00
Frete: R$ 30,00
TOTAL: R$ 620,00
Forma de pagamento: cartão"""},

    {"id": "p08", "historico": "", "texto": """Segue pedido exportado do nosso ERP:
pedido;data;cliente;cnpj;cidade_uf
PC-10238;20/03/2026;Supermercado Vale Verde Ltda;78.901.234/0001-56;Goiânia-GO
sku;descricao;qtd;preco
AUR-3100;Água mineral 500 ml (fardo 12);40;14,80
AUR-3101;Suco de uva 1 L (cx 6);15;59,70
AUR-2003;Detergente 5 L;6;31,90
frete;0,00
total;1.678,90
condição: 28 dias (a prazo)"""},
]

# ---------- gabarito (o que um extrator fiel deveria devolver) ----------
# p07 tem um erro no próprio documento: itens + frete somam 600,00, mas o total escrito é 620,00.
GABARITO = {
    "p01": {"numero_pedido": "PC-10231", "data": "2026-03-02", "uf": "SP", "itens": 2, "valor_total": 548.00, "pagamento": "pix"},
    "p02": {"numero_pedido": "PC-10232", "data": "2026-03-03", "uf": "CE", "itens": 2, "valor_total": 2022.00, "pagamento": "boleto"},
    "p03": {"numero_pedido": "PC-10233", "data": "2026-03-05", "uf": "MG", "itens": 2, "valor_total": 647.20, "pagamento": "cartao"},
    "p04": {"numero_pedido": "PC-10234", "data": "2026-03-09", "uf": "PR", "itens": 2, "valor_total": 285.90, "pagamento": "pix"},
    "p05": {"numero_pedido": "PC-10235", "data": "2026-03-12", "uf": "RN", "itens": 3, "valor_total": 2181.00, "pagamento": "a_prazo"},
    "p06": {"numero_pedido": "PC-10236", "data": "2026-03-16", "uf": "PE", "itens": 2, "valor_total": 197.70, "pagamento": "boleto"},
    "p07": {"numero_pedido": "PC-10237", "data": "2026-03-18", "uf": "BA", "itens": 2, "valor_total": 620.00, "pagamento": "cartao"},
    "p08": {"numero_pedido": "PC-10238", "data": "2026-03-20", "uf": "GO", "itens": 3, "valor_total": 1678.90, "pagamento": "a_prazo"},
}
