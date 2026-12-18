# Planejamento do sistema de avaliação de imóveis

Resumo operacional. O documento completo, com pesquisa e fontes, está em
"Planejamento do sistema de avaliação de imóveis" (Claude Docs) — este arquivo é a cópia que os agentes leem.

## Objetivo

Produzir laudos de avaliação de imóveis urbanos conformes à ABNT NBR 14653-1:2019 e 14653-2:2011, do caso ao Word,
com cálculo auditável por máquina, coleta de dados de mercado eficiente e interface que trate UI/UX como prioridade.

Clientes, em ordem: (1) advogados e particulares em revisão de ITCD na Sefaz-GO e inventários; (2) empresas
credenciadas da Caixa, que terceirizam a elaboração do laudo.

## Base normativa e legal (o que o motor precisa respeitar)

- NBR 14653-2:2011: tratamento por fatores (Tabelas 3, 4 e 5) e regressão linear (Tabelas 1 e 2); pressupostos da
  regressão; saneamento de amostras; intervalo de confiança de 80%; campo de arbítrio de ±15%.
- Método evolutivo: VI = (VT + CB) × FC; CB por CUB-GO com BDI e depreciação Ross-Heidecke; FC tirado do mercado.
- CTE-GO art. 77: base do ITCD é o valor de mercado. IN 1.571/2023-GSE: laudo conforme NBR 14653 e Método Comparativo
  Direto sempre que possível; Parecer 1/2024: mínimo de 3 amostras; valores municipais (ITBI/IPTU) como piso no arbitramento.
- Sefaz-GO usa a Tabela FIPE por CEP/logradouro desde 01/09/2025: o laudo sempre confronta o valor com ela.

## Requisitos funcionais

| Código | Requisito | Fase |
| --- | --- | --- |
| RF01 | Criar um caso a partir de um arquivo único com imóvel, documentos, vistoria e parâmetros | F1 |
| RF02 | Gerar a ficha de vistoria a partir do caso, com os pontos de atenção tirados dos documentos | F1 |
| RF03 | Calcular por fatores, incluindo forma, profundidade, testada e frentes múltiplas | F1 |
| RF04 | Gerar o laudo em Word a partir do cálculo, sem números digitados à mão | F1 |
| RF05 | Ajustar regressão linear múltipla com transformações, testes de pressupostos e sinais esperados | F1 |
| RF06 | Enquadrar fundamentação e precisão, com relatório item a item e motivo de cada reprovação | F1 |
| RF07 | Calcular o evolutivo com CUB datado, Ross-Heidecke e fator de comercialização tirado do mercado | F1 |
| RF08 | Gerar a memória de cálculo em Excel, com fórmulas e gráficos de resíduos | F1 |
| RF09 | Montar o relatório fotográfico a partir de uma pasta de fotos com legendas | F1 |
| RF10 | Guardar amostras com fonte, data, print e coordenadas; buscar por raio e tipo | F2 |
| RF11 | Coleta assistida: capturar um anúncio com um clique e pedir confirmação humana | F2 |
| RF12 | Importar feeds XML de imobiliárias e detectar duplicatas e anúncios vencidos | F2 |
| RF13 | Preencher a vistoria no celular, com fotos, GPS e assinatura do acompanhante | F3 |
| RF14 | Painel dos casos: status, prazos e honorários | F3 |

## Requisitos não funcionais

- Auditável por máquina: cada laudo gera uma trilha JSON com hash das entradas, versão do motor e resultado de cada regra.
- Reprodutível: mesma entrada, mesma saída, mesmo hash.
- UI/UX: fluxo de 6 passos (caso → documentos → vistoria → amostras → cálculo → laudo); meta SUS ≥ 80 nos testes.
- Acessível da rede da Volga (ver ADR 0001): a Vercel é bloqueada pelo filtro de lá.
- LGPD: dados de clientes e de anunciantes fora do Git e com acesso restrito.

## Roadmap (250–370 h no total)

| Fase | Conteúdo | Horas | Portão de saída |
| --- | --- | --- | --- |
| F1 — Motor e caso piloto | motor por fatores e regressão, evolutivo, enquadramento, laudo Word, memória Excel, protótipo da interface | 90–130 | laudo do caso piloto entregue e cálculos validados |
| F2 — Coleta de dados | base de amostras com PostGIS, coleta assistida, feeds XML, ITBI via LAI, regras de qualidade | 80–120 | 30 casas comparáveis por laudo em até 45 min |
| F3 — Campo e escala | vistoria no celular, painel de casos, modo credenciada | 80–120 | laudo de credenciada em até 1 h |

## Estratégia de coleta de dados (maior risco)

Quatro camadas: (1) com permissão — feeds XML de imobiliárias parceiras (padrões VivaReal/ZAP e OpenNavent),
corretores, placas em campo e base própria; (2) públicas — ITBI via LAI, Planta de Valores (Lei 9.704/2015),
FipeZAP, OpenStreetMap, IBGE por face de quadra; (3) portais — captura assistida, um anúncio por vez, com confirmação
humana; (4) pagas — licença DataZAP, a avaliar. Raspagem em massa descartada: em estudo do IBAPE, 4.993 registros
raspados viraram 123 imóveis usáveis e o valor ficou cerca de 17,6% abaixo da coleta manual.

Regras de qualidade de toda amostra: fonte e data, print salvo, endereço geocodificado, deduplicação, preço e área
plausíveis, confirmação humana antes de entrar no cálculo.

## Stack

| Camada | Escolha |
| --- | --- |
| Motor | Python 3.12+, pydantic, scipy/statsmodels, pandas, docxtpl, openpyxl, typer |
| Qualidade | uv, ruff, pyright estrito, pytest, Hypothesis, GitHub Actions |
| API | FastAPI, empacotada em contêiner |
| Interface | TypeScript, Next.js (exportação estática), pnpm, Playwright |
| Dados | SQLite na F1; PostgreSQL + PostGIS na F2 |
| Hospedagem | portátil, decidida por teste de rede (ADR 0001) — não Vercel |

## Modelo comercial (hipóteses)

R$ 1.800 por laudo de casa até 300 m²; R$ 2.400 complexo; +30% urgência; R$ 700 parecer.
Credenciadas: R$ 140–180 por laudo, só depois da F2 (exige até 1 h por laudo).
