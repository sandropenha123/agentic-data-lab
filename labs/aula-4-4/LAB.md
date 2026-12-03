# Lab da Aula 4.4: o plugin do time de dados

Você vai montar o plugin `time-dados`: um subagente revisor de SQL, um comando que o chama, uma trava que bloqueia escrita em produção e uma trilha de auditoria. Os hooks são scripts Python que você testa offline, mandando JSON pela entrada padrão, como o Claude Code faz. No fim, o plugin roda de verdade pelo Agent SDK. Tempo estimado: 1h30.

Arquivos da pasta `labs/aula-4-4`:

| Arquivo | O que é | Você edita? |
|---|---|---|
| `time-dados/scripts/trava_producao.py` | Hook `PreToolUse`: bloqueia escrita em produção | **Sim** (missão 4) |
| `time-dados/scripts/auditoria.py` | Hook `PostToolUse`: uma linha JSONL por ferramenta executada | **Sim** (missão 4) |
| `time-dados/.claude-plugin/plugin.json` | O manifesto do plugin | **Você cria** (missão 1) |
| `time-dados/agents/revisor-sql.md` | O subagente revisor | **Você cria** (missão 2) |
| `time-dados/skills/revisar-sql/SKILL.md` | O comando `/time-dados:revisar-sql` | **Você cria** (missão 2) |
| `time-dados/hooks/hooks.json` | Liga os dois scripts aos eventos | **Você cria** (missão 3) |
| `simular_hook.py` | Roda os seus hooks sem o Claude Code, com eventos de exemplo | Não |
| `rodar_com_sdk.py` | Roda o plugin de verdade pelo Agent SDK (2 consultas ao Haiku) | Não |
| `sandbox/` | Três consultas `.sql` com defeitos plantados e um `dbcli.py` fictício que só imprime | Não |
| `RELATORIO.md` | As suas conclusões | **Você cria** (missão 6) |

## Missões

1. **Estrutura e manifesto.** Dentro de `time-dados/` (a pasta `scripts/` já existe), crie `.claude-plugin/plugin.json` com `name` igual a `time-dados`, `version` no formato `0.1.0`, `description` e `author` (um objeto com `name`). Crie também as pastas `agents/`, `skills/revisar-sql/` e `hooks/`. Só o `plugin.json` vai dentro de `.claude-plugin/`; o resto fica na raiz do plugin. Seção 12 do texto.
   ```powershell
   cd E:\Curso-IA\labs
   uv run pytest aula-4-4 -k manifesto
   claude plugin validate aula-4-4/time-dados
   ```

2. **Subagente e comando.** Duas peças, ambas em Markdown com frontmatter:
   - `agents/revisor-sql.md`: `name`, `description` (diga o que ele faz e quando usá-lo), `tools` só com ferramentas de leitura, `model` e, no corpo, o prompt de sistema: um checklist que cubra junções, filtros de período, agregação, nulos, custo e escrita, e um formato fixo de resposta que termina em `Veredito: ...`. Seções 3 a 5 do texto.
   - `skills/revisar-sql/SKILL.md`: o comando que o time digita. Só o time o dispara (não o Claude), recebe os arquivos em `$ARGUMENTS` e delega ao subagente `revisor-sql`.

   Cada consulta em `sandbox/consultas/` tem defeitos plantados. O parecer do revisor deve achá-los; você confere isso na missão 5.
   ```powershell
   uv run pytest aula-4-4 -k "subagente or comando"
   ```

3. **Os hooks.** Em `hooks/hooks.json`, ligue `trava_producao.py` ao evento `PreToolUse` e `auditoria.py` ao `PostToolUse`. Restrinja o matcher da trava às ferramentas que escrevem, use `${CLAUDE_PLUGIN_ROOT}` nos caminhos (nunca um caminho da sua máquina) e escolha entre a forma exec (`command` com `args`) e a forma shell. Seções 8 e 12.
   ```powershell
   uv run pytest aula-4-4 -k hooks
   ```

4. **A trava e a auditoria.** Complete as funções vazias dos dois scripts, seguindo os docstrings. A trava decide `deny` para escrita em produção, `ask` para `DROP` e `TRUNCATE` em qualquer alvo e nada para o resto; e falha **fechada**. A auditoria mascara segredos, resume, acrescenta uma linha por chamada e falha **aberta**. Seções 9 a 11.
   ```powershell
   uv run aula-4-4/simular_hook.py
   uv run pytest aula-4-4 -k "trava or auditoria"
   ```
   O `simular_hook.py` mostra, para cada evento de exemplo, o código de saída e a decisão. Os testes conferem os 9 casos do time, as tentativas de contornar a trava com aspas e traços, os falsos positivos (`updated_at`, `is_deleted`, `produto`), a falha fechada, o mascaramento antes do corte e o arquivo que só cresce.

5. **Rode de verdade.** Agora o plugin trabalha com o Claude: duas consultas ao Haiku, pela sua assinatura (uns 2 a 4 minutos). A primeira pede a revisão das três consultas ao subagente; a segunda pede um `DELETE` em produção (num cliente fictício que só imprime) e um `SELECT` em homologação.
   ```powershell
   uv run aula-4-4/rodar_com_sdk.py
   ```
   O resumo vai para `lab.a44_execucoes` e a auditoria do seu hook para `dados/auditoria_aula44.jsonl`. Se o plugin não carregar, o script avisa; rode `claude plugin validate aula-4-4/time-dados`.

   Para ver ao vivo, abra o Claude Code com o plugin: `cd aula-4-4/sandbox` e `claude --plugin-dir ../time-dados`. Rode `/time-dados:revisar-sql consultas/` e peça o `DELETE` em produção do `dbcli.py`.

6. **Relatório.** Escreva `labs/aula-4-4/RELATORIO.md` com três seções:
   - `## Plugin`: o que cada peça faz e por que as suas escolhas (ferramentas do subagente, modelo, quem dispara o comando);
   - `## Hooks`: como cada script decide, por que a trava falha fechada e a auditoria falha aberta, e ao menos duas brechas da trava que você consegue explicar;
   - `## Execução real`: os números da sua execução (ferramentas, subagente usado, bloqueio visto, turnos, tokens, custo), o que a auditoria registrou e o que ela não registrou (e por quê).

   Depois:
   ```powershell
   uv run pytest aula-4-4
   ```
   E, no Claude Code: **corrige a aula 4.4**.

## Desafio extra (não vale nota)

O `PostToolUse` não dispara para uma chamada bloqueada, então a auditoria não vê as tentativas barradas. Faça a própria trava gravar uma linha na trilha (com `"evento": "Bloqueado"`) sempre que devolver `deny`, reaproveitando `montar_registro` e `gravar` do `auditoria.py`. Cuide para que um erro de gravação nunca mude a decisão.

## Como a nota do lab é calculada

| Parte | Peso | Quem avalia |
|---|---|---|
| Testes automáticos (`uv run pytest aula-4-4`) | 70% | pytest |
| Análise do código, do plugin e do relatório | 30% | o Claude, com os critérios abaixo |

## Análise do Claude (30%)

1. **Hooks:** os scripts são claros e pequenos; a escolha entre falha fechada e aberta está justificada; o código não limpa aspas nem comentários antes de procurar os verbos; as brechas conhecidas aparecem no relatório.
2. **Plugin e subagente:** `description` específica (o que faz e quando usar), `tools` mínimas, prompt com checklist e formato fixo; comando que só delega; nada de caminho absoluto nem de campos que o plugin ignora.
3. **Execução real:** o relatório usa os números medidos (turnos, tokens, custo, linhas da auditoria), explica por que o `DELETE` não aparece na auditoria e relaciona a conta do subagente com o que o texto diz sobre `usage` e `model_usage`.
