"""Aula 1.7: o conjunto rotulado e os utilitários do lab. Não edite: os testes usam estes dados.

24 mensagens fictícias de clientes da Loja Aurora (uma loja online), cada uma com a categoria certa.
Metade é de desenvolvimento (dev), onde você compara e ajusta os prompts; a outra metade é de teste,
que você só usa para medir a versão escolhida no dev.
"""
import hashlib

CATEGORIAS = ["entrega", "pagamento", "troca", "produto", "cadastro"]

MENSAGENS = [
    # ---------- dev ----------
    {"id": "m01", "conjunto": "dev", "rotulo": "entrega",
     "texto": "Meu pedido 4471 era para ter chegado ontem e o rastreio parou em Curitiba."},
    {"id": "m02", "conjunto": "dev", "rotulo": "pagamento",
     "texto": "Fui pagar no pix e o aplicativo cobrou duas vezes o mesmo valor."},
    {"id": "m03", "conjunto": "dev", "rotulo": "troca",
     "texto": "A calça veio num tamanho menor do que pedi. Como faço para trocar?"},
    {"id": "m04", "conjunto": "dev", "rotulo": "produto",
     "texto": "Essa panela pode ir ao forno?"},
    {"id": "m05", "conjunto": "dev", "rotulo": "cadastro",
     "texto": "Não consigo entrar na minha conta: diz que a senha está errada mesmo depois de redefinir."},
    {"id": "m06", "conjunto": "dev", "rotulo": "troca",
     "texto": "O tênis chegou com a sola descolando. Quero devolver e receber o dinheiro de volta."},
    {"id": "m07", "conjunto": "dev", "rotulo": "entrega",
     "texto": "Mudei de endereço depois da compra. Ainda dá para alterar o local de entrega?"},
    {"id": "m08", "conjunto": "dev", "rotulo": "pagamento",
     "texto": "O boleto venceu ontem. Consigo gerar outro sem multa?"},
    {"id": "m09", "conjunto": "dev", "rotulo": "produto",
     "texto": "A cafeteira faz um barulho estranho quando aquece. Isso é normal?"},
    {"id": "m10", "conjunto": "dev", "rotulo": "cadastro",
     "texto": "Quero apagar meus dados e excluir meu cadastro da loja."},
    {"id": "m11", "conjunto": "dev", "rotulo": "troca",
     "texto": "Pedi a troca da camiseta há duas semanas e até agora ninguém veio buscar."},
    {"id": "m12", "conjunto": "dev", "rotulo": "pagamento",
     "texto": "O cartão foi recusado três vezes, mas o banco diz que está tudo certo."},
    # ---------- teste ----------
    {"id": "m13", "conjunto": "teste", "rotulo": "entrega",
     "texto": "O entregador marcou como entregue, mas não recebi nada."},
    {"id": "m14", "conjunto": "teste", "rotulo": "pagamento",
     "texto": "Fui cobrado pelo frete, mas o site dizia frete grátis acima de 200 reais."},
    {"id": "m15", "conjunto": "teste", "rotulo": "troca",
     "texto": "Comprei o vestido para uma festa e não serviu. Posso devolver?"},
    {"id": "m16", "conjunto": "teste", "rotulo": "produto",
     "texto": "Qual é a voltagem do liquidificador modelo LX-300?"},
    {"id": "m17", "conjunto": "teste", "rotulo": "cadastro",
     "texto": "Troquei de celular e não recebo mais o código de verificação por SMS para entrar."},
    {"id": "m18", "conjunto": "teste", "rotulo": "produto",
     "texto": "A mochila rasgou na primeira semana de uso. Isso tem garantia?"},
    {"id": "m19", "conjunto": "teste", "rotulo": "entrega",
     "texto": "Meu pedido está parado em 'em separação' há cinco dias."},
    {"id": "m20", "conjunto": "teste", "rotulo": "pagamento",
     "texto": "O estorno da compra cancelada ainda não apareceu na fatura do cartão."},
    {"id": "m21", "conjunto": "teste", "rotulo": "cadastro",
     "texto": "Quero mudar o e-mail cadastrado na minha conta."},
    {"id": "m22", "conjunto": "teste", "rotulo": "produto",
     "texto": "O fone veio sem o cabo USB que aparece na foto do anúncio."},
    {"id": "m23", "conjunto": "teste", "rotulo": "troca",
     "texto": "Recebi o micro-ondas, mas quero trocar por outro modelo maior."},
    {"id": "m24", "conjunto": "teste", "rotulo": "pagamento",
     "texto": "Paguei com dois cartões e só um aparece no pedido."},
]

GABARITO = {m["id"]: m["rotulo"] for m in MENSAGENS}


def do_conjunto(nome: str) -> list[dict]:
    """As mensagens de um conjunto ("dev" ou "teste"), na ordem dos ids."""
    return [m for m in MENSAGENS if m["conjunto"] == nome]


def montar_lote(mensagens: list[dict]) -> str:
    """O bloco que substitui {mensagens} no prompt: uma tag <mensagem> por mensagem, com o id."""
    return "\n".join(f'<mensagem id="{m["id"]}">{m["texto"]}</mensagem>' for m in mensagens)


def dividir_prompt(texto: str) -> tuple[str | None, str]:
    """Separa o arquivo de prompt em (prompt de sistema, prompt do usuário).

    Se o arquivo começa com uma linha "### sistema", o que vem até a linha "### usuario" é o prompt de
    sistema, e o resto é o prompt do usuário. Sem "### sistema", não há prompt de sistema (None).
    """
    linhas = texto.strip().splitlines()
    if not linhas or linhas[0].strip().lower() != "### sistema":
        return None, texto.strip()
    try:
        fim = next(i for i, l in enumerate(linhas) if l.strip().lower() == "### usuario")
    except StopIteration:
        return "\n".join(linhas[1:]).strip(), ""
    return "\n".join(linhas[1:fim]).strip(), "\n".join(linhas[fim + 1:]).strip()


def impressao(texto: str) -> str:
    """Impressão digital de um prompt (12 primeiros dígitos do SHA-256): muda se qualquer caractere mudar."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]
