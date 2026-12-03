# Relatório da Aula 4.4 (exemplo de referência)

Os números abaixo são ilustrativos: foram gerados na validação do lab, sem chamar o modelo. No seu relatório, use os que saíram na sua execução (tabela `lab.a44_execucoes` e arquivo `dados/auditoria_aula44.jsonl`).

## Plugin

O plugin `time-dados` tem manifesto (`.claude-plugin/plugin.json`, versão 0.1.0), um subagente (`agents/revisor-sql.md`), um comando (`skills/revisar-sql/SKILL.md`), os hooks (`hooks/hooks.json`) e dois scripts Python. Só o `plugin.json` fica dentro de `.claude-plugin/`; o resto fica na raiz, ao lado dela.

O subagente `revisor-sql` tem `tools: Read, Grep, Glob`, porque um revisor só precisa ler. Sem o campo `tools`, ele herdaria todas as ferramentas, inclusive `Bash`, `Write` e `Edit`. Escolhi `model: haiku`: a revisão é leitura e checklist, e o Haiku 5.5 custa uma fração do Sonnet 5.5 por token (US$ 0,10 contra US$ 2 por milhão na entrada). A `description` diz o que ele faz e quando usá-lo, e é ela que faz o Claude delegar sem ser mandado.

O comando recebe os arquivos em `$ARGUMENTS` e só delega ao subagente. Tem `disable-model-invocation: true`: quem dispara é o time, com `/time-dados:revisar-sql`, e não o Claude por conta própria. O prefixo `time-dados:` vem do `name` do manifesto, e é ele que evita colisão com comandos de outros plugins.

## Hooks

`hooks.json` liga dois scripts, ambos em forma exec (`"command": "uv"` com `args`), com `${CLAUDE_PLUGIN_ROOT}` no caminho, e nenhum caminho da minha máquina:

- `trava_producao.py` em `PreToolUse`, com matcher `Bash|Write|Edit`, e `onFailure: block`. Não roda em `Read`, `Grep` nem `Glob`, que não escrevem em banco. Decide `deny` para escrita em produção, `ask` para `DROP` e `TRUNCATE` em qualquer ambiente, e nada para o resto.
- `auditoria.py` em `PostToolUse`, com matcher `*`: uma linha JSONL por ferramenta executada, com o segredo mascarado.

A trava falha fechada (código 2 com entrada ilegível ou erro interno) e a auditoria falha aberta (código 0 com aviso no stderr). A razão: trava que falha e deixa passar não protege nada; auditoria que falha e para o trabalho cria um incidente maior que o problema que ela observa. Um exemplo de bug que quase passou: uma exceção solta sai com código 1, e o código 1 não bloqueia.

Brechas que conheço: a trava lê o texto do comando, e não o que ele executa. `bash -c "$(base64 -d ...)"`, um `.sql` já salvo e executado por um script, ou `python -c` montando o SQL em partes escapam dela. Também há falso positivo, de propósito: um `SELECT` com a palavra `DELETE` num literal é bloqueado em produção. A defesa de verdade é a credencial: o usuário de banco do agente em produção deve ser só de leitura, e a trava é a segunda camada.

## Execução real

Na execução de `rodar_com_sdk.py`, o plugin carregou nas duas tarefas (`plugin_carregado` verdadeiro). Resultados:

| Tarefa | Ferramentas | Subagente | Bloqueio visto | Turnos | Tokens (entrada / saída) | Custo estimado |
|---|---|---|---|---|---|---|
| revisao | Glob, Agent, Read, Read, Read | sim | não | 6 | 63.110 / 2.350 | US$ 0,031 |
| trava | Bash, Bash | não se aplica | sim | 4 | 34.180 / 610 | US$ 0,012 |

Na revisão, o Claude chamou `Agent` com `time-dados:revisor-sql` e os três `Read` apareceram no fluxo com o contexto do subagente. A contagem de tokens vem de `model_usage`, porque o campo `usage` da mensagem de resultado cobre só o agente principal e subestimaria o gasto do subagente. Na tarefa `trava`, o `DELETE` em produção voltou com o texto `BLOQUEADO`, o Claude não tentou contornar e relatou o bloqueio; o `SELECT` em homologação executou.

A auditoria registrou 6 linhas: cinco da tarefa `revisao` (as três leituras aparecem com `agente` igual a `time-dados:revisor-sql`) e uma da tarefa `trava` (o `SELECT` em homologação). O `DELETE` não aparece: o `PostToolUse` só dispara depois que a ferramenta executa, e a chamada foi bloqueada antes. Para registrar também as tentativas barradas, a própria trava teria de gravar uma linha ao negar (desafio extra).
