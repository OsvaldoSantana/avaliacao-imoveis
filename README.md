# Avaliação de imóveis — NBR 14653

Motor e sistema para laudos de avaliação de imóveis urbanos conforme ABNT NBR 14653-1:2019 e 14653-2:2011.
Do caso ao laudo em Word, com cálculo auditável por máquina.

- Como trabalhar no repositório: [AGENTS.md](AGENTS.md)
- Planejamento: [docs/planejamento.md](docs/planejamento.md)
- Decisões: [docs/adr/](docs/adr/)
- Sprints: [docs/sprints/](docs/sprints/)

```bash
uv sync
scripts/verificar.sh
uv run avaliacao calcular casos/exemplos/sintetico-01.json
```

Repositório privado: contém regras calibradas e, fora do Git, dados de clientes e de anunciantes protegidos pela LGPD.
