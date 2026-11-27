"""Textos usados nas medições da Aula 1.1. Não edite: os testes usam estes mesmos textos."""

PROSA_PT = (
    "Um pipeline de dados confiável começa antes do código. Primeiro, a equipe define de onde os dados vêm, "
    "com que frequência chegam e quem responde por cada fonte. Depois, escreve contratos simples: quais colunas "
    "existem, quais podem ser nulas e quais valores são aceitos. Com isso, cada carga passa por verificações "
    "automáticas antes de chegar às tabelas que alimentam relatórios. Quando algo foge do contrato, a carga é "
    "bloqueada e o responsável é avisado, em vez de o erro aparecer semanas depois num dashboard. Esse cuidado "
    "parece burocracia no começo, mas é o que permite que agentes de IA consultem os dados sem espalhar números "
    "errados pela empresa."
)

PROSA_EN = (
    "A reliable data pipeline starts before the code. First, the team defines where the data comes from, how often "
    "it arrives and who is responsible for each source. Then it writes simple contracts: which columns exist, which "
    "can be null and which values are accepted. With that, every load goes through automatic checks before reaching "
    "the tables that feed reports. When something breaks the contract, the load is blocked and the owner is notified, "
    "instead of the error showing up weeks later in a dashboard. This care looks like bureaucracy at first, but it is "
    "what allows AI agents to query the data without spreading wrong numbers across the company."
)

SQL = """SELECT c.id_cliente, c.nome, date_trunc('month', p.dt_pedido) AS mes,
       count(*) AS qtd_pedidos, sum(p.valor_total) AS receita
FROM vendas.pedidos AS p
JOIN vendas.clientes AS c ON c.id_cliente = p.id_cliente
WHERE p.dt_pedido >= DATE '2026-01-01' AND p.status = 'ENTREGUE'
GROUP BY 1, 2, 3
HAVING sum(p.valor_total) > 1000
ORDER BY receita DESC
LIMIT 50;"""

JSON = """[
  {"id_pedido": "PD-2026-0048173", "cliente": "C-10442", "data": "2026-03-14", "valor_total": 1899.90, "status": "ENTREGUE", "itens": 3},
  {"id_pedido": "PD-2026-0048174", "cliente": "C-20917", "data": "2026-03-14", "valor_total": 249.00, "status": "EM_TRANSPORTE", "itens": 1},
  {"id_pedido": "PD-2026-0048175", "cliente": "C-10442", "data": "2026-03-15", "valor_total": 74.35, "status": "CANCELADO", "itens": 2}
]"""

NUMEROS = """mes;pedidos;receita;ticket_medio;taxa_cancelamento
2026-01;48213;1934567,89;40,13;0,0731
2026-02;45980;1871204,55;40,70;0,0698
2026-03;51377;2104983,12;40,97;0,0655
2026-04;49826;2047719,64;41,10;0,0702
2026-05;53102;2219034,77;41,79;0,0617"""

CODIGO = '''def receita_por_mes(pedidos: list[dict]) -> dict[str, float]:
    """Soma o valor dos pedidos entregues, agrupando por mês (AAAA-MM)."""
    totais: dict[str, float] = {}
    for pedido in pedidos:
        if pedido["status"] != "ENTREGUE":
            continue
        mes = pedido["data"][:7]
        totais[mes] = totais.get(mes, 0.0) + pedido["valor_total"]
    return dict(sorted(totais.items()))'''

# variante -> texto. A ordem é a da tabela do comparar.py.
TEXTOS = {
    "prosa-pt": PROSA_PT,
    "prosa-en": PROSA_EN,
    "sql": SQL,
    "json": JSON,
    "numeros": NUMEROS,
    "codigo": CODIGO,
}
