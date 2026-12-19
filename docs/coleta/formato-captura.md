# Formato de captura de amostras (F1)

Até a base com PostGIS da F2, as amostras de mercado são capturadas num CSV por caso, que o motor importa
(item do sprint 2). Modelo: `casos/exemplos/captura-modelo.csv`. Separador `;`, decimal com vírgula, UTF-8.

| Coluna | Obrigatória | Conteúdo |
| --- | --- | --- |
| `id` | sim | código único no caso (T1, C1…) |
| `tipo` | sim | `terreno` ou `casa` |
| `fonte` | sim | URL do anúncio, "placa", "corretor", "ITBI (LAI)" |
| `data_coleta` | sim | AAAA-MM-DD |
| `print` | sim | caminho do print salvo (`prints/T1.png`) |
| `endereco` | sim | endereço ou face de quadra (sem número de apartamento ou nome de pessoa) |
| `lat`, `lon` | não | coordenadas, se houver |
| `natureza` | sim | `oferta` ou `transacao` |
| `preco` | sim | R$ |
| `area_terreno` | sim para terreno | m² |
| `area_construida` | sim para casa | m² |
| `testada` | não | m |
| `padrao` | não | `B`, `N` ou `A` |
| `idade_aparente` | não | anos |
| `estado` | não | `a` a `h` (Heidecke) |
| `esquina` | não | `S` ou `N` |
| `topografia` | não | `plano`, `aclive_leve`, `declive_leve`, `aclive_acentuado`, `declive_acentuado` |
| `indice_local` | não | mesmo critério para todas as amostras (ex.: R$/m² da Planta de Valores da face de quadra) |
| `usar` | sim | `S` ou `N` |
| `confirmada` | não | `S` depois que o avaliador conferiu o aviso de qualidade da amostra (duplicata ou unitário fora da faixa) |

Não registrar contato de anunciante (nome, telefone) no CSV: fica no sistema de origem, fora do Git (LGPD).

## Importação

```bash
uv run avaliacao importar captura.csv --caso base.json --saida caso.json   # --sobrescrever para substituir
```

As amostras do CSV substituem as do caso base. O relatório traz linhas lidas, importadas, com `usar = false` e
rejeitadas, e nunca repete o conteúdo das células: só linha, id e nome da coluna.

| Situação | Efeito |
| --- | --- |
| coluna obrigatória vazia ou ausente, número, data ou opção inválida, preço ou área ≤ 0, id repetido | linha rejeitada |
| coluna de contato (`nome`, `telefone`, `email`, `anunciante`, `contato`…) ou desconhecida | nada é importado, código 2 |
| mesma URL de fonte, ou mesmo endereço, preço e área de uma linha anterior | `usar = false`, aviso `AMOSTRA_DUPLICADA` |
| unitário bruto fora de 0,50 a 2,00 da mediana do tipo (com 3 amostras ou mais) | `usar = false`, aviso `UNITARIO_IMPLAUSIVEL` |
| amostra com um dos dois avisos acima e `confirmada = S` | mantém o `usar` do CSV, aviso `AVISO_CONFIRMADO` |
| `data_coleta` depois da data de referência do caso | só aviso `DATA_COLETA_POSTERIOR`: justificar no laudo |
| coluna que não se aplica ao tipo (testada numa casa, padrão num terreno) | ignorada, aviso `COLUNA_IGNORADA` |

O importador nunca troca `usar = N` por `S`. A faixa de plausibilidade fica em
`src/avaliacao/normas/premissas_padrao.yaml` (seção `importacao`); é triagem da coleta, não limite da norma.
Números: vírgula decimal (`1500000,50`); ponto ou espaço só como milhar (`1.500.000,50`, `1 500 000`). Outras
grafias (`450.5`, `1e3`, `1_000`) rejeitam a linha. O `;` que o Excel põe no fim de cada linha é aceito; CSV
separado por vírgula é recusado com a explicação do separador.

O motivo de cada aviso de qualidade (e a confirmação do avaliador) fica gravado na própria amostra, no campo
`aviso_coleta`, e o cálculo o repete na trilha como `AVISO_DA_COLETA`. O que o caso base omitia (esquina,
topografia, FC) continua omitido no caso gravado, para os avisos de valor presumido não sumirem.
