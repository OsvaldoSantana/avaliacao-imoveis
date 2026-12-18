# ADR 0003 — Parâmetros normativos como dados versionados

- Status: aceita
- Data: 18/12/2026

## Decisão

Tabelas e limites da NBR 14653-2 (enquadramento, precisão), coeficientes de Heidecke, valores críticos de Chauvenet
e premissas padrão ficam em `src/avaliacao/normas/*.yaml`, cada bloco com a fonte. O código lê esses arquivos; não
contém números normativos. A trilha de auditoria registra o hash dos YAML usados.

## Por quê

- Uma revisão da norma muda dados, não código.
- O revisor de commits consegue conferir número por número contra a fonte.
- O laudo pode citar exatamente qual versão das regras foi aplicada.
