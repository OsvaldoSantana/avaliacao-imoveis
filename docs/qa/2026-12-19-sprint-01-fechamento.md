# QA — Sprint 1, fechamento (19/12/2026)

- Base verificada: `main` em `8285cba`, com as correções de `f93bf24`. A árvore de trabalho estava limpa, salvo
  `docs/revisoes/2026-12-19-f93bf24-8285cba.md`, ainda não versionado.
- Escopo: (1) confirmar cada correção da seção "Correções" de `docs/qa/2026-12-18-sprint-01.md`; (2) verificar todos
  os critérios de aceite de `docs/sprints/sprint-01.md`; (3) procurar defeitos nas partes novas (`conferir`,
  `--saida`, conclusão, Sefaz e bases municipais, explicações do enquadramento, avisos da trilha, mensagens de erro).
- Portão: `scripts/verificar.sh` **verde**. Ruff, formato e pyright estrito sem erro; `190 passed, 34 xfailed`.
  Cobertura de `src/avaliacao` subiu de 96% para 98%.
- Nada foi alterado em `src/`. Nenhum commit foi feito.

## Como foi executado

```bash
uv run avaliacao calcular casos/exemplos/sintetico-01.json --saida /tmp/qa/s1      # código 0
uv run avaliacao conferir casos/exemplos/sintetico-01.json /tmp/qa/s1/resultado.json
uv run avaliacao esquema > /tmp/qa/caso.schema.json    # validado com jsonschema (Draft 2020-12)
scripts/verificar.sh
uv run pytest tests/test_qa_conferir_saida.py tests/test_qa_conclusao.py \
  tests/test_qa_trilha_avisos.py tests/test_qa_entradas_normas.py --runxfail   # cada xfail falha pelo motivo do reason
```

Também gerei variantes do sintético em `/tmp/qa/casos/` e scripts de sondagem em `/tmp/qa/probe/`, ambos fora do
repositório. Rodei a CLI sobre cada variante e comparei `resultado.json` e `trilha.json` de duas execuções com
`PYTHONHASHSEED` diferentes (`cmp`: idênticos).

## 1. Correções do relatório anterior

| Defeito | Situação | Evidência (execução real) |
| --- | --- | --- |
| QA-001 | confirmado | `unitario_adotado_terreno: 2000`: código 2, `terreno: unitário adotado 2000.00 fora do campo de arbítrio [948.16; 1282.81]`. A formatação do número continua americana (QA-020) |
| QA-002 | confirmado | sem `cub`: código 2, `(caso): Value error, CUB ausente no caso, mas os padrões ['A', 'B', 'N'] são usados` |
| QA-003 | confirmado | 2 terrenos: `— INSUFICIENTE`, `precisão sem grau`, aviso na trilha. Lista vazia: aviso `Caso insuficiente…`, código 0. Ressalva: com 1 casa, a CLI não traz nenhuma linha dizendo que não há valor adotado; só falta a linha `VALOR ADOTADO` |
| QA-004 | confirmado | todos os terrenos com `usar=false`: código 0, avisos `AMOSTRA_NAO_USADA` e `INSUFICIENTE`, sem exceção |
| QA-005 | confirmado | 5 transações a R$ 301.000 e 1 oferta a R$ 301.000/0,9: 0 excluídas |
| QA-006 | decidido e confirmado | 31 terrenos: aviso `CHAUVENET_POR_FORMULA`; o critério S1-06.3 foi alterado no sprint |
| QA-007 | **parcial** | as linhas da CLI saem em formato brasileiro (`520,00 m²`, `1.520,00 m²`, `FC 1,00`, `+24,1%`). Os textos de aviso e de erro que a CLI mostra continuam americanos (`divergem +24.1%`, `0.50 a 2.00`, `2000.00`). Ver QA-020 |
| QA-008 | confirmado | `--saida` numa pasta que não existe cria a pasta. Gravar sobre um arquivo existente dá código 2 com mensagem |
| QA-009 | confirmado | arquivo com BOM é aceito; UTF-16 dá `o arquivo não está em UTF-8`. Com `estado: "CPF-123.456.789-00"`, a mensagem mostra só `avaliando.estado: Input should be…`, sem repetir o valor. As mensagens continuam em inglês (observação) |
| QA-010 | confirmado | sem `pontuacao_*`: 4 avisos `PONTUACAO_NAO_INFORMADA`, 7 e 6 pontos. O texto da explicação ficou ambíguo (QA-019) |
| QA-011 | confirmado, com ressalva | aviso `EVOLUTIVO_NAO_CALCULADO` com o que falta. O FC informado e ignorado aparece só em `detalhes.fc_informado`; a descrição mostrada na CLI não fala disso |
| QA-012 | confirmado | `VALOR ADOTADO (comparativo): R$ 1.466.000,00` |

## 2. Critérios de aceite

Legenda: **passou** · **parcial** (atende em parte ou falta o teste exigido) · **falhou**.

| Critério | Resultado | Comando / evidência |
| --- | --- | --- |
| S1-01.1 sintético valida em `Caso` | passou | fixture `caso_sintetico`; `avaliacao calcular` dá código 0 |
| S1-01.2 área ≤ 0, estado, padrão sem CUB, sem data, sem fonte | passou | `test_modelos.py::test_caso_invalido_aponta_o_campo` (6 casos); área −5 também rejeitada na CLI |
| S1-01.3 `usar = false` aceito e fora do cálculo | passou | `test_amostra_desmarcada_nao_entra_no_calculo` |
| S1-01.4 `avaliacao esquema` | passou | `uv run avaliacao esquema > /tmp/qa/caso.schema.json`; `check_schema` e `validate` do sintético OK |
| S1-02.1 todo bloco com `fonte` | passou | `test_todo_bloco_de_norma_tem_fonte` |
| S1-02.2 tabelas e premissas por valor | passou | antes havia só parte dos valores testados; agora `test_qa_entradas_normas.py::test_normas_e_premissas_por_valor` cobre a lista inteira |
| S1-02.3 sem literais normativos no código | passou | `test_sem_numeros_normativos_no_codigo` |
| S1-02.4 `normas.hash()` estável e sensível a um byte | parcial | a função se chama `hash_normas()`, não `hash()`. Faltava o teste com arquivo temporário; QA adicionou `test_hash_das_normas_muda_com_um_byte` (passa nos 3 YAML) |
| S1-02.5 `conferido: false` | passou | `fatores`, `precisao` e `fator_individual` (`test_blocos_a_conferir_estao_marcados`). As Tabelas 7 e 8 não estão no YAML porque o enquadramento do evolutivo não existe (ver S1-08.4) |
| S1-03.1 a S1-03.3 Ross-Heidecke | passou | `test_depreciacao.py` (valores, bordas, Hypothesis) |
| S1-04.1 fatores das 6 amostras de terreno | parcial | só T1 é conferida contra a planilha (`test_amostra_t1_da_planilha`). As outras 5 não estão no fixture e não há como conferi-las sem a planilha do kit. Unitário bruto e oferta de T1: teste QA |
| S1-04.2 expoente 0,25 / 0,125 e limite | passou | `test_fator_area_expoente_muda_no_limite_de_30_porcento` |
| S1-04.3 dado ausente neutraliza e avisa | passou | `test_dado_ausente_neutraliza_e_e_registrado`. A atribuição do aviso tem problema (QA-018) |
| S1-04.4 amostra idêntica → fatores 1,00 | passou | Hypothesis em `test_fatores.py`. QA adicionou a versão para casa (`test_casa_identica_ao_avaliando_tem_todos_os_fatores_iguais_a_1`) |
| S1-05.1 fatores das 6 casas | parcial | só os fatores de C3 são conferidos contra a planilha. O unitário de C1 (3.571,43) ganhou teste QA; as demais casas não estão no fixture |
| S1-05.2 razão de CUB e de Fd | passou | `test_fator_padrao_e_razao_de_cub`, `test_fatores_da_amostra_c3` |
| S1-05.3 padrão sem CUB → erro claro | passou | ver QA-002 acima |
| S1-06.1 números de terreno e imóvel | passou | `test_referencia_planilha.py::test_grandeza` (tolerância 1e-9) |
| S1-06.2 Chauvenet uma vez | passou | `test_chauvenet_e_aplicado_uma_unica_vez` |
| S1-06.3 n < 3, desvio zero, n > 30 | passou | testes QA anteriores, agora sem xfail; CLI com 1, 2 e 31 amostras |
| S1-06.4 adotado fora do campo → erro | passou | `test_unitario_adotado_fora_do_campo_e_erro`; CLI com código 2 |
| S1-07.1 pontos e graus da referência | passou | `test_graus_e_saneamento`; pontos 9 e 8 no teste QA |
| S1-07.2 regra e motivo por item | passou, com ressalva | `explicacoes` com os 4 itens no resultado e na trilha (teste QA). O texto dos itens 1 e 3 não distingue ponto informado de ponto por padrão (QA-019) |
| S1-07.3 itens 1 e 3 ausentes → 1 ponto e aviso | passou | `test_pontuacao_ausente_entra_com_1_ponto` |
| S1-07.4 precisão nos 4 intervalos e nos limites | passou | `test_enquadramento.py::test_precisao` |
| S1-08.1 VT, custo novo, CB, VT + CB, FC observado, adotado | passou | `test_referencia_planilha.py`, `test_fc_arbitrado_avisa_o_fc_observado`; FC observado e método no teste QA |
| S1-08.2 divergência > 15% avisa | passou | aviso `DIVERGENCIA_METODOS` e `conclusao.divergencia_metodos` no resultado |
| S1-08.3 piso municipal acima e abaixo | passou | `test_piso_municipal`; testes QA do limite exato e da maior entre várias bases |
| S1-08.4 FC arbitrado avisa e conta 1 ponto no item 3 do evolutivo | parcial | o aviso existe (`FC observado no mercado: 0,806`). "Conta 1 ponto" existe só no texto: não há enquadramento do evolutivo no motor |
| S1-09.1 chaves da trilha | **falhou** | `trilha.json` não tem `hash_entradas` (só o `resultado.json` tem). As regras `CONCLUSAO` e `CONFRONTO_SEFAZ` não têm fonte normativa. QA-023 |
| S1-09.2 reprodutibilidade | passou, com ressalva | `cmp` de duas execuções da CLI: idênticas; teste com `PYTHONHASHSEED`. Não há horário de geração. Ressalva: o mesmo `hash_entradas` pode dar resultados diferentes (QA-015) |
| S1-09.3 um valor muda o hash | passou | `test_mudar_um_valor_de_amostra_muda_o_hash` |
| S1-10.1 código 0, adotado, métodos, graus | passou | CLI e `test_cli_imprime_valores_em_reais_no_formato_brasileiro` |
| S1-10.2 `--saida` grava os dois arquivos | passou | `test_cli_calcula_e_grava`; teste QA com `res.json`, `RES.JSON` e `res` |
| S1-10.3 caso inválido → código 2, campo, sem traceback | passou | `test_json_invalido_sai_com_codigo_2_sem_traceback` e outros. **Exceção:** com Fd do avaliando = 0, sai traceback (QA-026) |
| S1-10.4 termos proibidos | passou | `test_privacidade.py` rodou nesta máquina (arquivo presente), sem achados. No CI ele é pulado |
| S1-11.1 uma linha da tabela por `pytest.param` | parcial | faltam no fixture: n antes/depois, d/s crítico 1,73, pontos 9/8, Ross/Heidecke/K/Fd do avaliando, FC observado, método adotado, confronto com a Sefaz (−33,36%) e piso. QA cobriu essas linhas em `test_qa_entradas_normas.py` e `test_qa_conclusao.py::test_confronto_da_tabela_de_referencia`, mas o critério pede tudo no teste de referência |
| S1-11.2 `origem` no fixture | passou | `test_origem_registrada` |
| S1-11.3 portão verde, cobertura ≥ 90% | passou | 98% no total; menor módulo: `trilha.py` com 91% |
| S1-12.1 texto do pedido LAI | passou | base legal, campos, CSV, anonimização. O recorte (01/2023 a 11/2026) é mais amplo que os 24 meses pedidos |
| S1-12.2 formato de captura e CSV-modelo | passou | todos os campos exigidos estão presentes; não há colunas de contato |
| S1-12.3 protocolo | passou | protocolado em 19/12/2026 (D-03) |

## 3. Defeitos novos

| Código | Sev. | Resumo | Cruzamento |
| --- | --- | --- | --- |
| QA-013 | alta | `conferir` diz "Confere" para um `resultado.json` com o conteúdo adulterado | REV-013 |
| QA-014 | média | `conferir` com `resultado.json` malformado: traceback e código 1, o mesmo código de "não confere" | — |
| QA-015 | média | `hash_entradas` igual para entradas que o motor trata de forma diferente (campo omitido × explícito) | — |
| QA-016 | média | caso só de terreno (lote vago) fica sem conclusão e sem valor adotado | REV-015 |
| QA-017 | média | comparativo insuficiente: a conclusão passa ao evolutivo em silêncio | REV-016 |
| QA-018 | baixa | avisos repetidos ou mal atribuídos na trilha | — |
| QA-019 | baixa | a explicação dos itens 1 e 3 diz "informado pelo avaliador" mesmo quando o ponto veio do padrão | — |
| QA-020 | baixa | formato americano nos textos de aviso e de erro mostrados pela CLI (resíduo de QA-007) | — |
| QA-021 | média | `Infinity` é aceito na validação: `resultado.json` sai com `Infinity` (JSON inválido) ou com um erro sem explicação | — |
| QA-022 | média | premissas sem limites e sem registro: valor adotado de R$ 0,00 com código 0; premissa alterada não aparece na trilha | — |
| QA-023 | baixa | `trilha.json` fora do S1-09.1: sem `hash_entradas`; regras `CONCLUSAO` e `CONFRONTO_SEFAZ` sem fonte | — |
| QA-024 | baixa | o confronto com a Sefaz cita "Tabela FIPE" (tabela de veículos) | — |
| QA-025 | baixa | `metodo_adotado = evolutivo` sem evolutivo: o erro não diz o que faltou | — |
| QA-026 | média | Fd do avaliando = 0 (residual 0 e idade ≥ vida útil): `ZeroDivisionError` com traceback, código 1 | REV-014 (confirmado de forma independente) |

### QA-013 — `conferir` aceita resultado adulterado (alta)

- Reproduzir: `avaliacao calcular casos/exemplos/sintetico-01.json -o /tmp/qa/s1`. Em `resultado.json`, trocar
  `conclusao.valor_adotado` para `999000.0` e `imovel.valor` para `1.0`, mantendo `hash_resultado`. Depois rodar
  `avaliacao conferir casos/exemplos/sintetico-01.json /tmp/qa/adulterado-valor.json`.
- Esperado: `NÃO confere`, código diferente de 0. O comando existe para detectar exatamente isso.
- Obtido: `Confere: resultado 74be0feac41a reproduzido.`, código 0. O mesmo vale para grau, amostra e trilha
  adulterados, e o `trilha.json` nem é lido.
- Causa: `cli.conferir` compara só `gravado["hash_resultado"]` com o recalculado.
- Correção sugerida: comparar o conteúdo, não só o campo de hash. O teste
  `test_hash_gravado_e_recalculavel_a_partir_do_conteudo_gravado` mostra que
  `sha256(json_canonico(gravado − hash_resultado − ambiente − hash_arquivo_caso))` reproduz o hash gravado. Basta
  exigir que esse valor, o campo gravado e o recálculo sejam os três iguais. Também dá para comparar
  `calculo_dict(res)` com o conteúdo gravado.
- Teste: `test_qa_conferir_saida.py::test_conferir_falha_com_conteudo_adulterado_e_hash_mantido` (4 casos).

### QA-014 — `conferir` com `resultado.json` malformado (média)

- Reproduzir: `avaliacao conferir casos/exemplos/sintetico-01.json X`, com X contendo `[1, 2]`, JSON truncado,
  arquivo vazio, Latin-1 ou UTF-8 com BOM.
- Esperado: código 2 e mensagem em português, como no `calcular`.
- Obtido: traceback do Typer (`AttributeError`, `JSONDecodeError`, `UnicodeDecodeError`) e código 1, o mesmo de
  "não confere". Um script que chame o `conferir` não distingue fraude de arquivo quebrado. O BOM, aceito no caso
  desde QA-009, é recusado no resultado.
- Teste: `test_conferir_com_resultado_malformado_sai_com_codigo_2_sem_traceback` (5 casos).

### QA-015 — mesmo `hash_entradas`, resultado diferente (média)

- Reproduzir: no sintético, (a) remover `avaliando.esquina` e (b) declarar `"esquina": false`. Fazer o mesmo com
  `topografia` (omitida × `"plano"`) e com `fator_comercializacao` (omitido × `1.0`).
- Esperado: entradas com o mesmo `hash_entradas` produzem o mesmo resultado. Essa é a promessa da trilha (S1-09).
- Obtido: `hash_entradas` igual (`c81e2749fca8`) e `hash_resultado` diferente (`f12146b7ae10` × `fd09815319d2`).
  O motor decide avisos por `model_fields_set` (`PADRAO_DO_AVALIANDO`, `FC_ARBITRADO`), mas o hash usa
  `model_dump()` com os padrões já preenchidos. Os valores em R$ não mudam; a trilha muda.
- Correção possível: incluir no hash o que o motor considera, por exemplo os campos informados, ou deixar de
  depender de `model_fields_set`, usando `None` como "não informado" no modelo.
- Teste: `test_qa_trilha_avisos.py::test_mesmo_hash_de_entrada_implica_mesmo_resultado` (3 casos).

### QA-016 — lote vago sem valor adotado (média)

- Reproduzir: sintético sem `amostras_imovel` e sem `cub`, e avaliando sem `area_construida`, `padrao`,
  `idade_aparente` e `estado`.
- Esperado: conclusão pelo comparativo do terreno, com arredondamento, confronto com a Sefaz e piso. ITCD sobre
  terreno é caso comum.
- Obtido: `conclusao = None`. A CLI não imprime `VALOR ADOTADO`, e o único aviso diz que o evolutivo não foi
  calculado por falta de "CUB, benfeitorias", o que confunde num lote sem construção. `concluir()` só recebe o
  comparativo do imóvel.
- Teste: `test_qa_conclusao.py::test_lote_vago_tem_valor_adotado`.

### QA-017 — troca silenciosa para o evolutivo (média)

- Reproduzir: sintético com 2 casas e sem `metodo_adotado`.
- Esperado: aviso de que o comparativo é insuficiente e de que o laudo adotou o evolutivo, ou nenhuma conclusão
  sem decisão explícita do avaliador.
- Obtido: `VALOR ADOTADO (evolutivo): R$ 1.820.000,00`. A regra `CONCLUSAO` diz só "Valor adotado pelo método
  evolutivo, arredondado". O laudo sai pelo evolutivo, com FC arbitrado em 1,00 e sem confronto entre métodos.
- Teste: `test_troca_automatica_para_o_evolutivo_e_avisada`.

### QA-018 — avisos repetidos ou mal atribuídos (baixa)

- Reproduzir e obter:
  1. `avaliando.idade_aparente = 80`: dois avisos para o mesmo fato, `Avaliando: idade acima da vida útil…` e
     `Edificação principal: idade acima da vida útil…`, porque a edificação principal é o próprio avaliando.
  2. Uma amostra com `usar=false` no terreno e outra no imóvel: duas linhas idênticas
     `! Amostras marcadas para não usar`, sem método nem ids na descrição.
  3. Avaliando sem `indice_local` (ou sem `estado`): 12 avisos `Amostra Tn/Cn: fatores sem dado, aplicados como
     1,00`. O dado que falta é do avaliando, não da amostra, e o fator neutralizado não aparece na descrição.
- Esperado: um aviso por causa, atribuído ao objeto certo e com o método no texto.
- Testes: `test_idade_acima_da_vida_util_do_avaliando_avisa_uma_vez`,
  `test_amostras_nao_usadas_de_terreno_e_imovel_nao_geram_texto_identico`,
  `test_dado_ausente_no_avaliando_e_avisado_uma_vez_e_atribuido_ao_avaliando`.

### QA-019 — explicação ambígua dos itens 1 e 3 (baixa)

- Reproduzir: comparar `pontuacao_terreno` informada como 1/1 com `pontuacao_terreno` ausente.
- Obtido: nos dois casos, `caracterização do avaliando: 1 ponto(s), informado pelo avaliador (ou 1 ponto por
  padrão, com aviso)`. O texto vai para o laudo e afirma que o avaliador informou algo que ele não informou.
- Esperado: textos diferentes, por exemplo "não informado; adotado 1 ponto". Falta também a regra aplicada
  (o que a Tabela 3 exige para cada grau), que S1-07.2 pede por item.
- Teste: `test_explicacao_distingue_ponto_informado_de_ponto_por_padrao`.

### QA-020 — formato americano em avisos e erros (baixa)

- Obtido: `Evolutivo e comparativo divergem +24.1% (limite 15%)` aparece na CLI do caso de referência;
  `fator isolado fora de 0.50 a 2.00`; `unitário adotado 2000.00 fora do campo de arbítrio [948.16; 1282.81]`.
- Esperado: `+24,1%`, `0,50 a 2,00`, `2.000,00 … [948,16; 1.282,81]`. Onde: `conclusao.py` (`:+.1%`),
  `fatores.registrar_avisos` (`:.2f`), `calculo._tratar` (`:.2f`).
- Testes: `test_avisos_mostrados_na_cli_usam_formato_brasileiro`, `test_aviso_de_fator_fora_do_intervalo_usa_virgula`,
  `test_erro_do_campo_de_arbitrio_usa_formato_brasileiro`.

### QA-021 — valores não finitos aceitos (média)

- Reproduzir: no JSON do caso, `"outras_benfeitorias": Infinity` (o `json.dump` do Python escreve isso a partir de
  `float('inf')`).
- Obtido: código 0, `Evolutivo: R$ inf`, `Divergência … +inf%`, e um `resultado.json` com `Infinity`, que não é
  JSON válido (RFC 8259) e falha em leitores estritos. O `hash_resultado` também é calculado sobre esse texto.
  Com `preco: Infinity` ou `cub.N: Infinity`, a CLI sai com código 2 e `inf or nan encountered in data`, sem dizer
  qual campo. `PositiveFloat` aceita `inf` porque o pydantic tem `allow_inf_nan` ligado por padrão.
- Esperado: `ValidationError` com o nome do campo (por exemplo, `allow_inf_nan=False` no `ConfigDict` de `_Modelo`).
- Teste: `test_valor_nao_finito_e_rejeitado_na_validacao` (6 campos).

### QA-022 — premissas sem limites e sem registro (média)

- Reproduzir: `"premissas": {"fator_oferta": 1e-7}`.
- Obtido: código 0 e `VALOR ADOTADO (comparativo): R$ 0,00`. Expoente de área negativo e
  `limite_diferenca_area: 5` também passam. Com `fator_oferta: 0.80`, nenhum evento da trilha e nenhum campo do
  `resultado.json` registra a premissa usada: ela só existe no arquivo do caso, por trás do `hash_entradas`. A
  docstring de `Premissas` diz que o laudo deve justificá-las.
- Esperado: limites de plausibilidade nas premissas, como faixa para `fator_oferta` e expoentes positivos; valor
  adotado nunca igual a zero; aviso (ou regra com os valores) quando uma premissa difere do padrão.
- Testes: `test_premissa_absurda_nao_gera_valor_adotado_zero`,
  `test_premissa_diferente_do_padrao_fica_registrada_na_trilha`.

### QA-023 — `trilha.json` fora do S1-09.1 (baixa)

- Obtido: `trilha.json` tem `ambiente` (com `versao_motor` e `hash_normas`), `hash_resultado` e `eventos`, mas não
  tem `hash_entradas`: quem recebe só a trilha não sabe a que entrada ela se refere. As regras `CONCLUSAO` e
  `CONFRONTO_SEFAZ` têm `fonte: null`. A estrutura `eventos` com `tipo` no lugar das listas `regras` e `avisos` é
  aceitável, mas o gerente deveria alinhar o texto do critério a ela.
- Teste: `test_trilha_gravada_tem_as_chaves_do_criterio_s1_09_1`.

### QA-024 — "Tabela FIPE" no confronto com a Sefaz (baixa)

- Obtido: regra `CONFRONTO_SEFAZ` com a descrição `Confronto com o valor da Sefaz (Tabela FIPE)`. A Tabela FIPE é
  de veículos; o valor de referência da Sefaz para imóvel no ITCD vem de outra base. Esse texto vai para a trilha
  e para o laudo. A regra também não tem fonte (IN 1.571/2023-GSE).
- Teste: `test_confronto_sefaz_nao_cita_tabela_de_veiculos`.

### QA-025 — erro do método evolutivo sem a causa (baixa)

- Reproduzir: sintético sem `avaliando.estado` e com `"metodo_adotado": "evolutivo"`.
- Obtido: código 2, `método adotado 'evolutivo' sem valor calculado`. O aviso `EVOLUTIVO_NAO_CALCULADO`, que dizia
  o que falta, se perde junto com a trilha quando a exceção sobe.
- Esperado: a mensagem de erro inclui o que faltou (aqui, benfeitorias ou o estado do avaliando).
- Teste: `test_erro_do_metodo_evolutivo_diz_o_que_faltou`.

### QA-026 — Fd do avaliando = 0 quebra com traceback (média)

- Reproduzir: `"premissas": {"valor_residual": 0.0}` e `avaliando.idade_aparente` igual a 70 ou 80.
- Obtido: `ZeroDivisionError: float division by zero` em `estimar` (média 0), traceback e código 1. A checagem de
  REV-007 cobre só o Fd da amostra, e a CLI só captura `ValueError`.
- Esperado: código 2 com mensagem clara, como na amostra (S1-10.3).
- Teste: `test_qa_entradas_normas.py::test_avaliando_com_fd_zero_sai_com_codigo_2_sem_traceback` (2 casos).
  É o mesmo cenário de REV-014, reproduzido de forma independente.

## 4. Testes adicionados

| Arquivo | Passam | xfail estrito | Cobre |
| --- | --- | --- | --- |
| `tests/test_qa_conferir_saida.py` | 15 | 10 | `conferir`: o próprio resultado, o caso reformatado, resultado de outro caso (preço, id, estado, pontuação), hash adulterado, hash ausente, hash recalculável a partir do conteúdo gravado; `--saida` com `res.json`, `RES.JSON` e `res`, sobre arquivo existente; duas execuções gravam bytes idênticos; trilha × resultado; QA-013, QA-014, QA-023 |
| `tests/test_qa_conclusao.py` | 12 | 4 | confronto da referência (−33,36%, piso OK), maior base municipal, piso no limite exato, ausência de confronto, Sefaz na CLI, método evolutivo adotado, evolutivo sem valor (código 2), comparativo insuficiente, lote vago sem quebra; propriedades: adotado múltiplo de R$ 1.000 e a no máximo R$ 500 do calculado, conclusão acompanha a escala dos preços; QA-016, QA-017, QA-024, QA-025 |
| `tests/test_qa_trilha_avisos.py` | 4 | 10 | caso de referência sem aviso repetido, explicações com os 4 itens na trilha, texto do item 2 no grau III, texto do item 4 fora do grau III; QA-015, QA-018, QA-019, QA-020 |
| `tests/test_qa_entradas_normas.py` | 12 | 10 | normas e premissas por valor (S1-02.2), `conferido: false`, hash das normas muda com um byte em cada YAML (arquivos temporários), linhas da referência fora do fixture (contagens, crítico, pontos, Ross/Heidecke/K/Fd, FC observado, método, unitários de T1 e C1); propriedades: casa idêntica ao avaliando tem fatores 1,00 e a ordem das amostras não muda valores nem graus; resultado em JSON estrito; QA-021, QA-022, QA-026 |

Total: 43 testes novos que passam e 34 xfail estritos. Rodei todos os xfail com `--runxfail`, e cada um falha
pelo motivo do `reason`. Quando um defeito for corrigido, o teste dele vira XPASS e quebra o portão: remova o
`xfail` no mesmo commit `fix:` (`Refs: QA-NNN`).

Cobertura de `src/avaliacao`: 98% (antes 96%). `cli.py` e `conclusao.py` chegaram a 100%. Linhas ainda
descobertas: `calculo.py` 69, 121, 228 e 306; `depreciacao.py` 34; `enquadramento.py` 49; `estatistica.py` 28;
`evolutivo.py` 34–35; `fatores.py` 100, 106–107, 111–112 e 155; `modelos.py` 82; `trilha.py` 70, 79–80 e 87–88.

## 5. Observações sem defeito aberto

- **Arredondamento** (também em REV-017): `round()` leva o meio para o par (1.466.500 → 1.466.000; 1.467.500 →
  1.468.000). Isso coincide com a regra de desempate da NBR 5891, mas precisa estar escrito. Arredondar ao mais
  próximo pode jogar o adotado abaixo do piso mesmo com o calculado acima: calculado 1.466.403, piso 1.466.200,
  adotado 1.466.000 com aviso `PISO_MUNICIPAL`. O dono decide se, nesse caso, arredonda para cima.
- `conferir` não olha `hash_arquivo_caso` nem `trilha.json`. Quando não confere, também não diz se o motivo é outra
  versão do motor ou das normas, embora o `ambiente` gravado permita dizer.
- `--saida x.json` vira a pasta `x/`, como a ajuda descreve. Arquivos já existentes são sobrescritos sem aviso. Erro
  de gravação aparece como "Erro no caso …", embora o problema seja a pasta de destino.
- Não há horário de geração na trilha. S1-09.2 fica atendido por omissão; convém registrar o horário fora do hash.
- As mensagens de validação seguem em inglês (`Input should be greater than 0`, `Value error, …`).
- A CLI não mostra os tracebacks com variáveis locais porque o padrão do Typer 0.29 é
  `pretty_exceptions_show_locals=False`. Convém fixar isso em `typer.Typer(...)`, para não depender da versão:
  com variáveis locais, um traceback despejaria o caso do cliente.
- Os limites de enquadramento e de precisão comparam floats sem tolerância (`0.30000000000000004` vira grau II).
  O fator de área já tem tolerância; o enquadramento deveria seguir a mesma regra.
- `data_referencia` aceita 1900 e 2999, e `data_coleta` não é comparada com a data de referência.
- Um método insuficiente continua mostrando unitário e valor na CLI, marcado `— INSUFICIENTE`. Está aceitável, mas
  o laudo não pode usar esse valor.

## Correções (desenvolvedor, 19/12/2026)

Todos os defeitos QA-013 a QA-026 foram corrigidos; os testes deixaram de ser xfail.

| Defeito | Como |
| --- | --- |
| QA-013 | `conferir` compara o conteúdo campo a campo e a `trilha.json` ao lado; lista os campos que divergem |
| QA-014 | arquivo ilegível, lista ou objeto que não é resultado: código 2, sem traceback |
| QA-015 | campos omitidos cujo padrão gera aviso entram no hash das entradas (`_presumidos`) |
| QA-016 | lote vago: o comparativo do terreno vira o valor adotado; evolutivo "não se aplica" na trilha |
| QA-017 | troca para o evolutivo gera aviso `METODO_ESCOLHIDO_PELO_MOTOR` com o motivo |
| QA-018 | avisos idênticos entram uma vez; dado ausente no avaliando gera um aviso por método |
| QA-019 | explicação distingue ponto informado de ponto por padrão |
| QA-020 | textos de aviso e erro no formato brasileiro (`formato.py`) |
| QA-021 | Infinity e NaN rejeitados na validação; JSON gravado com `allow_nan=False` |
| QA-022 | premissas com faixas de sanidade; premissa diferente do padrão gera aviso |
| QA-023 | `trilha.json` com `hash_entradas`; regras da conclusão e do confronto com fonte |
| QA-024 | confronto descrito como "valor de referência da Sefaz-GO" |
| QA-025 | erro do método adotado diz o que faltou |
| QA-026 | Fd do avaliando zero: erro claro, código 2 |
