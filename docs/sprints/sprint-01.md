# Sprint 1 — Motor por fatores em linha de comando

- Período: 18/12/2026 (sex) a 24/12/2026 (qui). Revisão e fechamento: 24/12/2026.
- Capacidade: 25 h. Planejado: 25 h.
- Status: **fechado em 19/12/2026** (adiantado), pelo gerente de projetos. 8 itens feitos, 4 parciais, nenhum não
  feito. Resultado completo na seção "Fechamento", no fim deste arquivo.

## Objetivo

Calcular um caso completo por fatores e pelo evolutivo com `avaliacao calcular caso.json`, reproduzindo os números
da planilha validada do kit, com enquadramento e trilha de auditoria.

## Incremento usável

O dono roda um comando sobre um arquivo JSON e recebe o valor de mercado, os intervalos, os graus de fundamentação
e de precisão item a item e a trilha de auditoria, sem abrir o Excel.

## Caso de referência (fonte da verdade do sprint)

Planilha-modelo do kit (gerada por `kit/planilha.py`, sem dados de cliente), preenchida com as entradas de
`casos/exemplos/sintetico-01.json` e recalculada no LibreOffice. Os valores abaixo saíram dela e viram o arquivo
`tests/dados/referencia-planilha-kit.json`. Entradas do avaliando fictícias: terreno 520 m², construída 440 m².

**Atenção (AGENTS.md, regra 3):** nenhuma planilha do kit entra no repositório; o fixture leva só números.

| Grandeza | Valor esperado |
| --- | --- |
| Terreno — amostras válidas antes / depois de Chauvenet | 6 / 5 (d/s crítico 1,73; T6 excluída) |
| Terreno — média saneada (R$/m²) | 1.115,48648506478 |
| Terreno — desvio-padrão saneado / CV | 71,8230289537415 / 6,438717986759871% |
| Terreno — t de Student / IC 80% (R$/m²) | 1,53320627405894 / [1.066,23953921078; 1.164,73343091878] |
| Terreno — amplitude do IC / precisão | 8,82968041538204% / grau III |
| Terreno — campo de arbítrio (R$/m²) | [948,163512305064; 1.282,8094578245] |
| Terreno — pontos / fundamentação | 9 / grau II |
| Imóvel — amostras antes / depois de Chauvenet | 6 / 6 |
| Imóvel — média saneada (R$/m²) | 3.332,73466326887 |
| Imóvel — desvio-padrão / CV | 581,614021696786 / 17,4515549679649% |
| Imóvel — t de Student / IC 80% (R$/m²) | 1,47588404882448 / [2.982,29643027606; 3.683,17289626167] |
| Imóvel — amplitude do IC / precisão | 21,0300710017571% / grau III |
| Imóvel — campo de arbítrio (R$/m²) | [2.832,82446377854; 3.832,6448627592] |
| Imóvel — pontos / fundamentação | 8 / grau II |
| Imóvel — valor (R$) | 1.466.403,2518383 |
| Avaliando — Ross / Heidecke / K / Fd | 0,183673469387755 / 0,0252 / 0,204244897959184 / 0,836604081632653 |
| Evolutivo — VT (R$) | 580.052,972233687 |
| Evolutivo — custo novo com BDI / CB (R$) | 1.482.175,2 / 1.239.993,82201469 |
| Evolutivo — VT + CB (FC = 1,00) (R$) | 1.820.046,79424838 |
| Evolutivo — FC observado = valor comparativo / (VT + CB) | 0,8056953571041997 |
| Conclusão — diferença entre métodos | 24,116391038191473% (alerta: acima de 15%) |
| Conclusão — método adotado / valor adotado (múltiplo de R$ 1.000) | comparativo direto / R$ 1.466.000,00 |
| Conclusão — confronto | -33,36363636363636% em relação à Sefaz (R$ 2.200.000); piso municipal OK (venal R$ 900.000) |

Tolerância dos testes de referência: erro relativo ≤ 1e-9 para números; igualdade exata para graus, contagens e
textos de status.

## Itens

| Código | Backlog | Item | Est. (h) | Status | Commit |
| --- | --- | --- | --- | --- | --- |
| S1-01 | B-001 | Modelos pydantic do caso e esquema JSON | 2,5 | feito | f1e1461 |
| S1-02 | B-002 | Normas em YAML com fonte e carregador com hash | 2,5 | feito | f1e1461 |
| S1-03 | B-003 | Depreciação Ross-Heidecke | 1,5 | feito | f1e1461 |
| S1-04 | B-004 | Fatores de terreno | 3 | parcial | 61563c4 |
| S1-05 | B-005 | Fatores de imóvel | 2,5 | parcial | 61563c4 |
| S1-06 | B-006 | Chauvenet, IC de 80% e campo de arbítrio | 2,5 | feito | 61563c4 |
| S1-07 | B-007 | Enquadramento por fatores (Tabelas 3, 4 e 5) | 2,5 | feito | 61563c4 |
| S1-08 | B-008 | Evolutivo e conclusão | 2 | parcial | ba8ef5d |
| S1-09 | B-009 | Trilha de auditoria com hash | 1,5 | feito | ba8ef5d |
| S1-10 | B-010 | CLI `avaliacao calcular` e caso sintético | 1,5 | feito | ba8ef5d |
| S1-11 | B-011 | Testes de referência contra a planilha | 2 | parcial | 8285cba |
| S1-12 | B-012 | Coleta: pedido de ITBI via LAI e formato de captura de amostras | 1 | feito | 16ee4e0 |

Commit desta tabela = o que entregou o item pela primeira vez. Os commits que completaram ou corrigiram cada item
estão na tabela do fechamento.
| | | **Total** | **25** | | |

## Critérios de aceite

Todos os comandos rodam a partir da raiz do repositório. "Teste" significa um teste em `tests/` que passa em
`scripts/verificar.sh`.

### S1-01 — Modelos do caso (RF01)

1. `casos/exemplos/sintetico-01.json` valida em `avaliacao.modelos.Caso` (teste `tests/test_modelos.py`).
2. Teste parametrizado: área ≤ 0, estado de conservação fora de `a`–`h`, padrão sem CUB no caso, data de referência
   ausente e amostra sem fonte levantam `ValidationError` com o nome do campo na mensagem.
3. Amostra com `usar = false` é aceita e não entra no cálculo (teste).
4. `uv run avaliacao esquema > saida/caso.schema.json` gera um JSON Schema válido (teste carrega e valida o
   `sintetico-01.json` contra ele com `jsonschema` ou equivalente do pydantic).

### S1-02 — Normas como dados (ADR 0003)

1. Todo bloco de `src/avaliacao/normas/*.yaml` tem a chave `fonte` não vazia (teste percorre todos os blocos).
2. O carregador expõe as tabelas: Chauvenet n = 3…30 (ex.: n = 6 → 1,73), Heidecke a–h (ex.: `c` → 2,52%),
   limites das Tabelas 3, 4 e 5, premissas padrão (BDI 20%, vida útil 70 anos, residual 20%, fator de oferta 0,90,
   esquina 1,05, expoentes 0,25/0,125, limite 30%, arbítrio 15%, confiança 80%) — teste por valor.
3. Teste "sem números normativos no código": nenhum arquivo `src/avaliacao/*.py` contém os literais das tabelas
   (1.73, 2.52, 8.09, 18.1, 0.125, 1.25, 2.5 etc.; a lista vem dos próprios YAML).
4. `normas.hash()` devolve SHA-256 estável dos YAML (mesmo valor em duas chamadas; muda se um byte do YAML mudar —
   teste com arquivo temporário). *Ajustado no fechamento: a função se chama `normas.hash_normas()`; o nome
   não muda o critério.*
5. Os limites que a planilha marcou como "conferir com a norma" ficam no YAML com `conferido: false`, para a
   conferência de B-020 no sprint 2.

### S1-03 — Ross-Heidecke (RF07)

1. Idade 20, vida útil 70, estado `c`, residual 20% → Ross 0,183673469387755; K 0,204244897959184;
   Fd 0,836604081632653 (teste, tolerância 1e-12).
2. Idade 0 e estado `a` → Fd = 1,00; idade ≥ vida útil → Fd = valor residual (testes de borda).
3. Propriedade (Hypothesis): Fd é não crescente com a idade e com a letra do estado.

### S1-04 — Fatores de terreno (RF03)

1. Para cada uma das 6 amostras de terreno do caso de referência, os fatores e o valor unitário homogeneizado
   conferem com a aba Terreno da planilha de referência (ex.: T1 → unitário 1.111,11111111111 antes dos fatores; fator de
   oferta 0,90) — teste de referência.
2. Diferença de área até 30% usa expoente 0,25; acima, 0,125 (teste nas duas faixas e no limite exato).
3. Dado ausente (testada, índice local, topografia) neutraliza o fator (= 1,00) e registra aviso na trilha (teste).
4. Propriedade: amostra idêntica ao avaliando tem todos os fatores iguais a 1,00, salvo o de oferta.

### S1-05 — Fatores de imóvel (RF03)

1. Fatores e unitários das 6 amostras de casa conferem com a aba Imovel (ex.: C1 → 3.571,42857142857 R$/m²
   antes dos fatores) — teste de referência.
2. Fator padrão = CUB do padrão do avaliando / CUB do padrão da amostra; fator conservação = Fd avaliando / Fd
   amostra (teste com valores calculados à mão no próprio teste).
3. Padrão sem CUB informado no caso → erro de validação claro, nunca fator silencioso igual a 1 (teste).

### S1-06 — Estatística (RF03, RF06)

1. Números do terreno e do imóvel da tabela de referência acima, com tolerância 1e-9 (teste).
2. Chauvenet aplicado uma única vez (teste: um conjunto em que uma segunda passada excluiria outro dado mantém esse dado).
3. Bordas: n < 3 → caso marcado `insuficiente` (Parecer 1/2024 exige 3 amostras) sem exceção não tratada;
   todas as amostras iguais (desvio zero) → nenhuma exclusão, IC de amplitude zero, sem divisão por zero;
   n > 30 → valor crítico por z = Φ⁻¹(1 − 1/(4n)), que é a mesma regra da tabela clássica, e aviso na trilha
   (testes). *Alterado em 18/12/2026 (QA-006/REV-006): repetir o 2,39 de n = 30 subestima o crítico.*
4. Valor adotado fora do campo de arbítrio ±15% → erro com o limite violado (teste).

### S1-07 — Enquadramento por fatores (RF06)

1. Caso de referência: terreno 9 pontos, grau II; imóvel 8 pontos, grau II; precisão III nos dois (teste).
2. O resultado traz, por item da Tabela 3, os pontos, a regra aplicada e, quando abaixo do grau III, o motivo em
   texto (ex.: "item 2: 5 dados efetivamente usados; grau III exige 12") — teste verifica as chaves e o texto.
3. Itens 1 e 3 (caracterização e identificação dos dados) vêm do caso, informados pelo avaliador; se ausentes,
   entram com 1 ponto e aviso (teste).
4. Precisão: amplitude ≤ 30% → III; ≤ 40% → II; ≤ 50% → I; acima → "fora de grau", com os limites lidos do YAML
   (teste nos quatro intervalos e nos limites exatos).

### S1-08 — Evolutivo e conclusão (RF07)

1. VT, custo novo com BDI, CB, VT + CB, FC observado e valor adotado da tabela de referência, tolerância 1e-9 (teste).
2. Diferença entre métodos > 15% gera alerta na trilha e no resultado (teste com o caso de referência: 24,12%).
3. Valor adotado abaixo da maior base municipal informada (IPTU/ITBI) gera alerta "piso municipal"
   (IN 1.571/2023-GSE) — teste com base acima e abaixo.
4. Superar a planilha: FC arbitrado (= 1,00) com FC observado disponível gera aviso "FC arbitrado; observado
   0,806" e conta 1 ponto no item 3 do evolutivo (teste).

### S1-09 — Trilha de auditoria (RNF)

1. A trilha JSON tem: `versao_motor`, `hash_entradas` (SHA-256 do caso canonicalizado: chaves ordenadas, sem
   espaços), `hash_normas`, `hash_resultado`, lista `regras` (id, entrada, saída, fonte normativa) e `avisos`.
   *Ajustado no fechamento (QA-023): aceita-se uma lista única `eventos`, cada um com `tipo` igual a `regra` ou
   `aviso`, no lugar das duas listas; `versao_motor` e `hash_normas` ficam em `ambiente`.*
2. Reprodutibilidade: duas execuções do mesmo caso geram `hash_entradas` e `hash_resultado` idênticos; o horário
   de geração fica fora do que é hasheado (teste roda duas vezes e compara).
3. Mudar um único valor de entrada muda `hash_entradas` (teste).

### S1-10 — CLI (RF01)

1. `uv run avaliacao calcular casos/exemplos/sintetico-01.json` sai com código 0 e imprime o valor adotado
   `R$ 1.466.000,00`, os dois valores por método e os graus (teste com `typer.testing.CliRunner`).
2. `--saida saida/sintetico-01` grava `resultado.json` e `trilha.json` nessa pasta (teste com `tmp_path`).
3. Caso inválido → código de saída 2, mensagem com o campo inválido, sem traceback (teste).
4. `casos/exemplos/sintetico-01.json` não contém nome, CPF, matrícula, inscrição ou endereço reais. O revisor
   confere o diff; um teste lê os termos proibidos de `casos/reais/termos-proibidos.txt` (fora do Git, para não
   gravar os próprios termos no repositório), procura-os em `casos/exemplos/` e `tests/dados/` e falha se achar;
   sem o arquivo, o teste é pulado com aviso.

### S1-11 — Testes de referência (RF03, RF07)

1. `tests/test_referencia_planilha.py` carrega `tests/dados/referencia-planilha-kit.json` e confere todas as linhas
   da tabela de referência deste arquivo (um `pytest.param` por grandeza, para a falha apontar qual).
2. O fixture registra de onde veio: arquivo, data da extração e o comando usado para extrair (campo `origem`).
3. `scripts/verificar.sh` verde, cobertura de `src/avaliacao` ≥ 90% nas linhas dos módulos do motor.

### S1-12 — Coleta: LAI e formato de captura

1. `docs/coleta/pedido-lai-itbi.md` com o texto pronto para protocolar: base legal (Lei 12.527/2011), recorte
   pedido (transações de ITBI em Goiânia, últimos 24 meses, por bairro/setor), campos (data, bairro ou setor,
   área de terreno, área construída, tipo, valor declarado, valor da base de cálculo), formato aberto (CSV) e
   pedido expresso de anonimização (sem nomes, CPF, matrícula ou inscrição).
2. `docs/coleta/formato-captura.md` e `casos/exemplos/captura-modelo.csv` com os campos obrigatórios de toda amostra:
   tipo (terreno/casa), fonte (URL ou origem), data da coleta, caminho do print, endereço ou face de quadra,
   coordenadas (opcional nesta fase), preço, natureza (oferta/transação), áreas, testada, padrão, idade, estado,
   esquina, topografia. Sem dados de contato de anunciante.
3. Protocolar o pedido é tarefa do dono (D-03); o item está pronto quando o texto está revisado.

## Tarefas do dono neste sprint (fora das 25 h)

- D-01: vistoria do piloto em 19/12/2026, com a ficha do kit.
- D-02: registrar o domínio até 22/12/2026.
- D-03: protocolar o pedido de ITBI via LAI até 23/12/2026 (texto de S1-12).
- D-04 (início): capturar amostras do piloto no formato de S1-12; meta de 12 terrenos e 12 casas até 29/12/2026.

## Riscos

| Risco | Efeito | Resposta |
| --- | --- | --- |
| 12 itens em 25 h, sprint já em andamento | itens finais (S1-11, S1-12) escorregam | S1-11 é o critério do incremento: priorizar S1-01…S1-11; S1-12 pode ir ao primeiro dia do S2 sem afetar o portão |
| A planilha tem regras marcadas "conferir com a norma" (Tabelas 4, 7 e 8) | o motor reproduz um erro da planilha com fidelidade | reproduzir agora, marcar `conferido: false` no YAML, conferir em B-020 (S2) com o texto da NBR |
| Golden extraído de planilha com dados do piloto | vazamento de dado de cliente no Git | fixture só com números; teste de termos proibidos (S1-10.4); revisor confere o diff |
| `TINV` do Excel × `scipy.stats.t.ppf` | diferença numérica nos limites do IC | tolerância 1e-9 já acomoda; se falhar, registrar a diferença e decidir no fechamento |
| Feriado de Natal (24–25/12) | menos tempo de revisão do dono | fechamento do sprint em 24/12 pela manhã; revisão do dono pode ficar para 26/12 |

## Definição de Pronto (vale para todos os itens)

1. Critérios de aceite do item verificados pelo QA, com o comando usado registrado em `docs/qa/`.
2. `scripts/verificar.sh` verde (ruff, formato, pyright estrito, pytest) e CI verde no push.
3. Commit na `main` no padrão do `AGENTS.md`, com `Refs: S1-XX`.
4. Revisor de commits sem achado bloqueante aberto (`docs/revisoes/`).
5. Nenhum número normativo no código; nenhum dado de cliente no repositório.
6. Funções do motor puras, com tipos completos; entrada e saída só em `cli.py`.

## Fechamento (19/12/2026)

Base: `docs/qa/2026-12-19-sprint-01-fechamento.md` (tabela de critérios e seção "Correções"),
`docs/revisoes/2026-12-19-f93bf24-8285cba.md` (seção "Tratamento") e `git log` até `6847dd8`.

Estado verificado pelo gerente em 19/12/2026, na `main` = `origin/main` = `6847dd8`, árvore limpa:

- `scripts/verificar.sh` verde: `230 passed`, nenhum xfail. Os 34 testes xfail estritos que o QA escreveu para
  QA-013 a QA-026 passam, então as correções declaradas estão presas por teste.
- CI verde no push de `6847dd8` (GitHub Actions, run 50451392817).
- Cobertura de `src/avaliacao`: 97% no total. Por módulo, `fatores.py` caiu para **88%** depois de `6847dd8` (antes
  98%). S1-11.3 pede 90% e foi lido como total, então passa, mas a folga sumiu. Volta a 90% por módulo no S2-09.

### Resultado por item

| Código | Resultado | Commits | Observação |
| --- | --- | --- | --- |
| S1-01 | feito | f1e1461, f93bf24, 8285cba, 6847dd8 | .1 a .4 passaram. `f93bf24`: fonte obrigatória, CUB obrigatório e comando `esquema`. `8285cba`: testes de .2 e .4. `6847dd8`: Infinity e NaN rejeitados (QA-021) |
| S1-02 | feito | f1e1461, f93bf24, d747202, 6847dd8 | .4 passou com o nome `hash_normas()` (critério ajustado acima). O teste com arquivo temporário veio do QA em `d747202`. `6847dd8` criou o bloco `arredondamento` com `conferido: false` |
| S1-03 | feito | f1e1461, 61563c4, 8285cba | valores, bordas e propriedade Hypothesis (`8285cba`) |
| S1-04 | parcial | 61563c4, 6847dd8 | .2, .3 e .4 passaram. **.1 parcial:** só T1 é conferida contra a planilha. T2 a T6 não estão no fixture. `6847dd8` corrigiu a atribuição dos avisos de dado ausente (QA-018). O resto vai para o S2-09 |
| S1-05 | parcial | 61563c4, f93bf24 | .2 e .3 passaram. **.1 parcial:** só os fatores de C3 e o unitário de C1 são conferidos. C2, C4, C5 e C6 vão para o S2-09 |
| S1-06 | feito | 61563c4, f93bf24, 6847dd8 | .1 a .4 passaram. .3 mudou durante o sprint (ver "Decisões"). `f93bf24`: bordas n < 3, desvio zero e n > 30 |
| S1-07 | feito | 61563c4, 8285cba, 6847dd8 | .2 tinha a ressalva QA-019 (texto dos itens 1 e 3), corrigida em `6847dd8` |
| S1-08 | parcial | ba8ef5d, f93bf24, 6847dd8 | .1 a .3 passaram. **.4 parcial:** o aviso "FC arbitrado; observado 0,806" existe, mas não há enquadramento do evolutivo no motor, então o ponto do item 3 não é contado. O restante virou B-040. `6847dd8`: lote vago, arredondamento e método escolhido pelo motor (ver "Decisões") |
| S1-09 | feito | ba8ef5d, f93bf24, 6847dd8 | .1 **falhou** no QA (QA-023) e foi corrigido em `6847dd8`: `hash_entradas` na trilha e fonte nas regras da conclusão. Critério ajustado para `eventos` (acima). A ressalva de .2 (QA-015: mesmo hash de entrada, resultado diferente) também foi corrigida em `6847dd8` |
| S1-10 | feito | ba8ef5d, f93bf24, 8285cba, 6847dd8 | .1 a .4 passaram. Exceção de .3 (traceback com Fd do avaliando = 0, QA-026) corrigida em `6847dd8`. .4 é pulado no CI (REV-020, pendente) |
| S1-11 | parcial | ba8ef5d, 8285cba | .2 e .3 passaram. **.1 parcial:** o fixture tem 26 grandezas e os graus. Faltam n antes e depois, d/s crítico, pontos, Ross, Heidecke, K e Fd do avaliando, FC observado, método adotado, confronto com a Sefaz e piso. O QA cobriu essas linhas em `tests/test_qa_*.py`, fora do teste de referência. Vai para o S2-09 |
| S1-12 | feito | 16ee4e0, efe0d0c, d747202 | .1 a .3 passaram. O recorte do pedido (01/2023 a 11/2026) é mais amplo que os 24 meses do critério, o que foi aceito porque traz mais dados. Pedido enviado em 19/12/2026. O protocolo saiu do Git em `d747202` (REV-018) |

Resumo: **8 feitos** (S1-01, 02, 03, 06, 07, 09, 10, 12), **4 parciais** (S1-04, 05, 08, 11), nenhum não feito.
Três dos quatro parciais (S1-04, 05 e 11) têm a mesma causa: o fixture não traz todas as linhas da planilha.

### Decisões do desenvolvedor que mudaram critérios ou regras de cálculo

Estas decisões mudam o valor ou o texto do laudo. Ficam registradas aqui e passam para a ADR 0004 no S2-10, para
não dependerem de um arquivo de sprint (pendência do REV-008 e do REV-023).

| Decisão | Onde | Critério ou regra afetada | Situação normativa |
| --- | --- | --- | --- |
| Acima de 30 dados, o valor crítico de Chauvenet sai da fórmula z = Φ⁻¹(1 − 1/(4n)), a mesma regra da tabela clássica, com aviso `CHAUVENET_POR_FORMULA`. Repetir o 2,39 de n = 30 subestimaria o crítico | f93bf24 | S1-06.3, alterado em 18/12 (QA-006, REV-006) | regra estatística clássica; fonte do aviso ainda escrita no código (REV-022) |
| Arredondamento meio para cima (não mais meio para o par) com passo de R$ 1.000. Se o ajuste passar de 1% do valor calculado, o passo cai (100, 10, 1) até caber. O passo e a fonte vão para a trilha | 6847dd8 | S1-08.1 (valor adotado "múltiplo de R$ 1.000"). No caso de referência nada muda: R$ 1.466.403,25 vira R$ 1.466.000,00 | limite de 1% no YAML com `conferido: false`; o item da NBR precisa ser conferido no texto (S2-08) |
| Lote vago (sem benfeitoria): o comparativo do terreno vira o valor adotado, com arredondamento, confronto com a Sefaz e piso municipal. O evolutivo fica registrado como "não se aplica" | 6847dd8 | não havia critério; preenche a lacuna QA-016 / REV-015 | sem conflito com a norma; ITCD sobre terreno é caso comum |
| Sem `metodo_adotado` no caso, o motor escolhe (comparativo; se insuficiente, evolutivo) e registra o aviso `METODO_ESCOLHIDO_PELO_MOTOR` com o motivo | 6847dd8 | não havia critério (QA-017 / REV-016) | a escolha do método é do avaliador. O laudo do piloto deve trazer `metodo_adotado` explícito (critério do S2-03) |

### Horas e velocidade

| Medida | Valor |
| --- | --- |
| Planejado | 25 h (12 itens) |
| Entregue, pela estimativa | **23,0 h**: 15,5 h dos 8 itens feitos mais 7,5 h dos parciais (S1-04 2,5 de 3; S1-05 2,0 de 2,5; S1-08 1,5 de 2; S1-11 1,5 de 2) |
| Fora do plano e entregue | comando `conferir` (vindo do REV-002), `formato.py`, correção de 26 defeitos do QA (QA-001 a QA-026) e de 15 achados da revisão (REV-001 a REV-007, REV-010,
REV-013 a REV-019), rascunho do teste de rede dos provedores (`30b54d1`, item do S3, 5 linhas) |
| Horas reais | **não registradas.** Pelos commits, o trabalho cabe entre 18/12 17:34 e 19/12 02:55 (cerca de 9 h 20 de calendário, contando o fim do S0 e duas rodadas de QA e revisão) e terminou 5 dias antes do previsto |
| Velocidade para o S2 | **mantida em 25 h.** O S1 rendeu acima do previsto porque a planilha validada do kit funcionou como especificação executável. O S2 tem regra nova sem planilha de referência (geometria do lote), integração com LibreOffice e dependências do dono nas festas. Uma semana só não basta para recalibrar. Para medir no S3, o S2 registra horas reais por item |

### O que ficou de fora e por quê

| Pendência | Por quê | Destino |
| --- | --- | --- |
| Fixture com todas as linhas da tabela de referência e os fatores das 12 amostras (S1-04.1, S1-05.1, S1-11.1) | a extração de `8285cba` levou só as grandezas agregadas. As linhas que faltam estão cobertas por testes do QA, fora do teste de referência | S2-09 (B-038) |
| Conferência dos YAML com o texto da NBR 14653-2 (blocos `fatores`, `precisao`, `fator_individual`, `arredondamento` com `conferido: false`) | precisa da norma comprada (D-06). Os limites vieram da planilha e de fonte secundária | S2-08 (B-020) |
| Enquadramento do evolutivo (resto de S1-08.4) | não era item do S1 e depende das tabelas do evolutivo no texto da NBR | B-040, fora do caminho do portão (ver backlog) |
| REV-020: o teste de privacidade não olha o histórico e é pulado no CI | sugestão, deixada para o S2. Pesa mais com o repositório público | S2-10 (B-039) |
| REV-021: a origem do fixture não se reproduz pelo repositório; tolerância subiu de 1e-11 para 1e-9 sem justificativa | sugestão | S2-09 (B-038) |
| REV-022: mínimo de 3 dados duplicado no YAML; fontes e o "30" do Chauvenet escritos no código. Inclui o resto do REV-011 (`n < 3` literal em `estatistica.py:21`) | sugestão | S2-10 (B-039) |
| REV-009 (revisão de 18/12): nota da Tabela 3 sobre menos de 5 dados e faixa 0,80–1,25 no item 4 | precisa do texto da norma | S2-08 (B-020) |
| REV-008 (revisão de 18/12): itens citados como entregues sem cumprir o critério; divergências sem ADR | tratado neste fechamento: itens marcados pelo critério, S1-06.3, S1-02.4 e S1-09.1 ajustados, decisões listadas acima. Falta a ADR | S2-10 (B-039) |
| REV-023: pendências menores | (a) e (b) já foram corrigidos por QA-019 e QA-020. (c) `Refs: S3` fora do padrão é registro de processo, sem ação. (d) a mudança de S1-06.3 sem ADR vira a ADR 0004 | S2-10 (B-039) |
| Revisão de `d747202..6847dd8` e nova rodada do QA sobre `6847dd8` | o commit de correção chegou depois dos dois relatórios. As correções estão presas pelos testes do QA, mas nenhum agente leu o diff | S2-00, antes do primeiro item do S2 |

### Tarefas do dono

| Código | Situação em 19/12/2026 |
| --- | --- |
| D-01 vistoria | prevista para 19/12. O dono confirma no início do S2 |
| D-02 domínio | aberta, até 22/12 |
| D-03 pedido LAI | **feita em 19/12** (antes do prazo de 23/12). Resposta até 08/01/2027, prorrogável até 18/01/2027 |
| D-04 amostras | aberta, até 29/12 |
