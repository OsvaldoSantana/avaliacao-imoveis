# Roadmap da F1 — Motor e caso piloto

- Fase: F1 (90–130 h). Planejado: 5 sprints × 25 h = 125 h, de 18/12/2026 a 21/01/2027.
- Portão: **laudo do caso piloto entregue e cálculos validados**. Prazo do laudo: 15/01/2027; entrega planejada: 14/01/2027.
- Contingência: S6, de 22/01 a 28/01/2027, só abre se o portão não fechar no S5 (ver ordem de corte no `backlog.md`).
- Itens detalhados e dependências: `docs/sprints/backlog.md`. Cada sprint é aberto em `sprint-NN.md` no seu primeiro dia.
- Atualizado em 19/12/2026: S1 fechado (8 feitos, 4 parciais, 23 h de 25 h); S2 aberto e reajustado (protótipo já
  existe; sobras do S1 em B-038 e B-039); datas da LAI; novos marcos do dono D-11, D-12 e D-13.

## Linha do tempo

| Sprint | Período | Objetivo (uma frase) | Itens | Horas |
| --- | --- | --- | --- | --- |
| S1 | 18/12 – 24/12/2026 (fechado em 19/12) | Calcular um caso por fatores e pelo evolutivo na linha de comando, reproduzindo a planilha validada | B-001 … B-012 | 25 (23 entregues) |
| S2 | 25/12 – 31/12/2026 | Calcular o caso piloto no motor, do CSV de captura à memória em Excel conferida, com o lote irregular de esquina tratado; protótipo pronto para teste | B-013 … B-020, B-038, B-039 | 25 |
| S3 | 01/01 – 07/01/2027 | Gerar do motor o laudo Word do piloto com relatório fotográfico; protótipo testado com usuários; provedor de hospedagem testado na rede da Volga | B-021 … B-026 | 25 |
| S4 | 08/01 – 14/01/2027 | Entregar o laudo do piloto validado e percorrer caso → amostras → cálculo → laudo numa interface local | B-027 … B-031 | 25 |
| S5 | 15/01 – 21/01/2027 | Fechar a F1: regressão linear com pressupostos, interface com os 6 passos e teste de usabilidade com meta SUS ≥ 80 | B-032 … B-037 | 25 |

## Marcos e pontos de decisão

| Data | Marco | Quem decide |
| --- | --- | --- |
| 19/12/2026 | Vistoria do piloto (ficha do kit) | dono |
| 22/12/2026 | Domínio registrado (conta 30 dias até eventual liberação por filtros de "domínio novo") | dono |
| 19/12/2026 | Pedido de ITBI via LAI enviado (feito; protocolo fora do Git). Resposta até 08/01/2027, prorrogável até 18/01/2027 | dono |
| 19/12/2026 | S1 fechado (adiantado): motor reproduz a planilha nas grandezas agregadas | gerente + QA |
| 23/12/2026 | Visibilidade do repositório decidida (D-12); hoje público | dono |
| 29/12/2026 | Amostras do piloto capturadas (mínimo 6 terrenos e 6 casas; meta 12 + 12) e CUB oficial conferido | dono |
| 31/12/2026 | Caso piloto calculado no motor; memória Excel conferida (plano B: sintético com a mesma forma de lote, piloto até 04/01) | gerente + QA |
| 31/12/2026 | Decisões de cálculo da ADR 0004 aceitas ou recusadas (D-13) | dono |
| **07/01/2027** | **Ponto de decisão do laudo**: se o laudo Word gerado do motor não passar nos critérios do S3, o laudo do piloto sai pelo kit (cerca de 2 h) com os números do motor, e a entrega de 14/01 não muda | dono, com o gerente |
| 07/01/2027 | Provedor escolhido pelo teste de rede; ADR 0001 atualizada | dono |
| 09/01/2027 | Conferir a resposta da LAI no e-SIC (D-11, lembrete manual; agendamento automático bloqueado). Se prorrogada, conferir em 19/01 | dono |
| 14/01/2027 | Laudo do piloto entregue | dono |
| 21/01/2027 | Portão da F1 | dono, com relatório do gerente e do QA |

## Sprint 1 — 18/12 a 24/12/2026

Objetivo: motor por fatores em linha de comando. Detalhe completo em `sprint-01.md`.

**Fechado em 19/12/2026:** 8 itens feitos e 4 parciais (S1-04, S1-05 e S1-11: fixture incompleto, que vai para
B-038; S1-08: falta o enquadramento do evolutivo, que vai para B-040). Entregues 23 h das 25 h estimadas; horas
reais não registradas. Velocidade mantida em 25 h.

- Modelos pydantic, normas em YAML com fonte, Ross-Heidecke, fatores de terreno e de imóvel, Chauvenet, IC de 80%,
  campo de arbítrio, enquadramento por fatores, evolutivo, conclusão, trilha JSON com hash, CLI, testes de referência.
- Coleta: texto do pedido de ITBI via LAI e formato CSV de captura de amostras (usado pelo dono para as amostras do piloto).
- UI/UX: sem tela neste sprint (incremento é a CLI).

## Sprint 2 — 25/12 a 31/12/2026

Objetivo: calcular o caso piloto no motor, do CSV de captura à memória em Excel conferida, com o lote irregular de
esquina tratado, e deixar o protótipo pronto para o teste com usuários. Detalhe completo em `sprint-02.md`
(aberto em 19/12/2026; itens sem dependência do dono podem começar em 20/12).

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-013 Geometria e fatores de forma, profundidade e frentes múltiplas | 5 | frentes por segmentos → testada e profundidade equivalentes; esquina e frentes múltiplas não se acumulam; forma só com coeficiente com fonte; caso sem geometria reproduz o S1 sem mexer no fixture; `sintetico-02` com a mesma forma do piloto |
| B-014 CUB-GO datado | 2 | série por competência e padrão com fonte e hash na trilha; competência inexistente → erro com o campo; CUB escrito no caso gera aviso |
| B-015 Importar amostras do CSV de captura | 2 | `avaliacao importar` valida obrigatórios, marca duplicata e implausível com `usar = false`, nunca liga `usar` sozinho, recusa colunas de contato |
| B-016 Memória Excel gerada do motor | 6 | `avaliacao memoria` com fórmulas vivas; recalculada no LibreOffice confere com o motor (≤ 1e-9); o teste roda no CI, sem ser pulado |
| B-017 Protótipo no repositório | 1,5 (era 5) | as 6 telas do artifact abrem sem servidor em `prototipo/`; estados "amostra inválida" e "método insuficiente"; números iguais ao `resultado.json` do `sintetico-01` |
| B-018 Roteiro de usabilidade e SUS | 1 | `docs/ux/roteiro-teste.md` com 5 tarefas cronometradas e critério de sucesso; SUS em português; CSV-modelo de respostas; teste confere a estrutura |
| B-019 Coleta: imobiliárias para feed XML | 2 | `docs/coleta/imobiliarias.md` com ≥ 10 imobiliárias (CRECI-J, site, canal público), convite e termo de uso dos dados |
| B-020 Conferência dos YAML contra a NBR | 2 | todo bloco `conferido: true` ou divergência em `docs/normas/conferencia.md`; inclui REV-009 e o limite de 1% do arredondamento; nada do texto da norma no Git |
| B-038 Fixture completo e cobertura por módulo | 1,5 | todas as linhas da tabela do S1 e os fatores das 12 amostras no teste de referência; origem com hash da planilha; cobertura ≥ 90% por módulo |
| B-039 Pendências da revisão e ADR 0004 | 2 | privacidade no histórico e no CI (REV-020); números e fontes só no YAML (REV-022); ADR 0004 com as decisões de cálculo; tracebacks sem variáveis locais |

Saída usável: `avaliacao importar` → `calcular` → `memoria` sobre o caso piloto (`casos/reais/`, fora do Git), ou
sobre `sintetico-02` se as amostras atrasarem.
Dependências do dono: D-01 (medidas do lote), D-04 (amostras), D-05 (CUB), D-06 (texto da NBR), D-12 (visibilidade
do repositório), D-13 (ADR 0004). Sprint de festas: os itens sem dependência do dono vão primeiro.

## Sprint 3 — 01/01 a 07/01/2027

Objetivo: o laudo Word do piloto sai do motor, com relatório fotográfico; o protótipo é testado com usuários; o
provedor de hospedagem é escolhido por teste na rede da Volga.

| Item | Est. | Critério de aceite resumido |
| --- | --- | --- |
| B-021 Laudo Word gerado do motor | 10 | `avaliacao laudo caso.json` gera `.docx` com a estrutura do laudo do kit; teste extrai todos os números do documento e confere com `resultado.json`; documento final sem marcadores `[[ ]]`; hash da trilha impresso no laudo |
| B-022 Relatório fotográfico | 3 | pasta de fotos + `legendas.csv` → seção do laudo com fotos numeradas e legendadas; foto sem legenda gera aviso; teste com 3 imagens sintéticas |
| B-023 Ficha de vistoria gerada do caso | 3 | `avaliacao ficha caso.json` gera `.docx` com os pontos de atenção tirados dos documentos do caso (ex.: área não averbada, divergência matrícula × IPTU) |
| B-024 Teste de usabilidade do protótipo | 4 | protótipo de `prototipo/` e roteiro de B-018; ≥ 3 participantes; decide entre o fluxo do protótipo (caso e documentos juntos, passo "Revisão e entrega") e o do `planejamento.md`; relatório em `docs/ux/teste-prototipo.md` com taxa de sucesso por tarefa, tempo, SUS por participante e médio, problemas com severidade; problemas graves corrigidos no protótipo antes do S4 |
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
| B-037 Coleta: resposta da LAI | 1 | campos recebidos mapeados para o formato de amostra, ou recurso redigido se o pedido foi negado ou não respondido (resposta devida até 08/01, prorrogável até 18/01; recurso em 10 dias) |

Saída usável: interface local com os 6 passos e duas formas de tratamento (fatores e regressão).

## Critérios do portão da F1 (21/01/2027)

1. Laudo do piloto entregue à cliente até 15/01/2027 (registro de entrega pelo dono).
2. Todos os números do laudo entregue saem do motor: o hash da trilha impresso no laudo bate com o `trilha.json`
   arquivado em `casos/reais/` (verificação do QA).
3. Motor × planilha do kit no caso piloto: diferença ≤ 0,01% ou divergência explicada e aceita (B-027).
4. Tabelas normativas conferidas contra o texto da NBR (B-020) sem divergência aberta; decisões de cálculo do
   projeto aceitas pelo dono (ADR 0004).
5. RF01–RF09 com critérios de aceite verificados pelo QA; o que não fechou está listado com destino (S6 ou F2).
6. Teste de usabilidade do protótipo feito (B-024); resultado do SUS da interface registrado (B-036).
7. Provedor de hospedagem escolhido por teste (B-025) e preparação de coleta com um item entregue em cada sprint.

## Premissas do plano

- 25 h de desenvolvimento por sprint, inclusive nas semanas de festas. A revisão do dono é o gargalo nessas duas
  semanas; por isso o S2 e o S3 põem primeiro os itens que não dependem dele.
- A F1 roda inteira em `localhost` (ADR 0001). Publicar a interface fica para o primeiro sprint da F2, já com o
  provedor escolhido no S3 e só com dados sintéticos até haver controle de acesso.
- O laudo do piloto sai por fatores; a regressão não está no caminho crítico do portão, mas é escopo da F1.
- Se o piloto tiver de adotar o evolutivo, o enquadramento do evolutivo (B-040) entra no S3 no lugar de B-023.
- O repositório está público até decisão do dono (D-12). Os sprints tratam isso como risco aberto: só dados
  sintéticos versionados e varredura de privacidade no CI.
