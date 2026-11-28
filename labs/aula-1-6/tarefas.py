"""Aula 1.6: as 10 tarefas rotuladas do mini-benchmark. Não edite: os testes usam estas tarefas.

Três tipos, todos com dados fictícios da Loja Aurora:
- classificacao: um chamado do time de dados vira uma das CATEGORIAS;
- extracao: um e-mail de fornecedor vira um JSON com pedido, valor e data de entrega;
- conta: uma pergunta com números pede um único número como resposta.

Cada tarefa tem: id, tipo, prompt (exatamente o que vai para o modelo) e gabarito.
"""

CATEGORIAS = ["acesso", "qualidade", "pipeline", "relatorio"]

_CLASSIFICAR = (
    "Classifique o chamado abaixo, aberto para o time de dados da Loja Aurora, em exatamente uma destas "
    "categorias: acesso (permissão, login, conta), qualidade (dado errado, duplicado ou faltando), "
    "pipeline (carga, job ou atualização que falhou ou atrasou), relatorio (pedido de relatório ou painel novo). "
    "Responda só com o nome da categoria, em minúsculas e sem acento.\n\nChamado: "
)

_EXTRAIR = (
    "Extraia do e-mail abaixo três campos: pedido (o código do pedido, como texto), valor (o valor total em reais, "
    "como número) e data_entrega (a data de entrega que vale, no formato AAAA-MM-DD). Responda só com um objeto "
    "JSON com as chaves pedido, valor e data_entrega.\n\nE-mail: "
)

_CONTA = (
    "Responda só com o número final, usando vírgula como separador decimal e sem separador de milhar.\n\n"
)

TAREFAS = [
    {"id": "cls-1", "tipo": "classificacao", "gabarito": "acesso",
     "prompt": _CLASSIFICAR + "Entrei ontem no time comercial e não consigo abrir o painel de metas: aparece "
                              "'permissão negada' para o meu usuário."},
    {"id": "cls-2", "tipo": "classificacao", "gabarito": "qualidade",
     "prompt": _CLASSIFICAR + "Na tabela de clientes, o mesmo CPF aparece com dois códigos de cliente diferentes, "
                              "e isso está dobrando a contagem de clientes ativos."},
    {"id": "cls-3", "tipo": "classificacao", "gabarito": "pipeline",
     "prompt": _CLASSIFICAR + "A carga noturna das vendas falhou às 3h com erro de timeout e a partição de hoje "
                              "está vazia."},
    {"id": "cls-4", "tipo": "classificacao", "gabarito": "relatorio",
     "prompt": _CLASSIFICAR + "Preciso de um painel novo com o ticket médio por loja e por mês, para a reunião "
                              "de diretoria de dezembro."},
    {"id": "ext-1", "tipo": "extracao",
     "gabarito": {"pedido": "PD-2026-0412", "valor": 1380.50, "data_entrega": "2026-12-14"},
     "prompt": _EXTRAIR + "Olá, aqui é a Papelaria Ipê. O pedido PD-2026-0412, de R$ 1.380,50, será entregue em "
                          "14/12/2026, e não mais no dia 10/12/2026 como avisamos antes."},
    {"id": "ext-2", "tipo": "extracao",
     "gabarito": {"pedido": "PD-2026-0977", "valor": 245.90, "data_entrega": "2027-01-04"},
     "prompt": _EXTRAIR + "Confirmamos o pedido número PD-2026-0977. Valor total: 245 reais e 90 centavos. "
                          "Entrega prevista para o dia 4 de janeiro de 2027."},
    {"id": "ext-3", "tipo": "extracao",
     "gabarito": {"pedido": "PD-2026-1033", "valor": 12000.00, "data_entrega": "2026-12-18"},
     "prompt": _EXTRAIR + "Segue a nota do pedido PD-2026-1033 (R$ 12.000,00, com o frete de R$ 150,00 já "
                          "incluso). A mercadoria chega na sexta-feira, 18/12/2026."},
    {"id": "cnt-1", "tipo": "conta", "gabarito": 1200.0,
     "prompt": _CONTA + "A Loja Aurora tinha 1.200 clientes ativos no fim de janeiro. Em fevereiro, entraram 150 "
                        "e saíram 90. Em março, entraram 80 e saíram 140. Quantos clientes ativos havia no fim de "
                        "março?"},
    {"id": "cnt-2", "tipo": "conta", "gabarito": 150.0,
     "prompt": _CONTA + "Pedidos da semana: P1 entregue, R$ 120,00; P2 cancelado, R$ 300,00; P3 entregue, "
                        "R$ 80,00; P4 entregue, R$ 250,00; P5 devolvido, R$ 90,00. Qual é o ticket médio, em reais, "
                        "só dos pedidos entregues?"},
    {"id": "cnt-3", "tipo": "conta", "gabarito": 30.0,
     "prompt": _CONTA + "Em novembro, a Loja Aurora teve receita bruta de R$ 50.000, descontos de R$ 2.000, custo "
                        "das mercadorias de R$ 30.000 e frete de R$ 3.600. A margem de contribuição é a receita "
                        "líquida (bruta menos descontos) menos o custo das mercadorias e o frete. Qual é a margem "
                        "de contribuição em porcentagem da receita líquida?"},
]

GABARITOS = {t["id"]: (t["tipo"], t["gabarito"]) for t in TAREFAS}
