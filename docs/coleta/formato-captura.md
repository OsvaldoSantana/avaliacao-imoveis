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

Não registrar contato de anunciante (nome, telefone) no CSV: fica no sistema de origem, fora do Git (LGPD).
