# Sprint 2 — Do CSV de captura à memória em Excel, com o lote irregular de esquina

- Período: 25/12/2026 (sex) a 31/12/2026 (qui). Revisão e fechamento: 31/12/2026.
- Aberto em 19/12/2026, pelo gerente de projetos, logo depois do fechamento adiantado do S1. Itens que não
  dependem do dono podem começar a partir de 20/12 e contam neste sprint. O fechamento continua em 31/12.
- Capacidade: 25 h. Planejado: 25 h.
- Status: aberto.

## Objetivo

Calcular o caso piloto no motor, do CSV de captura até a memória de cálculo em Excel conferida, com o lote irregular
de esquina tratado, e deixar o protótipo da interface pronto para o teste com usuários.

## Incremento usável

O dono preenche o CSV de captura com as amostras do piloto e roda três comandos: `avaliacao importar` (amostras
com regras de qualidade), `avaliacao calcular` (com a geometria do lote e o CUB da competência) e
`avaliacao memoria`. Sai um `.xlsx` com fórmulas vivas que confere com o motor. O caso real fica em `casos/reais/`
(fora do Git).

**Plano B, se as amostras do piloto (D-04) atrasarem:** o mesmo fluxo roda num caso sintético com a mesma forma de
lote (`casos/exemplos/sintetico-02.json` e `captura-sintetica-02.csv`), e o cálculo do piloto passa para o S3,
até 04/01/2027, sem mexer no ponto de decisão de 07/01.

## O que mudou em relação ao roadmap

| Mudança | Motivo | Efeito em horas |
| --- | --- | --- |
| B-017 (protótipo) cai de 5 h para 1,5 h | o protótipo navegável das 6 telas já existe como artifact de design, com o caso sintético (https://claude.ai/artifact/HQhKRuLibcx2Xd6yy1XYqi). Faltam trazê-lo para o repositório num formato que abra sem servidor, os dois estados de erro e a amarração dos números ao motor | −3,5 h |
| Entra B-038: fixture completo e cobertura por módulo | resto de S1-04.1, S1-05.1 e S1-11.1, mais REV-021 | +1,5 h |
| Entra B-039: pendências da revisão e ADR 0004 | REV-020 a REV-023, resto de REV-008 e REV-011, duas observações do QA | +2 h |
| B-040 (enquadramento do evolutivo, resto de S1-08.4) **não** entra | não está no caminho do portão enquanto o piloto adotar o comparativo, e depende das tabelas do evolutivo, que só se leem depois de B-020 | 0 |

## Itens

| Código | Backlog | Item | Est. (h) | Real (h) | Depende de | Status | Commit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S2-00 | — | Revisão de `d747202..6847dd8` e nova rodada do QA (agentes, fora das 25 h) | 0 | 0 | — | feito: REV-024 a REV-039 e QA-027 a QA-038 | 7d4fd7f |
| S2-01 | B-013 | Geometria do lote e fatores de forma, profundidade e frentes múltiplas | 5 | 2 | D-01 para o piloto | feito (sintético; piloto espera D-01) | ver log `Refs: S2-01` |
| S2-02 | B-014 | CUB-GO datado por competência | 2 | 1 | D-05 para valores oficiais | feito (série vazia até D-05) | ver log `Refs: S2-02` |
| S2-03 | B-015 | `avaliacao importar`: CSV de captura para o caso, com regras de qualidade | 2 | 1,5 | — | feito | ver log `Refs: S2-03` |
| S2-04 | B-016 | `avaliacao memoria`: memória em Excel com fórmulas vivas, conferida no LibreOffice | 6 | 3,5 | S2-01 (para a aba de geometria) | feito; S2-04.6 (log do CI) espera o próximo push | ver log `Refs: S2-04` |
| S2-05 | B-017 | Protótipo no repositório: abre sem servidor, estados de erro, números do motor | 1,5 | | D-12 | aberto | — |
| S2-06 | B-018 | Roteiro do teste de usabilidade e SUS | 1 | 0,5 | S2-05 | feito (o roteiro não depende do protótipo estar no Git) | ver log `Refs: S2-06` |
| S2-07 | B-019 | Coleta: imobiliárias de Goiânia para feed XML | 2 | 1 | — | parcial: 11 com CRECI-J, 1 com site próprio (QA-037); conferência manual | ver log `Refs: S2-07` |
| S2-08 | B-020 | Conferência dos YAML contra o texto da NBR 14653-2 | 2 | | D-06 | aberto | — |
| S2-09 | B-038 | Fixture de referência completo e cobertura por módulo | 1,5 | 1 | planilha do kit local | feito | abfdcf3, 6c789ca |
| S2-10 | B-039 | Pendências da revisão do S1 (REV-020 a REV-023) e ADR 0004 | 2 | 2 | — | feito (REV-022 fechado por REV-035; ADR 0004 espera D-13) | f9ff89f, 05077e8 |
| | | **Total** | **25** | | | | |

Ordem de execução, para as festas: S2-00, S2-10, S2-09, S2-05, S2-06, S2-07, S2-03, S2-01, S2-04, S2-02 e S2-08.
Primeiro vai o que não depende do dono. S2-02 pode ser feito com uma série sintética e receber os valores
oficiais quando D-05 chegar. S2-08 espera D-06.

A coluna "Real (h)" é preenchida por quem desenvolve, no commit que fecha o item. Ela é obrigatória neste sprint,
porque o S1 não registrou horas reais e a velocidade não pôde ser medida.

## Critérios de aceite

Todos os comandos rodam a partir da raiz do repositório. "Teste" significa um teste em `tests/` que passa em
`scripts/verificar.sh`. Casos e CSVs sintéticos vão para `casos/exemplos/`; nada do piloto entra no Git.

### S2-00 — Pré-condição: revisão e QA do fechamento do S1

1. Existe `docs/revisoes/2026-12-NN-d747202-6847dd8.md`, que confere a seção "Correções" do QA e o "Tratamento"
   da revisão contra o código.
2. O QA registra em `docs/qa/` a reexecução sobre `6847dd8` dos cenários de QA-013 a QA-026, com os comandos.
3. Achado bloqueante é corrigido antes de S2-01 (ADR 0002).

### S2-01 — Geometria do lote e fatores de forma, profundidade e frentes múltiplas (RF03)

1. `avaliando.geometria` é opcional e descreve o lote por frentes: cada frente tem a via e os segmentos em metros,
   e uma delas é a principal. O modelo rejeita, com o nome do campo, segmento ≤ 0, frente sem segmento e mais de
   uma principal (teste parametrizado).
2. Testada equivalente e profundidade equivalente são calculadas pela regra do YAML, com fonte. Os testes usam
   valores calculados à mão: (a) lote retangular 12 × 30 m dá testada 12 e profundidade 30, com os mesmos fatores
   do S1; (b) uma geometria sintética com 3 segmentos na frente principal e 1 na secundária, a mesma forma do
   piloto com medidas fictícias.
3. Fator de profundidade igual a 1,00 dentro do intervalo do YAML e com o expoente do YAML fora dele. Teste dos dois
   lados e nos limites exatos, com a mesma tolerância do fator de área.
4. Esquina e frentes múltiplas não se acumulam: um lote com duas frentes recebe um só dos dois fatores, conforme o
   YAML, e a regra aplicada vai para a trilha. Um teste prova que o produto dos fatores não contém os dois.
5. O fator de forma só é aplicado quando o caso informa a forma e o YAML tem o coeficiente com fonte. Sem isso, ele
   vale 1,00 e gera o aviso `FATOR_FORMA_NAO_APLICADO` (teste).
6. Parâmetros novos com `fonte`. Os de fonte secundária (por exemplo, norma do IBAPE) ficam com `conferido: false`.
   O teste "sem números normativos no código" continua verde e passa a cobrir os literais novos.
7. Caso sem `geometria` dá o resultado do S1: `tests/test_referencia_planilha.py` passa sem nenhuma alteração no
   fixture.
8. `casos/exemplos/sintetico-02.json`, um lote irregular de esquina com medidas fictícias, valida em `Caso` e sai
   com código 0 em `uv run avaliacao calcular casos/exemplos/sintetico-02.json`. O teste de privacidade passa.

### S2-02 — CUB-GO datado (RF07)

1. A série do CUB-GO fica em dado versionado (`src/avaliacao/dados/cub_go.yaml` ou equivalente), por competência
   (`AAAA-MM`) e padrão, com `fonte` (boletim do Sinduscon-GO) e `conferido`. O hash desse arquivo entra na trilha
   (teste: mudar um byte muda o hash).
2. Quando o caso informa `cub.competencia`, o motor lê os valores da série e grava a regra `CUB` na trilha, com a
   competência, o padrão, o valor e a fonte (teste).
3. Competência inexistente: `ValidationError` com o campo `cub.competencia` e a lista de competências disponíveis.
   Na CLI, código 2 (teste).
4. Competência posterior à data de referência dá erro. Competência anterior à data de referência além do limite
   das premissas (YAML) gera aviso. Testes nos dois casos e no limite.
5. Compatibilidade: um caso com os valores do CUB escritos à mão, no formato do S1, continua válido e gera o aviso
   `CUB_INFORMADO_NO_CASO`. O `sintetico-01` mantém os números de referência (teste de referência verde).
6. Os valores oficiais só entram com `conferido: true` depois de D-05. Até lá, os testes usam uma série sintética
   em `tests/dados/`.

### S2-03 — Importar amostras do CSV de captura (RF01, prepara RF10)

1. `uv run avaliacao importar casos/exemplos/captura-modelo.csv --caso <base.json> --saida <caso.json>` grava um
   caso que valida em `Caso`. O comando não sobrescreve um arquivo existente sem `--sobrescrever` (teste).
2. Coluna obrigatória de `docs/coleta/formato-captura.md` ausente ou vazia rejeita a linha, com o número da linha
   e o nome da coluna no relatório (teste com um CSV sintético de erros).
3. Duplicata (mesma `fonte` URL, ou mesmo endereço, preço e área): a segunda ocorrência entra com `usar = false`
   e o aviso `AMOSTRA_DUPLICADA` (teste).
4. Preço ou área ≤ 0 rejeita a linha. Unitário fora da faixa de plausibilidade em relação à mediana do tipo
   (limites nas premissas em YAML, com fonte) entra com `usar = false` e aviso. Teste dos dois lados de cada limite.
5. Confirmação humana: o importador nunca troca `usar = N` por `S`, e amostra com aviso de qualidade não entra no
   cálculo enquanto o avaliador não a confirmar no CSV (teste).
6. Coluna de contato (`nome`, `telefone`, `email`, `anunciante`, `contato`) ou coluna desconhecida: código 2,
   mensagem com o nome da coluna e sem ecoar o conteúdo (teste). LGPD e AGENTS.md, regra 3.
7. Aceita `;`, decimal com vírgula e UTF-8 com ou sem BOM. Imprime o relatório: linhas lidas, importadas,
   marcadas `usar = false` e rejeitadas (teste confere os quatro números).
8. `data_coleta` posterior à `data_referencia` do caso gera aviso (teste).

### S2-04 — Memória de cálculo em Excel (RF08)

1. `uv run avaliacao memoria casos/exemplos/sintetico-01.json --saida <pasta>` grava `memoria.xlsx` com as abas
   Caso, Terreno, Imovel, Evolutivo, Enquadramento, Conclusao, Normas e Trilha (teste lê os nomes das abas).
2. Fórmulas vivas: unitários, fatores, unitários homogeneizados, média, desvio, CV, t de Student, IC, amplitude,
   campo de arbítrio, CB, VT, VI e valor adotado são fórmulas (`cell.data_type == "f"`), não valores colados.
   O teste lista as células e confere cada uma.
3. Depois de recalculada no LibreOffice sem interface (`soffice --headless --convert-to xlsx`), cada grandeza do
   fixture de referência confere com `resultado.json` com erro relativo ≤ 1e-9. Graus, amostras excluídas e
   método adotado são idênticos (teste).
4. A aba Normas traz os parâmetros usados, lidos dos YAML, com a fonte. O gerador não tem número normativo
   escrito no código, e o teste "sem números normativos" passa a cobri-lo.
5. `hash_entradas`, `hash_resultado` e `hash_normas` aparecem na aba Caso e são iguais aos de `resultado.json`
   (teste).
6. O CI instala o LibreOffice e o teste de recálculo **roda** no CI: o log do job não traz `SKIPPED` para ele. Fora
   do CI, sem `soffice`, ele é pulado com o motivo escrito.
7. O mesmo vale para `sintetico-02.json`: fatores de profundidade e forma aparecem como fórmulas e conferem.
8. `.xlsx` gerado não entra no Git (o `.gitignore` já cobre). Para o piloto, o QA registra em `docs/qa/` só os
   hashes e as diferenças, nunca os dados.

### S2-05 — Protótipo no repositório (UI/UX)

Ponto de partida: as 6 telas do artifact de design (Caso e documentos, Vistoria, Amostras, Cálculo, Laudo, Revisão e
entrega), em `.dc.html`, que dependem do `support.js` do ambiente de design. Os números conferem com o motor: o
gerente verificou T6 = R$ 2.807,34/m² e o valor adotado de R$ 1.466.000,00.

1. `prototipo/` traz as 6 telas em HTML que abrem com duplo clique (`file://`), sem servidor e sem o runtime do
   ambiente de design. Teste: os 6 arquivos existem, nenhum `<script src>`, `<link href>` ou `<img src>` aponta
   para fora de `prototipo/`, e cada tela tem link para a anterior e para a próxima.
2. Ganha os dois estados de erro que o artifact não tem: amostra inválida ou duplicada no passo Amostras (regras
   de S2-03) e método insuficiente (n < 3) ou grau abaixo do exigido no passo Cálculo. O teste procura
   `data-estado="amostra-invalida"` e `data-estado="metodo-insuficiente"`.
3. Os números do caso sintético no protótipo são os do motor para `sintetico-01`: valor adotado, unitários,
   VT, CB, VT + CB, graus e T6 excluída. O teste extrai os números do HTML e compara com `resultado.json`, no
   formato brasileiro. O ideal é o gerador do protótipo (`prototipo/gerar.py`) ler o `resultado.json`.
4. Sem dado real. O título usa um código de caso sintético (hoje traz `LA-2026-002`, que parece numeração real de
   laudo), e o teste de privacidade passa a varrer `prototipo/`.
5. Só entra no repositório depois de D-12 (visibilidade decidida). Se o repositório continuar público, os critérios
   1 a 4 continuam valendo sem mudança.

### S2-06 — Roteiro do teste de usabilidade e SUS (UI/UX)

1. `docs/ux/roteiro-teste.md` com o perfil dos participantes, o termo de consentimento curto (participação
   anônima, gravação de tela opcional) e 5 tarefas sobre o protótipo. Cada tarefa tem enunciado, critério de
   sucesso observável, tempo-limite e a tela onde termina.
2. Uma tarefa passa pelo estado de erro de amostra. Outra passa pelo fluxo de passos do artifact, que junta caso e
   documentos e acrescenta "Revisão e entrega", diferente dos 6 passos do `planejamento.md`. O roteiro diz o que
   observar para decidir qual fluxo fica.
3. Questionário SUS em português, com os 10 itens na ordem padrão, escala de 1 a 5 e a regra de pontuação
   (ímpares: x − 1; pares: 5 − x; soma × 2,5).
4. `docs/ux/sus-respostas-modelo.csv` com o cabeçalho `participante;tarefa;sucesso;tempo_s;q1;…;q10` e
   participantes só por código (P1, P2…).
5. Teste em `tests/` confere a estrutura: 5 seções "Tarefa N", cada uma com "Critério de sucesso" e
   "Tempo-limite", 10 itens SUS e o cabeçalho do CSV.

### S2-07 — Coleta: imobiliárias de Goiânia para feed XML (prepara RF12)

1. `docs/coleta/imobiliarias.md` com uma tabela de ≥ 10 imobiliárias de Goiânia que anunciam casas no padrão do
   piloto (por região, nunca o endereço do piloto). Colunas: nome empresarial, CRECI-J, site, canal público da
   empresa (formulário ou e-mail institucional, nunca contato pessoal de corretor), portais em que publica,
   indício de feed VivaReal/ZAP e data da consulta.
2. No mesmo arquivo: ordem de contato com critério escrito, modelo de convite e termo de uso dos dados
   (finalidade, formato do feed, ausência de dado pessoal, revogação, base legal na LGPD).
3. Teste conta ≥ 10 linhas com CRECI-J e site preenchidos. O QA abre 3 sites sorteados e registra em `docs/qa/` se
   existem e se anunciam casas.

### S2-08 — Conferência dos YAML contra a NBR 14653-2 (RF06)

1. Todo bloco de `nbr14653_2_2011.yaml` termina com `conferido: true` e a `fonte` citando item ou tabela, ou
   aparece em `docs/normas/conferencia.md` como divergência, com o valor no YAML, o valor na norma (só o número e
   a referência do item) e o efeito no caso de referência. Teste: bloco com `conferido: false` só passa se estiver
   listado em `conferencia.md`.
2. Conferir, no mínimo: Tabelas 3, 4 e 5; intervalo do fator isolado (REV-005); a nota da Tabela 3 sobre menos
   de 5 dados (REV-009); o limite de 1% do arredondamento (REV-017); o campo de arbítrio de 15%. Os números das
   Tabelas 1, 2, 7 e 8 (regressão e evolutivo) ficam registrados em `conferencia.md` como insumo para B-033 e
   B-040.
3. Divergência que muda número vira commit `fix:` antes do primeiro item do S3. Se a planilha do kit estiver
   errada, o fixture mantém o valor da planilha com nota, e o motor segue a norma, com a decisão registrada.
4. Direito autoral da ABNT, agravado pelo repositório público: nenhum trecho da norma é transcrito além de números
   e referências de item, e o PDF fica fora do Git (`*.pdf` já está ignorado). O revisor confere o diff.
5. Sem D-06 até 28/12, o item passa para o S3 como primeiro item, e o critério 4 do portão entra em risco.

### S2-09 — Fixture de referência completo e cobertura por módulo (RF03, RF07)

1. `tests/dados/referencia-planilha-kit.json` traz todas as linhas da tabela de referência de `sprint-01.md`:
   n antes e depois, d/s crítico, pontos, Ross, Heidecke, K e Fd do avaliando, FC observado, método adotado,
   confronto com a Sefaz (−33,36%) e piso. Traz também os fatores e os unitários bruto e homogeneizado das 6
   amostras de terreno e das 6 de casa. Um `pytest.param` por grandeza (`pytest --collect-only -q
   tests/test_referencia_planilha.py` lista todas). Fecha S1-04.1, S1-05.1 e S1-11.1.
2. `origem` traz o SHA-256 da planilha usada e a versão do kit, e explica por que o kit fica fora do Git (REV-021).
3. Tolerância de 1e-11 onde passa. 1e-9 só nas grandezas que precisam, com o motivo no fixture (REV-021).
4. `scripts/verificar.sh` falha se algum módulo de `src/avaliacao` ficar abaixo de 90% de cobertura de linhas.
   Hoje `fatores.py` está em 88%.

### S2-10 — Pendências da revisão do S1 e ADR 0004

1. REV-020: a varredura de privacidade cobre `git log -p --all` e as mensagens de commit, normaliza números
   (520,00 / 520.00 / 520.0) e mostra só o índice do termo, nunca o termo. Um gancho `pre-push` fica documentado
   no `AGENTS.md`. Uma verificação que dispensa o arquivo de termos roda no CI, sem ser pulada: padrões de CPF,
   CNPJ, e-mail e telefone nos arquivos versionados, com lista explícita de exceções. Testes com um repositório
   temporário sintético.
2. REV-022 e o resto do REV-011: uma só fonte para o mínimo de 3 dados (derivado ou com teste de igualdade), sem o
   literal `n < 3` em `estatistica.py`. O aviso `CHAUVENET_POR_FORMULA` sai com fonte e com o n máximo lido do
   YAML. As fontes escritas em `calculo.py` e `conclusao.py` passam para o YAML. Teste: nenhum evento da trilha
   do `sintetico-01` e do `sintetico-02` tem `fonte` nula.
3. `docs/adr/0004-regras-de-calculo-do-projeto.md` registra as decisões que mudam o valor do laudo: Chauvenet por
   fórmula acima de 30 dados; arredondamento meio para cima limitado a 1%; lote vago com conclusão pelo terreno;
   método escolhido pelo motor com aviso; idade limitada à vida útil; tolerância no limite de 30% do fator de
   área (paridade com a planilha, REV-010). Cada decisão traz contexto, fonte, efeito no valor e o teste que a
   prende. Status "proposta" até o aceite do dono (D-13).
4. Observações do QA de 19/12: `typer.Typer(pretty_exceptions_show_locals=False)` explícito, para um traceback
   nunca despejar o caso do cliente (teste confere o atributo). Os limites de enquadramento e de precisão usam a
   mesma tolerância do fator de área (teste: amplitude `0.30000000000000004` dá grau III).
5. REV-023 (a) e (b) já foram corrigidos por QA-019 e QA-020. O QA confirma em S2-00, sem trabalho novo.

## Tarefas do dono neste sprint (fora das 25 h)

| Código | Tarefa | Até | Bloqueia |
| --- | --- | --- | --- |
| D-01 | Confirmar a vistoria do piloto e trazer as medidas de contorno do lote (segmentos de cada frente) para `casos/reais/` | 26/12 | S2-01 no piloto |
| D-02 | Registrar o domínio | 22/12 | B-025 (S3) |
| D-04 | Capturar as amostras do piloto no CSV (mínimo 6 + 6; meta 12 + 12), com print | 29/12 | incremento com o piloto |
| D-05 | Conferir o CUB-GO no boletim oficial (competência e padrões usados) | 29/12 | S2-02 com valores oficiais |
| D-06 | Disponibilizar o texto da NBR 14653-2:2011 (fora do Git) | 28/12 | S2-08 |
| D-08 | Recrutar ≥ 3 participantes para o teste do protótipo | 02/01/2027 | B-024 (S3) |
| D-11 | **Lembrete manual** (o agendamento automático foi bloqueado nesta sessão): conferir o e-SIC em 09/01/2027. Se houver prorrogação, conferir de novo em 19/01. Sem resposta, recurso em 10 dias | 09/01/2027 | B-037 |
| D-12 | Decidir a visibilidade do repositório no GitHub (hoje **público**; `README.md`, `AGENTS.md` e o plano pressupõem privado). Se ficar público, mandar atualizar o `README.md` e decidir o histórico com o protocolo da LAI (REV-018) | 23/12 | S2-05 |
| D-13 | Aceitar ou recusar as decisões da ADR 0004 | 31/12 | fechamento do S2 |

## Riscos

| Risco | Efeito | Resposta |
| --- | --- | --- |
| Amostras do piloto (D-04) ou medidas do lote (D-01) atrasam por causa das festas | o incremento não roda com o piloto em 31/12 | plano B com `sintetico-02`. Cálculo do piloto no S3 até 04/01. O ponto de decisão de 07/01 não muda |
| **Repositório público** (risco aberto; a decisão é do dono, D-12) | protocolo da LAI no histórico (REV-018); `README.md` diz "privado"; regras calibradas expostas; qualquer deslize com dado do piloto vira vazamento imediato | dados só sintéticos em `prototipo/`, `casos/exemplos/` e `tests/dados/`; varredura de privacidade no CI e no histórico (S2-10); nada da NBR além de números (S2-08) |
| Texto da NBR (D-06) não chega até 28/12 | S2-08 escorrega; o critério 4 do portão e o limite de 1% do arredondamento seguem sem conferência | S2-08 vira o primeiro item do S3. Os blocos continuam com `conferido: false` e aviso na trilha |
| Forma e profundidade não têm coeficiente fixado pela NBR 14653-2 | fator sem fonte conferível no laudo | fonte secundária com `conferido: false`; sem fonte, fator 1,00 com aviso (S2-01.5) |
| LibreOffice no CI: tempo de instalação e diferença de funções (TINV × T.INV.2T) | teste de recálculo lento ou instável | instalar uma versão fixa no job; tolerância de 1e-9; o teste nunca é pulado no CI (S2-04.6) |
| Fluxo do protótipo diferente do `planejamento.md` (caso e documentos juntos; passo novo "Revisão e entrega") | B-030 e B-035 implementam o fluxo errado | decidir no teste do S3 (S2-06.2). B-030 e B-035 seguem o protótipo testado |
| Lembrete da LAI depende de ação manual (agendamento automático bloqueado) | prazo de recurso perdido | D-11 nesta lista e no roadmap; o gerente confere no fechamento do S3 |
| S1 sem horas reais; S2 com regra nova e sem planilha de referência para a geometria | estimativa de S2-01 e S2-04 errada | coluna "Real (h)" obrigatória; se S2-04 passar de 8 h, a aba Trilha cai para o S3 |

## Definição de Pronto (vale para todos os itens)

1. Critérios de aceite do item verificados pelo QA, com o comando usado registrado em `docs/qa/`.
2. `scripts/verificar.sh` verde (ruff, formato, pyright estrito, pytest, cobertura por módulo ≥ 90% depois de
   S2-09) e CI verde no push.
3. Commit na `main` no padrão do `AGENTS.md`, com `Refs: S2-XX`.
4. Revisor de commits sem achado bloqueante aberto (`docs/revisoes/`).
5. Nenhum número normativo no código; nenhum dado de cliente, de anunciante ou de participante de teste no
   repositório; nenhum trecho da NBR além de números e referências de item.
6. Funções do motor puras, com tipos completos; entrada e saída só em `cli.py` e nos geradores.
7. Horas reais do item lançadas na coluna "Real (h)".

## Fechamento (preencher em 31/12/2026)

| Código | Resultado (feito/parcial/não feito) | Commit | Observação |
| --- | --- | --- | --- |
| S2-00 … S2-10 | | | |

- Horas estimadas × reais:
- O que ficou de fora e por quê:
- Velocidade para o S3:
