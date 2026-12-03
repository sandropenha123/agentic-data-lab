# Relatório da Aula 2.2 (exemplo de referência, com números sintéticos)

## Os padrões

Implementei as cinco funções dos padrões, assíncronas, recebendo o LLM por parâmetro. O erro que mais me custou foi o do
encadeamento: usei `str.format` no prompt e a etapa de extração, que tem um exemplo de JSON com chaves literais,
quebrou com KeyError. Passei a trocar o marcador com `str.replace`. Na paralelização, a primeira versão tinha um
`await` dentro do `for` e o teste de tempo mostrou 1,2 s onde esperava 0,2 s: troquei por `asyncio.gather` e
acrescentei o `Semaphore` para o limite. No avaliador-otimizador, devolvo o rascunho de maior nota, e não o último,
porque a terceira versão do teste caiu de nota em relação à segunda.

## Medições

Foram 23 chamadas. O encadeamento fez 3 chamadas em 6,4 s (a soma dos tempos, já que as etapas esperam uma pela
outra). O roteamento fez 6 chamadas, uma classificação e uma resposta por ocorrência, e levou cerca de 9 s: o
classificador custa 1,2 s a mais em cada ocorrência. A paralelização fez 5 chamadas que somam 12,9 s mas levaram 5,1 s no
relógio, com no máximo 3 simultâneas: ganho de 2,5 vezes, e não de 5, por causa do limite. A votação fez 3 chamadas
em cerca de 1,9 s, quase o tempo de uma só. O avaliador-otimizador precisou de 2 iterações (4 chamadas) e a nota
subiu de 6 para 9. O custo total no Haiku ficou na casa de décimos de centavo de dólar.

## Decisão

Relatório semanal com os mesmos dez números: workflow, porque os passos são fixos e o cálculo é SQL; o LLM só
redige. Investigar por que a margem caiu: agente (ou orquestrador-trabalhadores), porque o número de consultas
não é previsível. Triagem de 50 mil chamados: roteamento com Haiku, porque o volume é alto e o formato é fixo, e uma
chamada única já resolve; a rota padrão cobre o que o classificador não reconhece.
