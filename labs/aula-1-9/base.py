"""Aula 1.9: a base de conhecimento da Loja Aurora (fictícia) e as perguntas do lab.

Rodar a partir da pasta labs (missão 1):
    uv run aula-1-9/base.py

Grava os 9 documentos em dados/curso.duckdb, tabela lab.documentos (recriada a cada execução).
Não edite os dados: o busca.py, o rag.py e os testes usam estes mesmos documentos e perguntas.
"""
import sys
from pathlib import Path

import duckdb

BANCO = Path(__file__).resolve().parents[2] / "dados" / "curso.duckdb"

# ---------- base de conhecimento: políticas da Loja Aurora (empresa fictícia) ----------
DOCUMENTOS = [
    ("d01", "Trocas e devoluções",
     "Você pode devolver qualquer produto em até 45 dias corridos após o recebimento, sem precisar justificar. "
     "O produto deve voltar com todos os acessórios. A coleta é gratuita e o reembolso sai em até 7 dias úteis "
     "depois que o item chega ao nosso centro de distribuição."),
    ("d02", "Frete e prazos de entrega",
     "O frete é grátis para compras acima de R$ 249 em todo o Brasil. Abaixo desse valor, o frete é calculado "
     "pelo CEP no carrinho. Capitais recebem em até 4 dias úteis; demais cidades, em até 9 dias úteis. "
     "O código de rastreio chega por e-mail assim que o pedido é despachado."),
    ("d03", "Formas de pagamento e parcelamento",
     "Aceitamos cartão de crédito, Pix e boleto. No cartão, compras acima de R$ 400 podem ser parceladas em até "
     "8x sem juros; abaixo disso, em até 3x sem juros. O Pix tem 5% de desconto e é aprovado na hora. "
     "O boleto vence em 2 dias úteis."),
    ("d04", "Garantia",
     "Todos os produtos têm a garantia legal de 90 dias, além da garantia do fabricante. Para eletrodomésticos "
     "e eletrônicos, oferecemos garantia estendida opcional de 18 meses, contratada no momento da compra. "
     "Para acionar a garantia, abra um chamado na área Meus Pedidos com fotos ou vídeo do defeito."),
    ("d05", "Programa de fidelidade Aurora+",
     "A cada R$ 2 em compras você ganha 1 ponto no programa Aurora+. Com 300 pontos você troca por R$ 15 de "
     "desconto na próxima compra. Os pontos expiram em 12 meses e não valem para compras pagas com boleto."),
    ("d06", "Cancelamento de pedido",
     "Pedidos podem ser cancelados sem custo até o despacho, direto na área Meus Pedidos. Depois do despacho, "
     "recuse a entrega ou siga a política de devolução. O estorno no cartão aparece em até duas faturas, "
     "conforme a administradora."),
    ("d07", "Atendimento",
     "O atendimento funciona de segunda a sábado, das 8h às 21h30, por chat, WhatsApp e telefone. Aos domingos "
     "e feriados, só o chat fica disponível, das 9h às 15h. O tempo médio de resposta no chat é de 4 minutos."),
    ("d08", "Privacidade e dados pessoais",
     "Usamos seus dados apenas para processar pedidos, prevenir fraudes e, com sua autorização, enviar ofertas. "
     "Você pode solicitar a exclusão dos seus dados pelo formulário Privacidade no site; a solicitação é "
     "atendida em até 15 dias, conforme a LGPD."),
    ("d09", "Retirada em loja física",
     "Compras feitas no site podem ser retiradas sem custo em uma das 12 lojas físicas da rede. A retirada fica "
     "liberada 2 horas após a confirmação do pagamento, e o pedido aguarda por até 10 dias. "
     "Leve um documento com foto."),
]

# ---------- perguntas para testar a busca (o documento esperado deve estar no top 3) ----------
# "sem_sobreposicao": a pergunta não tem nenhuma palavra em comum com o documento certo.
# Ela fica fora do recall@3: serve para você ver onde a busca por palavras falha.
PERGUNTAS_BUSCA = [
    ("b1", "Qual é o prazo para devolver um produto?", "d01", False),
    ("b2", "A partir de quanto o frete sai grátis?", "d02", False),
    ("b3", "Pix tem desconto?", "d03", False),
    ("b4", "Como acionar a garantia de um eletrodoméstico com defeito?", "d04", False),
    ("b5", "Quantos pontos preciso juntar no Aurora+?", "d05", False),
    ("b6", "Consigo cancelar o pedido depois de pagar?", "d06", False),
    ("b7", "Qual o horário do atendimento no domingo?", "d07", False),
    ("b8", "Como peço a exclusão dos meus dados pessoais?", "d08", False),
    ("b9", "Posso retirar a compra numa loja física?", "d09", False),
    ("b10", "Dá para dividir em prestações?", "d03", True),
]

# ---------- perguntas do mini-RAG ----------
# (id, pergunta, documento esperado, regex do fato esperado). None = a resposta não está na base.
PERGUNTAS_RAG = [
    ("r1", "Comprei um fone há 40 dias. Ainda posso devolver?", "d01", r"45"),
    ("r2", "Uma compra de R$ 500 no cartão pode ser parcelada em quantas vezes sem juros?", "d03", r"\b8\s*(x|vezes)"),
    ("r3", "Quantos pontos do Aurora+ eu preciso para ter R$ 15 de desconto?", "d05", r"300"),
    ("r4", "Até que horas o atendimento funciona num sábado?", "d07", r"21\s*(h|:)\s*30"),
    ("r5", "A Loja Aurora vende cartão-presente?", None, None),
]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(BANCO))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS lab")
        con.execute("CREATE OR REPLACE TABLE lab.documentos (doc_id VARCHAR PRIMARY KEY, titulo VARCHAR, texto VARCHAR)")
        con.executemany("INSERT INTO lab.documentos VALUES (?, ?, ?)", DOCUMENTOS)
        n = con.execute("SELECT count(*) FROM lab.documentos").fetchone()[0]
    finally:
        con.close()
    print(f"{n} documentos gravados em lab.documentos ({BANCO}).")
    print("Próximo passo: missão 2 do LAB.md (busca.py).")


if __name__ == "__main__":
    main()
