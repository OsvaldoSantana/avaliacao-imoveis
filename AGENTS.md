# AGENTS.md — como trabalhar neste repositório

Sistema de avaliação de imóveis urbanos conforme ABNT NBR 14653-1:2019 e 14653-2:2011.
Primeiro uso: laudos para revisão de ITCD na Sefaz-GO (CTE-GO art. 77; IN 1.571/2023-GSE).
Planejamento completo: `docs/planejamento.md`. Decisões de arquitetura: `docs/adr/`.

Este arquivo vale para qualquer agente de IA (Claude Code, Codex, Cursor) e para pessoas.

## Regras que não se negociam

1. **Nenhum número do laudo é digitado à mão.** Todo valor do laudo sai do motor, com trilha de auditoria.
2. **Parâmetros da norma são dados, não código.** Tabelas da NBR, Heidecke, Chauvenet e limites de enquadramento
   ficam em `src/avaliacao/normas/*.yaml`. Mudar um limite é mudar um YAML com fonte citada.
3. **Dados de clientes nunca entram no Git.** Casos reais ficam em `casos/reais/` (ignorado). No repositório só
   entram casos sintéticos (`casos/exemplos/`). Nada de CPF, matrícula, nome de proprietário ou contato de anunciante.
4. **A `main` está sempre verde.** Todo commit passa `scripts/verificar.sh` (ruff, pyright estrito, pytest).
5. **UI/UX é requisito de primeira classe**, nunca "depois". Toda tela tem fluxo validado antes de código.

## Fluxo de trabalho: commits direto na `main`, sem pull request

Decisão registrada em `docs/adr/0002-commits-direto-na-main.md`. A revisão que um PR daria é feita por agentes,
depois do commit:

| Papel | Arquivo | Quando atua | Onde registra |
| --- | --- | --- | --- |
| Gerente de projetos | `.claude/agents/gerente-projetos.md` | início e fim de cada sprint | `docs/sprints/` |
| Revisor de commits | `.claude/agents/revisor-commits.md` | após cada lote de commits | `docs/revisoes/` |
| QA | `.claude/agents/qa.md` | após cada item concluído e no fim do sprint | `docs/qa/` e `tests/` |

Ciclo de um item do sprint:

1. Pegue o próximo item em `docs/sprints/sprint-NN.md` (código `SN-XX`).
2. Escreva o teste primeiro quando o comportamento for de norma ou de cálculo.
3. Rode `scripts/verificar.sh`. Só faça commit com tudo verde.
4. Commit pequeno, mensagem no padrão abaixo, com `Refs: SN-XX`.
5. Ao fim do lote, chame o revisor e o QA. Achados viram commits `fix:` ou `test:` com `Refs: REV-…` / `QA-…`.
6. O gerente atualiza o status do item no arquivo do sprint.

### Mensagem de commit (Conventional Commits, em português)

```
feat(motor): calcula fator de testada com expoente da norma

Explica o porquê, não o como. Cita a fonte normativa quando houver.

Refs: S1-04
```

Tipos: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`, `ci`, `perf`. Escopos: `motor`, `normas`, `laudo`,
`coleta`, `web`, `infra`, `docs`.

## Privacidade

- `uv run python scripts/privacidade.py padroes` procura CPF, CNPJ, e-mail e telefone nos arquivos versionados (o
  CI roda o mesmo pelo pytest). Exceções em `scripts/privacidade-excecoes.txt`, uma expressão por linha.
- `uv run python scripts/privacidade.py historico` procura os termos de `casos/reais/termos-proibidos.txt` em todo
  o histórico e nas mensagens de commit, mostrando só o índice do termo.
- Gancho recomendado em `.git/hooks/pre-push`:
  `uv run python scripts/privacidade.py padroes && uv run python scripts/privacidade.py historico`.

## Comandos

```bash
uv sync                      # instala dependências
scripts/verificar.sh         # ruff + pyright + pytest (o mesmo que o CI roda)
uv run avaliacao calcular casos/exemplos/sintetico-01.json   # roda um caso
uv run avaliacao memoria casos/exemplos/sintetico-01.json --saida /tmp/memoria   # memoria.xlsx
uv run avaliacao importar casos/exemplos/captura-modelo.csv --caso casos/exemplos/sintetico-01.json --saida /tmp/c.json
```

## Mapa do código

- `src/avaliacao/modelos.py` — entradas do caso (pydantic), validação na borda.
- `src/avaliacao/dados/` — séries publicadas mês a mês (CUB-GO por competência), com hash na trilha.
- `src/avaliacao/normas/` — tabelas, limites e fontes (`fontes.yaml`) em YAML, carregados por `normas/__init__.py`.
- `src/avaliacao/depreciacao.py` — Ross-Heidecke.
- `src/avaliacao/fatores.py` — homogeneização por fatores.
- `src/avaliacao/geometria.py` — lote por frentes: testada e profundidade equivalentes, frentes múltiplas, forma.
- `src/avaliacao/estatistica.py` — Chauvenet, intervalo de confiança (t de Student), campo de arbítrio.
- `src/avaliacao/enquadramento.py` — graus de fundamentação e de precisão.
- `src/avaliacao/evolutivo.py` — VI = (VT + CB) × FC.
- `src/avaliacao/formato.py` — números no formato brasileiro (CLI e textos da trilha).
- `src/avaliacao/conclusao.py` — método adotado, arredondamento, confronto com a Sefaz e piso municipal.
- `src/avaliacao/calculo.py` — orquestra um caso completo e registra regras e avisos.
- `src/avaliacao/trilha.py` — trilha de auditoria: eventos `regra` e `aviso`, hash das entradas, ambiente.
- `src/avaliacao/saida.py` — resultado em JSON e `hash_resultado` (só o cálculo, sem o ambiente).
- `src/avaliacao/memoria.py` — memória de cálculo em Excel com fórmulas vivas; o teste a recalcula no LibreOffice.
- `src/avaliacao/importacao.py` — CSV de captura para o caso, com as regras de qualidade da coleta.
- `src/avaliacao/privacidade.py` — varredura de dados pessoais (padrões e histórico).
- `src/avaliacao/cli.py` — `calcular` (com `--saida pasta`), `importar captura.csv --caso --saida`, `memoria`,
  `conferir caso resultado.json` e `esquema`.
- `tests/` — inclui testes de referência contra a planilha validada do kit (`tests/test_referencia_planilha.py`).

## Estilo

- Python 3.12+, tipos em tudo, `pyright` estrito. Sem `Any` sem justificativa.
- Funções puras no motor; entrada e saída só em `cli.py` e nos geradores.
- Nomes de domínio em português (avaliando, amostra, homogeneização), como na norma.
- Valores monetários e áreas em `float` no cálculo; arredondamento só na apresentação.
