# Backlog — Fase F1 (Motor e caso piloto)

- Fase: F1, 90–130 h previstas no `docs/planejamento.md`.
- Portão de saída: **laudo do caso piloto entregue (até 15/01/2027) e cálculos validados pelo motor**.
- Capacidade: 25 h de desenvolvimento por sprint de 1 semana. 5 sprints = 125 h planejadas.
- Atualizado em: 19/12/2026, pelo gerente de projetos (fechamento do S1 e abertura do S2).

Legenda de status: `aberto`, `no sprint`, `feito`, `parcial`, `cortado`. Estimativas em horas de desenvolvimento
assistido por IA. Tarefas que só o dono pode fazer (vistoria, compras, protocolos, contas em provedores, aceite)
não consomem as 25 h e estão listadas à parte, no fim deste arquivo e em cada sprint.

## Ordem de prioridade

1. O que o laudo do piloto precisa para sair do motor (cálculo, lote irregular, memória, laudo Word, fotos).
2. UI/UX: protótipo e teste de usabilidade antes de qualquer tela em código.
3. Preparação de coleta de dados (maior risco do projeto), pelo menos um item por sprint.
4. Regressão linear (requisito da F1, mas o piloto sai por fatores).

## Itens

| Código | Item | Origem | Est. (h) | Depende de | Sprint | Status |
| --- | --- | --- | --- | --- | --- | --- |
| B-001 | Modelos pydantic do caso (avaliando, amostras de terreno e de imóvel, parâmetros, CUB) e esquema JSON exportado | RF01 | 2,5 | — | S1 | feito |
| B-002 | Normas em YAML com fonte por bloco (Heidecke, Chauvenet, Tabelas 3/4/5, premissas) e carregador com hash | ADR 0003, RNF auditável | 2,5 | — | S1 | feito |
| B-003 | Depreciação Ross-Heidecke (idade/vida útil, estado a–h, valor residual, Fd) | RF07 | 1,5 | B-002 | S1 | feito |
| B-004 | Fatores de terreno: oferta, área (expoentes 0,25/0,125 e limite de 30%), testada, topografia, esquina, localização por índice | RF03 | 3 | B-001, B-002 | S1 | parcial (resto em B-038) |
| B-005 | Fatores de imóvel: oferta, área, padrão (razão de CUB), conservação (razão de Fd), esquina, localização | RF03 | 2,5 | B-003, B-004 | S1 | parcial (resto em B-038) |
| B-006 | Estatística: Chauvenet (uma passada), média saneada, IC de 80% (t de Student), campo de arbítrio ±15% | RF03, RF06 | 2,5 | B-002 | S1 | feito |
| B-007 | Enquadramento por fatores (Tabelas 3, 4 e 5) com relatório item a item e motivo de cada reprovação | RF06 | 2,5 | B-006 | S1 | feito |
| B-008 | Evolutivo VI = (VT + CB) × FC com BDI, FC observado no mercado e conclusão (método adotado, arredondamento, divergência entre métodos, confronto Sefaz/IPTU/ITBI como piso) | RF07 | 2 | B-003, B-004 | S1 | parcial (resto em B-040) |
| B-009 | Trilha de auditoria JSON: hash das entradas, hash dos YAML, versão do motor, resultado de cada regra | RNF auditável | 1,5 | B-002 | S1 | feito |
| B-010 | CLI `avaliacao calcular caso.json` e caso sintético em `casos/exemplos/` | RF01 | 1,5 | B-001…B-009 | S1 | feito |
| B-011 | Testes de referência que reproduzem os números da planilha validada do kit | RF03, RF07 | 2 | B-010 | S1 | parcial (resto em B-038) |
| B-012 | Coleta: texto do pedido de ITBI via LAI à Prefeitura de Goiânia e formato de captura de amostras (CSV com campos obrigatórios) | Coleta (camadas 1 e 2) | 1 | — | S1 | feito |
| B-013 | Geometria do lote e fatores de forma, profundidade e frentes múltiplas (lote irregular de esquina), parâmetros em YAML com fonte | RF03 | 5 | B-004 | S2 | no sprint |
| B-014 | CUB-GO datado: série por competência e padrão em dados versionados, com fonte; o caso escolhe a competência | RF07 | 2 | B-002 | S2 | no sprint |
| B-015 | Importar amostras do CSV de captura para o caso, com regras de qualidade (fonte, data, print, preço e área plausíveis, duplicata) | RF01, prepara RF10 | 2 | B-001, B-012 | S2 | no sprint |
| B-016 | Memória de cálculo em Excel gerada do motor, com fórmulas vivas que conferem com o resultado do motor | RF08 | 6 | B-011 | S2 | no sprint |
| B-017 | Protótipo navegável do fluxo de 6 passos no repositório. As 6 telas já existem como artifact de design, com o caso sintético; falta abrir sem servidor, os 2 estados de erro e os números amarrados ao motor | UI/UX | 1,5 (era 5) | — | S2 | no sprint |
| B-018 | Roteiro do teste de usabilidade, tarefas e questionário SUS | UI/UX | 1 | B-017 | S2 | no sprint |
| B-019 | Coleta: levantamento de imobiliárias de Goiânia para feed XML (lista, modelo de convite e termo de uso de dados) | Coleta, prepara RF12 | 2 | — | S2 | no sprint |
| B-020 | Conferência dos YAML contra o texto da NBR 14653-2 (Tabelas 1 a 5, 7 e 8) e registro das divergências da planilha | RF06 | 2 | B-002, dono (cópia da NBR) | S2 | no sprint |
| B-021 | Laudo Word gerado do motor (estrutura do `laudo.js` do kit; nenhum número fora do resultado) | RF04 | 10 | B-010, B-013 | S3 | aberto |
| B-022 | Relatório fotográfico a partir de pasta de fotos com legendas | RF09 | 3 | B-021 | S3 | aberto |
| B-023 | Ficha de vistoria em Word gerada do caso, com pontos de atenção tirados dos documentos | RF02 | 3 | B-001 | S3 | aberto |
| B-024 | Teste de usabilidade do protótipo (≥ 3 participantes, SUS) e ajustes do protótipo | UI/UX | 4 | B-017, B-018 | S3 | aberto |
| B-025 | Teste de rede dos provedores candidatos (ADR 0001): página de teste em cada um, aberta no PC da Volga e no celular | RNF acesso Volga, ADR 0001 | 3 | domínio registrado (dono) | S3 | aberto |
| B-026 | Coleta: inventário de fontes públicas (Planta de Valores, Lei 9.704/2015; FipeZAP) e índice local por face de quadra no caso | RF03, prepara F2 | 2 | B-004 | S3 | aberto |
| B-027 | Validação cruzada do caso piloto: motor × planilha do kit com os dados reais, revisão do QA e aceite do dono | Portão F1 | 3 | B-013, B-016, B-021 | S4 | aberto |
| B-028 | Correções da revisão e entrega do laudo do piloto | Portão F1 | 3 | B-027 | S4 | aberto |
| B-029 | API local (FastAPI): criar caso, importar amostras, calcular, gerar laudo e memória | UI/UX, RF01 | 4 | B-010 | S4 | aberto |
| B-030 | Interface local: passos caso, amostras, cálculo e laudo (exportação estática, teste Playwright) | UI/UX, RF01 | 13 | B-024, B-029 | S4 | aberto |
| B-031 | Coleta: leitor de feed XML no padrão VivaReal/ZAP para o formato de captura (exemplo sintético) | Coleta, prepara RF12 | 2 | B-015 | S4 | aberto |
| B-032 | Regressão linear múltipla: transformações, pressupostos (normalidade, homocedasticidade, multicolinearidade, outliers), significância, sinais esperados, IC de 80% | RF05 | 12 | B-006 | S5 | aberto |
| B-033 | Enquadramento da regressão (Tabelas 1 e 2) com relatório item a item | RF06 | 2 | B-032 | S5 | aberto |
| B-034 | Gráficos de resíduos na memória Excel e seção de regressão no laudo | RF08, RF04 | 2 | B-016, B-021, B-032 | S5 | aberto |
| B-035 | Interface local: passos documentos e vistoria | UI/UX, RF02 | 5 | B-030 | S5 | aberto |
| B-036 | Teste de usabilidade da interface (≥ 5 participantes, meta SUS ≥ 80) | UI/UX | 3 | B-035 | S5 | aberto |
| B-037 | Coleta: tratar a resposta da LAI (mapear campos recebidos para o formato de amostra) ou redigir recurso. Pedido enviado em 19/12/2026; resposta até 08/01/2027, prorrogável até 18/01/2027 | Coleta | 1 | B-012, D-11 | S5 | aberto |
| B-038 | Fixture de referência com todas as linhas da tabela do S1 e os fatores das 12 amostras; origem reproduzível (REV-021); cobertura ≥ 90% por módulo | RF03, RF07 | 1,5 | B-011, planilha do kit local | S2 | no sprint |
| B-039 | Pendências da revisão do S1: privacidade no histórico e no CI (REV-020), números e fontes só no YAML (REV-022, REV-011), ADR 0004 das regras de cálculo (REV-008, REV-023), tracebacks sem variáveis locais e tolerância nos limites de enquadramento | RNF auditável, LGPD | 2 | — | S2 | no sprint |
| B-041 | Padrões de privacidade mais largos: CPF e CNPJ sem pontuação (com dígito verificador), celular sem hífen, telefone fixo e "matrícula" seguida de número (REV-033) | LGPD | 1 | — | S3 | aberto |
| B-042 | Fonte explícita por código de evento da trilha, cruzada com a ADR 0004 por teste; INSUFICIENTE cita amostras_minimas (REV-034) | RNF auditável | 1 | — | S3 | aberto |
| B-043 | Versão fixa do LibreOffice no CI e `--sobrescrever` em `calcular` e `memoria` (REV-039) | RNF reprodutível | 0,5 | — | S3 | aberto |
| B-040 | Enquadramento do evolutivo (tabelas da NBR para o evolutivo), com o FC arbitrado contando no item correspondente (resto de S1-08.4) | RF06, RF07 | 2 | B-020 | S6 ou F2 (ver gatilho) | aberto |

Total planejado: 125 h (S1 25 · S2 25 · S3 25 · S4 25 · S5 25). Backlog da fase: 127 h; B-040 (2 h) fica sem
sprint. Mudanças de 19/12/2026: B-017 caiu 3,5 h porque o protótipo já existe; entraram B-038 (1,5 h) e B-039 (2 h)
com as sobras do S1; B-040 (2 h) entrou fora dos sprints.

Sprint 1 fechado em 19/12/2026: 8 itens feitos, 4 parciais (B-004, B-005, B-008, B-011), 23 h entregues das 25 h
estimadas. Detalhe em `sprint-01.md`.

**Gatilho de B-040:** se o laudo do piloto precisar adotar o evolutivo (por exemplo, comparativo insuficiente com
as amostras reais), B-040 entra no S3 no lugar de B-023, porque o laudo não pode sair sem o enquadramento do
método adotado.

**Fluxo da interface:** o protótipo junta caso e documentos num passo e acrescenta "Revisão e entrega". B-030 e
B-035 seguem o fluxo que sair do teste do protótipo (B-024), não a lista de passos escrita acima.

## Ordem de corte se o portão estiver em risco

O portão depende de B-001…B-016, B-020, B-021, B-022, B-027, B-028 e B-038 (e de B-040, se o gatilho disparar).
Se faltar capacidade, cortar nesta ordem e mover
para o sprint de contingência S6 (22–28/01/2027) ou para a F2:

1. B-040, se o gatilho acima não disparar (vai para a F2).
2. B-035 e B-036 (passos documentos e vistoria; o teste de usabilidade da interface passa a cobrir só os passos
   do S4 — o teste do protótipo no S3 continua obrigatório).
3. B-032, B-033 e B-034 (regressão). A F1 só fecha sem regressão com decisão registrada do dono.
4. B-023 (ficha de vistoria gerada do caso; a do piloto já saiu pelo kit).

Nunca cortar: itens de coleta (um por sprint), protótipo e teste do protótipo, validação do piloto.

## Tarefas do dono (fora das 25 h, mas no caminho crítico)

| Código | Tarefa | Até | Bloqueia |
| --- | --- | --- | --- |
| D-01 | Fazer a vistoria do piloto (fotos, medidas de contorno, croqui, estado, idade aparente, padrão) | 19/12/2026 | B-013, B-022, B-027 |
| D-02 | Registrar o domínio próprio no registro.br (filtros de "domínio novo" podem barrar por 30 dias) | 22/12/2026 | B-025 |
| D-03 | ~~Protocolar o pedido de ITBI via LAI~~ **Feito em 19/12/2026** pelo e-SIC (protocolo em `casos/reais/`, fora do Git). Resposta até 08/01/2027, prorrogável até 18/01/2027 | 23/12/2026 | B-037 |
| D-04 | Capturar as amostras do piloto no CSV de B-012 (meta: 12 terrenos e 12 casas; mínimo de 6 de cada) com print de cada anúncio | 29/12/2026 | B-027 |
| D-05 | Conferir o CUB-GO no boletim oficial do Sinduscon-GO (R1-B, R1-N, R1-A da competência usada) | 29/12/2026 | B-014, B-027 |
| D-06 | Disponibilizar o texto da NBR 14653-2:2011 para a conferência das tabelas | 28/12/2026 | B-020 |
| D-07 | Conseguir o valor da Sefaz (demonstrativo do ITCD) e as bases municipais do piloto. Confirmar também o nome oficial da base de referência da Sefaz-GO: o `planejamento.md` diz "Tabela FIPE por CEP/logradouro", e o QA-024 trocou o texto da trilha para "valor de referência da Sefaz-GO" | 05/01/2027 | B-027 |
| D-08 | Recrutar participantes dos testes de usabilidade (≥ 3 para o protótipo, ≥ 5 para a interface) | 02/01/2027 e 15/01/2027 | B-024, B-036 |
| D-09 | Criar contas gratuitas nos provedores candidatos e abrir as páginas de teste no PC da Volga | 06/01/2027 | B-025 |
| D-10 | Revisar e assinar o laudo do piloto; entregar à cliente | 14/01/2027 | Portão |
| D-11 | **Lembrete manual** (o agendamento automático foi bloqueado): conferir a resposta da LAI no e-SIC em 09/01/2027; se prorrogada, em 19/01/2027; sem resposta, recurso em 10 dias | 09/01/2027 | B-037 |
| D-12 | Decidir a visibilidade do repositório no GitHub (hoje público; `README.md`, `AGENTS.md` e o plano pressupõem privado) e o histórico com o protocolo da LAI (REV-018) | 23/12/2026 | B-017 |
| D-13 | Aceitar ou recusar as decisões de cálculo da ADR 0004 (Chauvenet acima de 30, arredondamento, lote vago, método escolhido pelo motor) | 31/12/2026 | fechamento do S2 |

## Riscos abertos da fase

| Risco | Dono da decisão | Resposta |
| --- | --- | --- |
| Repositório público no GitHub, contra o que o `README.md`, o `AGENTS.md` e o plano pedem | dono (D-12) | até a decisão: só dados sintéticos versionados, varredura de privacidade no CI e no histórico (B-039), nada do texto da NBR (B-020) |
| Resposta da LAI sem lembrete automático | dono (D-11) | lembrete manual no backlog, no roadmap e no S2; o gerente confere no fechamento do S3 |
| Velocidade real desconhecida (o S1 não registrou horas) | gerente | horas reais por item a partir do S2; recalibrar no fechamento do S3 |

## Já identificado para a F2 (fora deste backlog)

Publicação da interface no provedor escolhido em B-025 (só com dados sintéticos até haver controle de acesso);
base de amostras com PostGIS; coleta assistida de anúncio; importação recorrente de feeds XML; ingestão do ITBI.
