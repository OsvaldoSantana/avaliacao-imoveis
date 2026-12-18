# ADR 0002 — Commits direto na main, revisados por agentes depois do commit

- Status: aceita
- Data: 18/12/2026

## Contexto

O projeto tem um dono e é desenvolvido com assistência de IA. Pull requests acrescentariam espera sem um segundo
revisor humano. O dono pediu: todos os commits sem PR, com um agente revisando os commits, um agente de QA e um
agente gerente de projetos definindo os sprints.

## Decisão

- Todo trabalho vai direto para a `main`, em commits pequenos, no padrão do `AGENTS.md`.
- Portão antes do commit: `scripts/verificar.sh` (ruff, pyright estrito, pytest) verde. O CI repete o mesmo script a cada push.
- Revisão depois do commit, por agentes definidos em `.claude/agents/`:
  - `revisor-commits` lê os diffs de cada lote e registra achados `REV-NNN` em `docs/revisoes/`;
  - `qa` verifica critérios de aceite, escreve testes que faltam e registra defeitos `QA-NNN` em `docs/qa/`;
  - `gerente-projetos` abre e fecha os sprints em `docs/sprints/`.
- Achado bloqueante é corrigido antes do próximo item do sprint.

## Consequências

- Histórico linear e fácil de auditar; cada commit tem `Refs:` para um item de sprint ou achado.
- Risco: um commit ruim chega à `main` antes da revisão. Mitigação: commits pequenos, portão local, CI e correção imediata.
- Se entrar uma segunda pessoa no projeto, reavaliar (proteção de branch e PR para mudanças no motor).
