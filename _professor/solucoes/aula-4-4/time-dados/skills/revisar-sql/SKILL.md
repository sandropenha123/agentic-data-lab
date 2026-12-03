---
description: Revisa os arquivos SQL indicados com o subagente revisor-sql do time e resume o parecer
argument-hint: "[arquivos ou pasta]"
disable-model-invocation: true
---

Revise as consultas SQL em: $ARGUMENTS

1. Se nada foi indicado, procure arquivos .sql na pasta atual.
2. Delegue a revisão ao subagente `time-dados:revisor-sql`, passando a lista de arquivos.
3. Não execute as consultas nem altere os arquivos.
4. Devolva a tabela de problemas do revisor, agrupada por arquivo, e o veredito de cada arquivo.
