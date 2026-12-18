# Roadmap da F1 — Motor e caso piloto

- Fase: F1 (90–130 h). Planejado: 5 sprints × 25 h = 125 h, de 18/12/2026 a 21/01/2027.
- Portão: **laudo do caso piloto entregue e cálculos validados**. Prazo do laudo: 15/01/2027; entrega planejada: 14/01/2027.
- Contingência: S6, de 22/01 a 28/01/2027, só abre se o portão não fechar no S5 (ver ordem de corte no `backlog.md`).
- Itens detalhados e dependências: `docs/sprints/backlog.md`. Cada sprint é aberto em `sprint-NN.md` no seu primeiro dia.

## Linha do tempo

| Sprint | Período | Objetivo (uma frase) | Itens | Horas |
| --- | --- | --- | --- | --- |
| S1 | 18/12 – 24/12/2026 | Calcular um caso por fatores e pelo evolutivo na linha de comando, reproduzindo a planilha validada | B-001 … B-012 | 25 |
| S2 | 25/12 – 31/12/2026 | Calcular o caso piloto real no motor, com o lote irregular de esquina tratado, e gerar a memória em Excel; protótipo da interface pronto para teste | B-013 … B-020 | 25 |
| S3 | 01/01 – 07/01/2027 | Gerar do motor o laudo Word do piloto com relatório fotográfico; protótipo testado com usuários; provedor de hospedagem testado na rede da Volga | B-021 … B-026 | 25 |
| S4 | 08/01 – 14/01/2027 | Entregar o laudo do piloto validado e percorrer caso → amostras → cálculo → laudo numa interface local | B-027 … B-031 | 25 |
| S5 | 15/01 – 21/01/2027 | Fechar a F1: regressão linear com pressupostos, interface com os 6 passos e teste de usabilidade com meta SUS ≥ 80 | B-032 … B-037 | 25 |

## Marcos e pontos de decisão

| Data | Marco | Quem decide |
| --- | --- | --- |
| 19/12/2026 | Vistoria do piloto (ficha do kit) | dono |
| 22/12/2026 | Domínio registrado (conta 30 dias até eventual liberação por filtros de "domínio novo") | dono |
| 23/12/2026 | Pedido de ITBI via LAI protocolado (resposta legal até ~12/01, prorrogável até ~22/01) | dono |
| 24/12/2026 | Motor reproduz a planilha (fim do S1) | gerente + QA |
| 29/12/2026 | Amostras do piloto capturadas (mínimo 6 terrenos e 6 casas; meta 12 + 12) e CUB oficial conferido | dono |
| 31/12/2026 | Caso piloto calculado no motor; memória Excel conferida | gerente + QA |
| **07/01/2027** | **Ponto de decisão do laudo**: se o laudo Word gerado do motor não passar nos critérios do S3, o laudo do piloto sai pelo kit (cerca de 2 h) com os números do motor, e a entrega de 14/01 não muda | dono, com o gerente |
| 07/01/2027 | Provedor escolhido pelo teste de rede; ADR 0001 atualizada | dono |
| 14/01/2027 | Laudo do piloto entregue | dono |
| 21/01/2027 | Portão da F1 | dono, com relatório do gerente e do QA |

## Sprint 1 — 18/12 a 24/12/2026

Objetivo: motor por fatores em linha de comando. Detalhe completo em `sprint-01.md`.

- Modelos pydantic, normas em YAML com fonte, Ross-Heidecke, fatores de terreno e de imóvel, Chauvenet, IC de 80%,
  campo de arbítrio, enquadramento por fatores, evolutivo, conclusão, trilha JSON com hash, CLI, testes de referência.
- Coleta: texto do pedido de ITBI via LAI e formato CSV de captura de amostras (usado pelo dono para as amostras do piloto).
- UI/UX: sem tela neste sprint (incremento é a CLI).

## Sprint 2 — 25/12 a 31/12/2026

Objetivo: o caso piloto real roda no motor, com o lote irregular de esquina, e gera a memória de cálculo em Excel.

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-013 Geometria e fatores de forma, profundidade e frentes múltiplas | 5 | lote irregular descrito por segmentos de frente em duas vias (o piloto tem frente principal em vários segmentos e frente secundária) → testada e profundidade equivalentes calculadas; fatores com parâmetros em YAML e fonte; teste com geometria sintética de mesmo formato; caso sem geometria cai no fator de testada simples do S1 |
| B-014 CUB-GO datado | 2 | série por competência e padrão em dados versionados com fonte; caso escolhe a competência; competência inexistente → erro claro |
| B-015 Importar amostras do CSV de captura | 2 | `avaliacao importar captura.csv caso.json` valida campos obrigatórios, marca duplicata e preço/área implausíveis, exige confirmação (`usar`) antes de entrar no cálculo |
| B-016 Memória Excel gerada do motor | 6 | `avaliacao memoria caso.json` gera `.xlsx` com fórmulas vivas; teste recalcula com LibreOffice e confere com o resultado do motor (erro relativo ≤ 1e-9) |
| B-017 Protótipo navegável dos 6 passos | 5 | HTML estático clicável com os 6 passos e os estados de erro principais (amostra inválida, grau insuficiente); abre sem servidor; caminho em `prototipo/` |
| B-018 Roteiro de usabilidade e SUS | 1 | `docs/ux/roteiro-teste.md` com 5 tarefas cronometradas, critério de sucesso por tarefa e o questionário SUS em português |
| B-019 Coleta: imobiliárias para feed XML | 2 | `docs/coleta/imobiliarias.md` com ≥ 10 imobiliárias de Goiânia que anunciam casas no padrão do piloto, canal de contato público da empresa, modelo de convite e termo de uso dos dados |
| B-020 Conferência dos YAML contra a NBR | 2 | cada bloco com `conferido: true` ou divergência registrada em `docs/normas/conferencia.md`; divergência que muda número vira item `fix` antes do S3 |

Saída usável: `avaliacao calcular casos/reais/piloto.json` (fora do Git) e a memória `.xlsx` do piloto.
Dependências do dono: D-04 (amostras), D-05 (CUB), D-06 (texto da NBR). Sprint de festas: a revisão do dono pode
atrasar; os itens B-017 a B-019 não dependem dele e vão primeiro se as amostras atrasarem.

## Sprint 3 — 01/01 a 07/01/2027

Objetivo: o laudo Word do piloto sai do motor, com relatório fotográfico; o protótipo é testado com usuários; o
provedor de hospedagem é escolhido por teste na rede da Volga.

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-021 Laudo Word gerado do motor | 10 | `avaliacao laudo caso.json` gera `.docx` com a estrutura do laudo do kit; teste extrai todos os números do documento e confere com `resultado.json`; documento final sem marcadores `[[ ]]`; hash da trilha impresso no laudo |
| B-022 Relatório fotográfico | 3 | pasta de fotos + `legendas.csv` → seção do laudo com fotos numeradas e legendadas; foto sem legenda gera aviso; teste com 3 imagens sintéticas |
| B-023 Ficha de vistoria gerada do caso | 3 | `avaliacao ficha caso.json` gera `.docx` com os pontos de atenção tirados dos documentos do caso (ex.: área não averbada, divergência matrícula × IPTU) |
| B-024 Teste de usabilidade do protótipo | 4 | ≥ 3 participantes; relatório em `docs/ux/teste-prototipo.md` com taxa de sucesso por tarefa, tempo, SUS por participante e médio, problemas com severidade; problemas graves corrigidos no protótipo antes do S4 |
| B-025 Teste de rede dos provedores | 3 | página de teste idêntica publicada nos 5 candidatos da ADR 0001 e no domínio próprio; resultado (abre/não abre no PC da Volga e no celular, latência) em `docs/infra/teste-rede.md`; ADR 0001 atualizada com o provedor escolhido |
| B-026 Coleta: fontes públicas e índice local | 2 | `docs/coleta/fontes-publicas.md` (Planta de Valores da Lei 9.704/2015, FipeZAP Goiânia: como obter, formato, periodicidade, licença); campo de índice local por face de quadra no caso e na captura |

Saída usável: laudo `.docx` do piloto gerado do motor, pronto para revisão do dono.
Dependências do dono: D-07 (valor da Sefaz e bases municipais), D-08 (participantes do teste), D-09 (contas nos
provedores, abrir as páginas no PC da Volga). Ponto de decisão do laudo em 07/01.

## Sprint 4 — 08/01 a 14/01/2027

Objetivo: entregar o laudo do piloto validado e percorrer caso → amostras → cálculo → laudo numa interface local.

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-027 Validação cruzada do piloto | 3 | mesmas entradas reais na planilha do kit e no motor: diferença relativa ≤ 0,01% em todos os resultados (ou divergência explicada, quando o motor aplica fator que a planilha não tem); QA confere à mão Chauvenet, IC e um fator de cada tipo; relatório em `docs/qa/` só com diferenças e hashes, sem dados identificáveis; aceite do dono registrado |
| B-028 Correções e entrega do laudo | 3 | achados da revisão do dono corrigidos no motor ou no gerador (nunca no `.docx` à mão); laudo final gerado de novo, com o hash da trilha batendo com o arquivo entregue |
| B-029 API local | 4 | FastAPI com rotas criar caso, importar amostras, calcular, gerar laudo e memória; testes de API; roda em `localhost` com um comando |
| B-030 Interface local (4 passos) | 13 | passos caso, amostras, cálculo e laudo implementados conforme o protótipo testado; teste Playwright percorre o caso sintético do início ao `.docx`; mensagens de erro em linguagem de domínio |
| B-031 Coleta: leitor de feed XML | 2 | feed sintético no padrão VivaReal/ZAP → linhas no formato de captura; campos sem correspondência listados no relatório de importação |

Saída usável: laudo entregue (14/01) e interface local que gera o laudo do caso sintético sem linha de comando.

## Sprint 5 — 15/01 a 21/01/2027

Objetivo: fechar a F1 com regressão linear com pressupostos, interface com os 6 passos e teste de usabilidade com meta SUS ≥ 80.

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-032 Regressão linear múltipla | 12 | ajuste com transformações candidatas; testes de normalidade, homocedasticidade, multicolinearidade, outliers e significância; sinais esperados conferidos; IC de 80% da estimativa; resultados conferidos contra `statsmodels` e contra um exemplo publicado com valores conhecidos |
| B-033 Enquadramento da regressão | 2 | Tabelas 1 e 2 item a item com motivo de cada reprovação, limites lidos do YAML |
| B-034 Resíduos na memória e regressão no laudo | 2 | gráficos de resíduos na memória `.xlsx`; seção de regressão no laudo só quando o método adotado for regressão |
| B-035 Interface: documentos e vistoria | 5 | os 2 passos restantes conforme o protótipo; Playwright percorre os 6 passos |
| B-036 Teste de usabilidade da interface | 3 | ≥ 5 participantes, mesmo roteiro do S3; SUS médio ≥ 80; se ficar abaixo, os problemas graves viram itens do S6/F2 e o resultado é registrado no portão |
| B-037 Coleta: resposta da LAI | 1 | campos recebidos mapeados para o formato de amostra, ou recurso redigido se o pedido foi negado ou não respondido |

Saída usável: interface local com os 6 passos e duas formas de tratamento (fatores e regressão).

## Critérios do portão da F1 (21/01/2027)

1. Laudo do piloto entregue à cliente até 15/01/2027 (registro de entrega pelo dono).
2. Todos os números do laudo entregue saem do motor: o hash da trilha impresso no laudo bate com o `trilha.json`
   arquivado em `casos/reais/` (verificação do QA).
3. Motor × planilha do kit no caso piloto: diferença ≤ 0,01% ou divergência explicada e aceita (B-027).
4. Tabelas normativas conferidas contra o texto da NBR (B-020) sem divergência aberta.
5. RF01–RF09 com critérios de aceite verificados pelo QA; o que não fechou está listado com destino (S6 ou F2).
6. Teste de usabilidade do protótipo feito (B-024); resultado do SUS da interface registrado (B-036).
7. Provedor de hospedagem escolhido por teste (B-025) e preparação de coleta com um item entregue em cada sprint.

## Premissas do plano

- 25 h de desenvolvimento por sprint, inclusive nas semanas de festas. A revisão do dono é o gargalo nessas duas
  semanas; por isso o S2 e o S3 põem primeiro os itens que não dependem dele.
- A F1 roda inteira em `localhost` (ADR 0001). Publicar a interface fica para o primeiro sprint da F2, já com o
  provedor escolhido no S3 e só com dados sintéticos até haver controle de acesso.
- O laudo do piloto sai por fatores; a regressão não está no caminho crítico do portão, mas é escopo da F1.
