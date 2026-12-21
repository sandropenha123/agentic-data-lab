# Agentic Data Lab

**Um laboratório aberto para aprender a construir agentes de IA que trabalham com dados, do zero ao deploy, com Claude Code.**

Por Sandro Penha · [Abrir o curso no navegador](https://sandropenha123.github.io/agentic-data-lab/)

O curso tem 13 módulos e 80 aulas, cerca de 240 horas. Cada aula tem:
- vídeo-aula desenhada à mão, narrada pelo navegador;
- leitura longa com exemplos resolvidos e código;
- quiz com feedback por tópico;
- lab em que você constrói algo de verdade. O próprio Claude Code testa, corrige e dá a nota.

As aulas são publicadas à medida que ficam prontas. O portal mostra quais já estão disponíveis.

---

## Sumário

1. [Como o curso funciona](#1-como-o-curso-funciona)
2. [Duas formas de usar](#2-duas-formas-de-usar)
3. [Instalação do zero](#3-instalação-do-zero)
4. [Seu primeiro dia: a Aula 0](#4-seu-primeiro-dia-a-aula-0)
5. [O ciclo de cada aula](#5-o-ciclo-de-cada-aula)
6. [O professor no Claude Code](#6-o-professor-no-claude-code)
7. [Custos, limites e privacidade](#7-custos-limites-e-privacidade)
8. [Estrutura do repositório](#8-estrutura-do-repositório)
9. [Problemas comuns](#9-problemas-comuns)
10. [Para quem quer criar ou revisar aulas](#10-para-quem-quer-criar-ou-revisar-aulas)
11. [Uso do conteúdo](#11-uso-do-conteúdo)

---

## 1. Como o curso funciona

| Peça | O que é | Onde fica |
|---|---|---|
| **Portal** | Uma página única com a trilha, os vídeos, os textos, os quizzes, o boletim e as notas | `docs/index.html` (online ou na sua máquina) |
| **Labs** | Projetos Python, um por aula, com missões e testes automáticos | `labs/aula-<id>/` |
| **Correção** | Uma skill do Claude Code roda os testes, analisa o seu código, dá a nota e grava o feedback | `.claude/skills/lab/` |
| **Professor** | Uma skill do Claude Code que explica as aulas e monta planos de estudo | `.claude/skills/professor/` |

**Nota de cada aula:**
- 30% do quiz (vale a melhor tentativa) e 70% do lab (vale a última correção);
- a aula está concluída com nota 7,0 ou mais;
- o lab vale 70% pelos testes automáticos e 30% pela análise do Claude (critérios no `LAB.md` de cada aula).

**Stack:** Claude Code e Claude Agent SDK (pela sua assinatura), Python com uv e DuckDB, tudo na sua máquina. O Módulo 7 usa a conta gratuita do Databricks (Free Edition).

## 2. Duas formas de usar

| | Só ler | Fazer o curso completo |
|---|---|---|
| **Para quê** | Assistir aos vídeos, ler os textos e fazer os quizzes | Tudo isso, mais os labs, as notas, o professor no chat e o app com ícone |
| **Como** | Abra https://sandropenha123.github.io/agentic-data-lab/ | Siga a [instalação do zero](#3-instalação-do-zero) |
| **Precisa instalar** | Nada | Git, uv e Claude Code |
| **Precisa de assinatura** | Não | Claude Pro ou Max |
| **Onde fica o progresso** | No seu navegador | Em arquivos na pasta `meu-progresso/` do seu computador |

Não há login: o curso não tem servidor na internet. No site, cada pessoa tem o progresso no próprio navegador. No app, cada aluno roda o curso no próprio computador, com a própria assinatura do Claude, e ninguém vê o progresso de ninguém.

## 3. Instalação do zero

Os comandos abaixo são para **Windows 10/11** (PowerShell). No macOS e no Linux, veja as notas de cada passo.

### O que você precisa
- Uma assinatura **Claude Pro ou Max**. Os labs chamam o Claude pelo Agent SDK usando a sua assinatura, sem custo extra por chamada. **Não use chave de API** (veja a [seção 7](#7-custos-limites-e-privacidade)).
- Cerca de 2 GB livres em disco e internet.

### Passo 1 · Git

```powershell
winget install --id Git.Git -e --source winget
```
macOS: `xcode-select --install`. Linux: `sudo apt install git` (ou o gerenciador da sua distribuição).

### Passo 2 · uv (gerenciador de Python)

O uv instala o Python sozinho; você não precisa instalar Python à parte.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
macOS e Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`.

Feche e abra o terminal, e confira com `uv --version`.

### Passo 3 · Claude Code

```powershell
irm https://claude.ai/install.ps1 | iex
```
macOS e Linux: `curl -fsSL https://claude.ai/install.sh | bash`. Detalhes na documentação oficial: https://code.claude.com/docs/pt/setup.

Depois, rode `claude` no terminal e faça login com a sua conta **Pro ou Max**. Confira com:
```powershell
claude --version
claude auth status --text
```
Você também pode usar o Claude Code dentro do VS Code (extensão oficial). Mesmo assim, instale o comando `claude`: a Aula 0 confere se ele está no terminal.

### Passo 4 · Baixar o curso

```powershell
cd $HOME
git clone https://github.com/sandropenha123/agentic-data-lab.git
cd agentic-data-lab
```

> Os textos e os `LAB.md` usam `E:\Curso-IA` como exemplo de pasta (é a pasta do autor). Onde aparecer, use a pasta onde você clonou, por exemplo `C:\Users\voce\agentic-data-lab`.

### Passo 5 · Preparar os labs

```powershell
cd labs
uv sync
cd ..
```
Isso cria o ambiente Python dos labs (`labs/.venv`) com o Claude Agent SDK, o DuckDB, o NumPy e o pytest.

### Passo 6 · Instalar o app do curso

Na pasta raiz do curso, crie o atalho (uma vez só):
```powershell
powershell -ExecutionPolicy Bypass -File app\criar_atalho.ps1
```
Aparece o ícone **Agentic Data Lab** na Área de Trabalho e no Menu Iniciar. Ele abre o curso numa janela própria (do Edge ou do Chrome), com tudo funcionando:

- **professor no chat**, respondendo pela sua assinatura do Claude (pelo Claude Code instalado no passo 3, sem chave de API);
- **progresso** de vídeos e quizzes salvo em `meu-progresso/progresso.json`, junto com as notas dos labs;
- **estúdio de narração** (botão "Gravar narração" abaixo do vídeo), para quem quer gravar a própria voz.

O app roda só no seu computador (endereço 127.0.0.1) e se encerra sozinho alguns minutos depois que você fecha a janela. Sem atalho, o mesmo app abre com `uv run --project labs app/servidor.py`. Se algo falhar, o registro fica em `meu-progresso/app.log`.

- **Narração:** se houver gravação, o vídeo toca a voz gravada; senão, usa as vozes do navegador. No **Microsoft Edge**, as vozes "Natural" em português (Francisca, Antonio, Thalita) soam muito melhor. Também há legenda e controle de velocidade.
- **Sem o app:** `uv run --no-project portal/abrir.py` abre só o portal (http://localhost:8000/docs/), com progresso no navegador e professor apenas no Claude Code.

## 4. Seu primeiro dia: a Aula 0

1. No app, abra a **Aula 0**: assista ao vídeo e leia o texto.
2. Rode o checklist do ambiente:
   ```powershell
   cd labs
   uv run aula-0/checklist.py
   ```
   Ele confere Python, uv, git, Claude Code, o login, a ausência de chave de API, cria o banco `dados/curso.duckdb` e faz uma chamada curta ao Claude pelo Agent SDK.
3. Faça o desafio do `labs/aula-0/LAB.md` com o Claude Code.
4. Abra o Claude Code **na pasta raiz do curso** (é ali que estão as regras do `CLAUDE.md` e as skills) e escreva:
   ```
   corrige a aula 0
   ```
5. Volte à janela do app: a nota do lab, o feedback e os tópicos para revisar aparecem na aba Lab e no Boletim.

## 5. O ciclo de cada aula

1. **Vídeo** (15 a 20 min): o quadro é desenhado enquanto a narração explica, com analogias.
2. **Texto** (cerca de 1 h): conceito completo, contas com números pequenos, código e exercícios resolvidos (a resposta fica escondida até você abrir).
3. **Quiz** (12 questões): ao corrigir, o portal mostra o que revisar e leva você ao trecho certo do texto. O botão "Montar plano de estudo" pede ao professor um plano a partir dos seus erros (no site sem o app, ele copia o pedido para você colar no Claude Code).
4. **Lab** (cerca de 1h30): siga as missões do `LAB.md`. Teste quantas vezes quiser:
   ```powershell
   cd labs
   uv run pytest aula-1-1
   ```
5. **Entrega**: no Claude Code, `corrige a aula 1.1`. A correção:
   - roda os testes;
   - analisa o seu código com os critérios do `LAB.md`;
   - grava a nota em `meu-progresso/notas.json` e o relatório em `entregas/aula-1-1-correcao.md`.

   Você pode entregar de novo: vale a última.

## 6. O professor

No app, use o botão **Professor** (canto inferior direito): ele responde com o contexto da aula aberta. No Claude Code, com a pasta do curso aberta, comece a mensagem com "professor":

```
professor, explique a seção 5 da aula 1.1 com outro exemplo
professor, por que o meu teste test_bpe_desempata_pelo_menor_par falha?
professor, qual a diferença entre top-k e top-p? me dá um exercício
```

O professor lê o texto da própria aula antes de responder e indica a seção para reler. Nos labs, ele dá pistas e explica os erros, mas só escreve a solução se você pedir explicitamente.

## 6a. Estúdio de narração (para quem cria o curso)

No app, abaixo do vídeo, **Gravar narração** abre o estúdio da aula: cada trecho da fala aparece como teleprompter, com o ritmo sugerido. **Espaço** grava e para, **←/→** mudam de trecho e **O** ouve a gravação. Cada trecho vira um arquivo em `portal/conteudo/audio/<aula>/`; o vídeo toca a sua voz junto com o desenho, trecho a trecho, e os trechos sem gravação passam com legenda. Para publicar as gravações, rode `python portal/build.py` (copia os áudios para `docs/audio/`).

## 7. Custos, limites e privacidade

- **Assinatura, não API.** O Claude Code e o Agent SDK usam a sua assinatura Pro ou Max, sem cobrança por chamada. Cada lab faz poucas chamadas curtas (em geral até cerca de 30, quase sempre no modelo Haiku).
- **Limite de uso.** A assinatura tem limites de uso por período. Se você chegar no limite, espere ele renovar e rode o script de novo: os scripts recriam as tabelas e podem rodar quantas vezes precisar.
- **Cuidado com chaves de API.** Se existir a variável `ANTHROPIC_API_KEY` (ou `ANTHROPIC_AUTH_TOKEN`) no seu ambiente, ela tem precedência sobre a assinatura e as chamadas passam a ser cobradas na API. O checklist da Aula 0 avisa se encontrar uma.
- **Seus dados ficam com você.** Banco (`dados/`), entregas (`entregas/`) e notas (`meu-progresso/`) não vão para o git. Os labs usam só dados sintéticos.

## 8. Estrutura do repositório

```
agentic-data-lab/
├── docs/index.html          o portal pronto (GitHub Pages e uso local)
├── app/                     o app do curso: servidor local, atalho e ícone
├── portal/
│   ├── index.html           modelo do portal
│   ├── conteudo/            curso.json (grade) e as aulas (aula-<id>.json e .texto.html)
│   ├── build.py             monta docs/index.html a partir do conteúdo
│   ├── abrir.py             abre o portal na sua máquina
│   ├── validar_aula.py      confere uma aula contra o padrão
│   └── COMO-CRIAR-AULA.md   o padrão de todas as aulas
├── labs/
│   ├── pyproject.toml       ambiente uv dos labs
│   └── aula-<id>/           LAB.md, código inicial, scripts e testes de cada aula
├── .claude/skills/          skills do Claude Code: lab (correção) e professor
├── CLAUDE.md                regras que o Claude Code segue nesta pasta
├── meu-progresso/           suas notas (não vai para o git)
├── dados/                   o banco DuckDB do curso (não vai para o git)
├── entregas/                os relatórios de correção (não vão para o git)
└── _professor/              anotações e soluções de referência dos labs (spoiler!)
```

## 9. Problemas comuns

| Problema | O que fazer |
|---|---|
| `claude` não é reconhecido | Feche e abra o terminal. Se continuar, reinstale pelo passo 3. A extensão do VS Code sozinha não coloca o `claude` no terminal. |
| `uv` não é reconhecido | Feche e abra o terminal depois de instalar. |
| O PowerShell bloqueia o script de instalação | Rode o comando exatamente como está no passo 2, com `-ExecutionPolicy ByPass`. |
| O checklist diz que o Agent SDK falhou | Rode `claude auth status --text`. Se não estiver logado: `claude auth login` com a conta Pro ou Max. |
| As notas não aparecem no portal | Abra o portal com `uv run --no-project portal/abrir.py` (e não com dois cliques) e recarregue a página. Confira se `meu-progresso/notas.json` existe. |
| A porta 8000 está ocupada | `uv run --no-project portal/abrir.py 8123` |
| Erro de banco travado (DuckDB "lock") | Feche outros programas ou terminais que estejam com o `dados/curso.duckdb` aberto e rode de novo. |
| A voz da narração soa robótica | Use o Microsoft Edge e escolha uma voz "Natural" no seletor de narração do vídeo. |
| Perdi o progresso dos vídeos e quizzes | Ele fica no navegador: trocar de navegador ou limpar os dados do site recomeça. As notas dos labs continuam em `meu-progresso/`. |

## 10. Para quem quer criar ou revisar aulas

- O padrão de todas as aulas (texto, vídeo, quiz, lab e validação) está em [`portal/COMO-CRIAR-AULA.md`](portal/COMO-CRIAR-AULA.md). A Aula 1.1 é o exemplo de referência.
- `python portal/validar_aula.py 1-1` confere uma aula.
- `python portal/build.py` remonta o portal em `docs/index.html`.
- As soluções de referência dos labs estão em `_professor/solucoes/`. Se você está fazendo o curso, tente antes de olhar.

## 11. Uso do conteúdo

Ainda não há uma licença definida: os direitos são do autor. Você pode clonar e usar o curso para o seu estudo pessoal. Para republicar, adaptar ou usar o material em outro contexto (inclusive comercial), peça autorização ao autor.
