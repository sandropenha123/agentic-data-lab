"""Aula 4.1, missão 5: roda o agente nas 6 perguntas do lab e grava o trace no DuckDB.

Para cada pergunta: monta as opções (agente.montar_opcoes), roda (agente.rodar_pergunta), mostra
cada passo ao vivo e grava com registro.gravar_execucao em lab.a41_execucoes e lab.a41_trace.

Duas conexões, de propósito: o agente enxerga o banco por uma conexão SOMENTE LEITURA (se uma ferramenta
tivesse um bug, ela não conseguiria alterar nada); quem grava o trace é este script, depois, com outra conexão.

A pergunta p6 é a p1 com max_turns=1, de propósito: ela precisa terminar em error_max_turns,
para você ver como o SDK avisa que o limite estourou.

Custo: 6 execuções no Haiku, cerca de 15 a 25 chamadas ao modelo no total, dentro da sua assinatura.

Rodar a partir da pasta labs:
    uv run aula-4-1/rodar_lab.py            # as 6 perguntas
    uv run aula-4-1/rodar_lab.py p2 p4      # só algumas (regrava só essas)
"""
import asyncio
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import agente  # noqa: E402
import registro  # noqa: E402

BANCO = AQUI.parents[1] / "dados" / "curso.duckdb"

PERGUNTAS = {
    "p1": ("Como evoluiu a nossa participação de mercado em suco no Nordeste mês a mês? "
           "Em que mês ela mudou de patamar?", 8),
    "p2": ("Compare o nosso preço de suco no Nordeste com o dos concorrentes em fevereiro e em março de 2026. "
           "O que mudou?", 8),
    "p3": ("A receita de junho de 2026 caiu em relação a dezembro de 2025 em todas as regiões. "
           "Isso é problema de mercado ou só sazonalidade?", 8),
    "p4": ("Como estamos em refrigerantes no Sul?", 8),
    "p5": ("Qual será o preço do suco da Tropik no Nordeste em dezembro de 2027?", 8),
    "p6": ("Como evoluiu a nossa participação de mercado em suco no Nordeste mês a mês? "
           "Em que mês ela mudou de patamar?", 1),
}


def tabelas_que_faltam() -> list[str]:
    con = duckdb.connect(str(BANCO), read_only=True)
    try:
        return [t for t in ("a41_produtos", "a41_vendas", "a41_mercado", "a41_precos") if not con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema='lab' AND table_name=?", [t]).fetchone()[0]]
    finally:
        con.close()


async def main(ids: list[str]) -> None:
    if not BANCO.exists() or tabelas_que_faltam():
        sys.exit("Faltam as tabelas do mercado. Rode antes: uv run aula-4-1/gerar_mercado.py")
    for id_ in ids:
        pergunta, max_turns = PERGUNTAS[id_]
        print(f"\n=== {id_} (max_turns={max_turns}) {pergunta}")
        leitura = duckdb.connect(str(BANCO), read_only=True)  # a conexão do agente: só lê
        try:
            opcoes = agente.montar_opcoes(leitura, max_turns=max_turns)
            eventos, segundos = await agente.rodar_pergunta(pergunta, opcoes)
        finally:
            leitura.close()
        escrita = duckdb.connect(str(BANCO))  # a conexão do runner: grava o trace
        try:
            registro.gravar_execucao(escrita, id_, pergunta, eventos, segundos, modelo=agente.MODELO)
        finally:
            escrita.close()
        r = registro.resumir(eventos)
        print(f"--- {id_}: {r['subtipo']} · {r['chamadas']} chamadas · {r['turnos']} turnos · "
              f"US$ {r['custo_usd']:.4f} · {segundos:.1f} s")
        if r["resposta"]:
            print(r["resposta"])
    print("\nTrace gravado em lab.a41_execucoes e lab.a41_trace. Próximo passo: missão 6 (relatório).")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    escolhidos = sys.argv[1:] or list(PERGUNTAS)
    invalidos = [i for i in escolhidos if i not in PERGUNTAS]
    if invalidos:
        sys.exit(f"Perguntas inexistentes: {invalidos}. Use: {', '.join(PERGUNTAS)}")
    asyncio.run(main(escolhidos))
