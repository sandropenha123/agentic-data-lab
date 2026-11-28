"""Gera lab.rag SINTÉTICA (sem chamar o Claude) rodando o rag.py com um falso chamar_claude."""
import asyncio, random, sys
from pathlib import Path
LAB = Path(sys.argv[1]); sys.path.insert(0, str(LAB))
import rag

SEM = {
 "r1": "Não tenho acesso às políticas da Loja Aurora. Em compras online, o Código de Defesa do Consumidor garante 7 dias para desistir; depois disso, depende da política da loja.",
 "r2": "Depende da loja e da bandeira do cartão. Muitas lojas parcelam em até 10x sem juros, mas confirme no carrinho da Loja Aurora.",
 "r3": "Não sei as regras do programa Aurora+. Consulte o regulamento no site da loja.",
 "r4": "Não tenho essa informação. Lojas costumam atender aos sábados das 9h às 18h, mas confirme no site.",
 "r5": "Sim, muitas lojas vendem cartão-presente; verifique no site da Loja Aurora.",
}
COM = {
 "r1": "Sim. A Loja Aurora aceita devoluções em até 45 dias corridos após o recebimento, sem justificativa [d01]. Como você comprou há 40 dias, ainda está no prazo [d01].",
 "r2": "Compras acima de R$ 400 no cartão podem ser parceladas em até 8x sem juros [d03]. Uma compra de R$ 500, portanto, sai em até 8x sem juros [d03].",
 "r3": "Você precisa de 300 pontos do Aurora+ para trocar por R$ 15 de desconto [d05].",
 "r4": "Aos sábados, o atendimento funciona das 8h às 21h30, por chat, WhatsApp e telefone [d07].",
 "r5": "Não consta nos documentos.",
}
rnd = random.Random(42)
async def falso(prompt):
    pid = next(p for p, perg, _, _ in rag.PERGUNTAS_RAG if perg in prompt)
    texto = (COM if "<documents>" in prompt else SEM)[pid]
    uso = {"input_tokens": 4 + rnd.randint(0, 5), "cache_creation_input_tokens": rnd.randint(0, 600),
           "cache_read_input_tokens": 14000 + len(prompt) // 3, "output_tokens": 40 + rnd.randint(0, 50)}
    return texto, uso, 1800 + rnd.randint(0, 1500), False
rag.chamar_claude = falso
asyncio.run(rag.main())
