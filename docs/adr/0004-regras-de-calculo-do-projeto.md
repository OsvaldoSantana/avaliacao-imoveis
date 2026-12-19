# ADR 0004 — Regras de cálculo do projeto que mudam o valor do laudo

- Status: **proposta** (aguarda o aceite do dono, D-13)
- Data: 19/12/2026

## Contexto

A NBR 14653-2 deixa pontos ao critério do avaliador, e a planilha do kit tinha comportamentos implícitos. O motor
precisa de uma regra única e testada para cada um. Toda regra abaixo aparece na trilha com a fonte
"Regra do projeto registrada em docs/adr/0004-regras-de-calculo-do-projeto.md" (ou a fonte normativa, quando há).

## Decisões

| # | Regra | Por quê | Efeito no valor | Teste que prende |
| --- | --- | --- | --- | --- |
| 1 | Chauvenet acima de 30 dados: crítico por z = Φ⁻¹(1 − 1/(4n)), com aviso `CHAUVENET_POR_FORMULA` | a tabela clássica é essa fórmula arredondada; repetir 2,39 de n = 30 subestima o crítico e exclui amostras demais | pode manter amostras que a planilha excluiria | `test_qa_estatistica_bordas.py::test_mais_de_30_dados_usa_formula_de_chauvenet`, `test_conclusao_e_avisos.py::test_chauvenet_por_formula_acima_de_30_dados_gera_aviso` |
| 2 | Arredondamento do valor adotado meio para cima, a R$ 1.000, reduzindo o passo se passar de 1% do calculado; passo na trilha | paridade com a planilha (ARRED do Excel) e limite de 1% (a conferir na NBR, S2-08) | até ±R$ 500 no valor adotado | `test_conclusao_e_avisos.py::test_arredondamento_meio_para_cima_e_limite` |
| 3 | Lote vago: o valor adotado é o do terreno pelo comparativo; evolutivo "não se aplica" | sem benfeitorias, o terreno é o imóvel | sem efeito em casos com edificação | `test_qa_conclusao.py` (lote vago) |
| 4 | Sem `metodo_adotado`: comparativo se houver ≥ 3 amostras, senão evolutivo, com aviso `METODO_ESCOLHIDO_PELO_MOTOR` | o motor não pode inventar valor nem esconder a troca | pode mudar o valor adotado em dezenas de por cento; o aviso obriga a revisão | `test_qa_conclusao.py` (comparativo insuficiente) |
| 5 | Idade acima da vida útil: depreciação limitada ao valor residual, com aviso | Ross com x > 1 dá K > 1, sem sentido físico | evita fator negativo | `test_depreciacao.py::test_idade_acima_da_vida_util_fica_no_residual` |
| 6 | Tolerância de 1e-12 nos limites (fator de área, intervalo dos fatores, precisão) | 130/100 − 1 = 0,30000000000000004 em ponto flutuante; a planilha dá 30% exatos | paridade com a planilha nos limites exatos | `test_fatores.py::test_fator_area_expoente_muda_no_limite_de_30_porcento`, `test_conclusao_e_avisos.py::test_limites_de_enquadramento_com_tolerancia_de_ponto_flutuante` |
| 7 | Itens 1 e 3 da Tabela 3 não informados valem 1 ponto, com aviso | o motor não presume qualidade que o avaliador não declarou | pode baixar o grau de fundamentação | `test_qa_caso_bordas.py` (pontuação ausente) |
| 8 | Fator de comercialização não informado: 1,00, com aviso e o FC observado no mercado | o FC deve vir do mercado; o aviso mostra o observado | evolutivo pode ficar acima do comparativo | `test_conclusao_e_avisos.py::test_fc_arbitrado_avisa_o_fc_observado` |
| 9 | Dado ausente neutraliza o fator (1,00), com aviso separando falta na amostra e falta no avaliando | o laudo declara os fatores não aplicados | depende do dado | `test_fatores.py::test_dado_ausente_neutraliza_e_e_registrado` |
| 10 | Lote descrito por frentes: testada equivalente = soma dos segmentos da frente principal; profundidade equivalente = área / testada; fator de profundidade com Pmi 25 m, Pma 40 m e expoente 0,5 (IBAPE-SP 2011, `conferido: false`) | a NBR não fixa a regra; a do IBAPE-SP é a mais citada, mas os parâmetros são de São Paulo | lote raso ou fundo perde valor; lote de 20 m de profundidade: −10% | `test_geometria.py::test_lote_irregular_de_esquina_tres_segmentos_na_principal`, `test_geometria.py::test_coeficiente_de_profundidade` |
| 11 | Esquina e frentes múltiplas são um fator só (coeficiente de esquina das premissas), registrado na trilha | aplicar os dois contaria duas vezes a mesma vantagem | evita +5% indevido | `test_geometria.py::test_duas_frentes_recebem_um_so_fator` |
| 12 | Fator de forma só com a forma informada e coeficiente com fonte no YAML; sem isso, 1,00 com aviso `FATOR_FORMA_NAO_APLICADO` | não há coeficiente com fonte para lote irregular em Goiânia | nenhum hoje; o laudo declara o fator não aplicado | `test_geometria.py::test_forma_sem_coeficiente_nao_e_aplicada_e_avisa` |
| 13 | Importação do CSV: unitário bruto fora de 0,50 a 2,00 da mediana do tipo, ou duplicata, entra com `usar = false` até o avaliador confirmar | triagem da coleta; erro de digitação de preço ou área é o mais comum | tira do cálculo amostra suspeita até a revisão humana | `test_importacao.py::test_faixa_de_plausibilidade_nos_dois_limites`, `test_importacao.py::test_aviso_de_qualidade_so_entra_no_calculo_com_confirmacao` |

## Consequências

- Mudar qualquer regra acima exige mudar esta ADR e o teste correspondente no mesmo commit.
- O laudo gerado pelo motor (S3) cita esta ADR na seção de metodologia quando uma regra for aplicada.
