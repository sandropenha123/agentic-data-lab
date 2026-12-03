# Relatório da Aula 2.1 (exemplo de referência, com números sintéticos)

## Ferramentas

As duas ferramentas validam tudo antes de tocar no banco: chaves desconhecidas, datas fora do formato,
regiões e categorias fora da lista e limites fora de 1 a 50 viram ErroFerramenta com uma mensagem que diz
o que corrigir. O SQL usa parâmetros e uma lista branca de agrupamentos, então nada que o modelo escreva vira SQL.
O caso que mais me pegou foi a data final: com `< fim` eu perdia o último dia do trimestre.

## O loop

O loop manual anexa a resposta do assistente sem mexer, executa cada tool_use em ordem e devolve todos os
tool_result numa única mensagem do usuário. Erros viram is_error e o loop segue. No max_turnos, os pedidos do
último turno não são executados. Somando os tokens, vi que a entrada do terceiro turno já carregava os dois
resultados anteriores: a conta cresce a cada volta.

## Execução real

Foram 4 chamadas de ferramenta nas 3 perguntas, 2 turnos em cada pergunta e uma chamada com erro (C0420 não
existe): o modelo leu a mensagem e explicou que o cliente não existe. A entrada somou cerca de 22 mil tokens por
pergunta, quase tudo cache do prompt de sistema do Claude Code, e a saída ficou entre 260 e 340 tokens.
