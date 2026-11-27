# Gabaritos (uso do professor — não abrir)

As respostas dos quizzes ficam em `portal/conteudo/aula-<id>.json` (campo `correta`). Aqui ficam as notas de correção dos labs.

## Aula 0 (v4, local) — o que observar na correção do lab
- **Versões:** Python 3.10 ou superior, uv, git e `claude --version` funcionando no terminal (o CLI precisa ser instalado; a extensão do VS Code não põe `claude` no PATH).
- **auth status:** conta pessoal (Pro). Se for a conta da empresa, orientar `claude auth login` com a pessoal antes do Módulo 2.
- **ANTHROPIC_API_KEY:** precisa estar vazia. Se estiver definida, o Agent SDK cobra na API.
- **Claude Code:** a resposta deve citar o CLAUDE.md (labs com uv, dados em `dados/`, sem chave de API, só dados sintéticos).
- **Tabela do checklist:** "Agent SDK responde" OK é o item crítico. Se falhar, ver se é login (subscription) ou instalação.
- **MCP e dashboards HTML:** se o aluno citar, guardar para as Aulas 4.9 (MCP) e 10.8 (dashboards).
- **Sugestão de nota do lab:** 10 se tudo estiver completo e o Agent SDK estiver OK. Descontar por campo vazio, não por FALHA de ambiente que o aluno relatou e investigou.
