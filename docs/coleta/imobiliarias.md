# Imobiliárias de Goiânia para o feed XML de amostras (S2-07, prepara RF12)

Objetivo: receber, com autorização, o feed XML que a imobiliária já gera para os portais (padrão VivaReal/ZAP), em vez
de copiar anúncios à mão. O feed traz preço, áreas, bairro e características; **não** traz nem deve trazer dado
pessoal de proprietário ou de corretor.

Consulta feita em 19/12/2026 nas páginas públicas dos portais (ZAP Imóveis, Viva Real, Wimóveis/Imovelweb, Casa
Mineira, Chaves na Mão, DF Imóveis) e em diretórios de empresas. Só entram empresas com **CRECI jurídico (J)**
visível; anúncios de corretor pessoa física (CRECI F) ficam de fora. A coluna "Região" é o bairro do escritório,
nunca o endereço do piloto.

## Lista

"Página verificada" é a página pública onde o CRECI-J e as casas à venda foram vistos. "Site próprio" só leva
endereço quando foi visto numa fonte; "a confirmar" quer dizer que a busca não o achou e o dono ou o QA precisam
conferir antes do contato. O canal de contato é sempre o da empresa (formulário do perfil no portal ou do site),
nunca o telefone ou o WhatsApp pessoal de um corretor.

| # | Nome (como anuncia) | CRECI-J | Região | Página verificada | Site próprio | Canal público | Portais em que publica | Indício de feed | Consulta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bl Imóveis | 14360-J-GO | Setor Bueno | https://www.zapimoveis.com.br/imobiliaria/44408/ | a confirmar | formulário do perfil no portal | ZAP, Viva Real | provável: 133 imóveis no perfil desde 2018 | 19/12/2026 |
| 2 | Patrick e Leandro Imóveis | 12249-J-GO | Jardim América | https://www.vivareal.com.br/imobiliaria/27681/ | a confirmar | formulário do perfil no portal | Viva Real, ZAP | provável: 358 imóveis no perfil desde 2018 | 19/12/2026 |
| 3 | Ricardo Ribas Imóveis | 21909-J-GO | Setor Oeste | https://www.zapimoveis.com.br/imobiliaria/42830/ | a confirmar | formulário do perfil no portal | ZAP | provável: 75 imóveis no perfil desde 2018 | 19/12/2026 |
| 4 | Barreto Imóveis | 12682-J-GO | Setor Bueno | https://www.zapimoveis.com.br/imobiliaria/86956/ | a confirmar | formulário do perfil no portal | ZAP, Viva Real, Imovelweb | provável: 70 imóveis no perfil desde 2018 | 19/12/2026 |
| 5 | Oslo Imobiliária | CJ 38.004 | escritório a confirmar (anúncio em Aparecida de Goiânia) | https://www.casamineira.com.br/venda/casa/setor-serra-dourada---1--etapa_aparecida-de-goiania_go | a confirmar | formulário do portal | Casa Mineira, Nestoria | a verificar | 19/12/2026 |
| 6 | Brava Imobiliária | 27457-J | Jardim América | https://paginaamarela.com.br/empresas/imobiliarias/goiania/go (diretório: confirma só o CRECI) | a confirmar | a confirmar | a verificar | a verificar | 19/12/2026 |
| 7 | Confiance Administração e Venda de Imóveis | 10577-J | Nova Suíça | https://paginaamarela.com.br/empresas/imobiliarias/goiania/go (diretório: confirma só o CRECI) | a confirmar | a confirmar | a verificar | a verificar | 19/12/2026 |
| 8 | AMJ Gestão Imobiliária (anuncia também como AMJ Engenharia e Gestão Imobiliária) | 41.378-J | Setor Sudoeste (anúncio) | https://www.chavesnamao.com.br/imovel/casa-a-venda-4-quartos-com-garagem-go-goiania-setor-sudoeste-481m2-RS750000/id-44321904/ | a confirmar | formulário do portal | Chaves na Mão, Imovelweb | provável: 354 anúncios no Imovelweb | 19/12/2026 |
| 9 | Habitart Empreendimentos Imobiliários | 7271-J | escritório a confirmar (anúncio em Aparecida de Goiânia) | https://www.wimoveis.com.br/propriedades/casa-terrea-a-venda-jardim-helvecia-aparecida-de-3024644218.html | a confirmar | formulário do portal | Wimóveis, Nestoria | a verificar | 19/12/2026 |
| 10 | GH Imóveis | 41.801-J | a confirmar | https://www.wimoveis.com.br/imobiliarias/gh-imoveis_47904756 | a confirmar (os anúncios citam "nosso site") | formulário do perfil no portal | Wimóveis, Imovelweb, Nestoria | provável: 1.352 imóveis no perfil | 19/12/2026 |
| 11 | Revenda-se Imóveis | 38.766-J | a confirmar | https://www.nestoria.com.br/avenida-paranaiba/imoveis/venda | a confirmar | formulário do portal | Nestoria | a verificar | 19/12/2026 |
| 12 | My Broker Imóveis (agências Marista, Bueno e Jardim América) | a confirmar | Setor Marista | https://www.wimoveis.com.br/imobiliarias/my-broker-marista_47550018 | www.mybrokerimoveis.com.br | formulário do site | Wimóveis, ZAP, Viva Real | provável: perfis por agência com centenas de imóveis | 19/12/2026 |

Doze empresas listadas; onze com CRECI-J visível numa página pública. **O critério S2-07.3 (≥ 10 linhas com
CRECI-J e site próprio) não está cumprido: só 1 linha tem site próprio** (QA-037). Os sites das empresas e dos
portais recusam acesso automatizado (403), então a conferência é manual, num navegador. Pendências antes do
primeiro contato: site próprio e canal institucional das que estão "a confirmar", o CRECI-J da My Broker e o
escritório das linhas 5 e 9 (os anúncios achados são de Aparecida de Goiânia). Conferir também se o CRECI está
ativo no cadastro público do CRECI-GO.

## Ordem de contato

Critério, nesta ordem:

1. **Volume e indício de feed**: perfil com mais imóveis e há mais tempo nos portais do Grupo OLX/ZAP (sinal de
   integração por XML a partir de um CRM) vem primeiro.
2. **Casas no padrão do piloto**: imobiliária que anuncia casas térreas e sobrados de padrão médio em Goiânia.
3. **Canal institucional confirmado**: só se contata quem tem formulário ou e-mail da empresa; sem isso, a linha
   espera a confirmação.
4. **Diversidade de região**: uma imobiliária por região antes de duas da mesma região.

Ordem resultante, revista a cada rodada: GH Imóveis, Patrick e Leandro Imóveis, AMJ, My Broker, Bl Imóveis,
Ricardo Ribas, Barreto, e as demais conforme as pendências forem resolvidas.

## Modelo de convite

> Assunto: Convite — uso do feed de anúncios para pesquisa de mercado em avaliações (NBR 14653)
>
> Prezados, sou engenheiro civil avaliador (CREA-GO) e elaboro laudos de avaliação de imóveis em Goiânia conforme
> a ABNT NBR 14653. A norma pede amostras de mercado verificáveis, e os anúncios de vocês são uma das melhores
> fontes da cidade.
>
> Proponho receber, sem custo para a imobiliária, o mesmo arquivo XML que vocês já enviam aos portais (padrão
> VivaReal/ZAP), só com os campos do imóvel: preço, áreas, bairro e características. Não preciso de nome, telefone
> ou e-mail de proprietários nem de corretores, e o arquivo pode vir sem esses campos.
>
> Em troca, ofereço a cada trimestre um resumo estatístico do mercado das regiões em que vocês atuam (preço por m²
> e dispersão), sem identificar anúncios de terceiros, e a citação da imobiliária como fonte quando uma amostra
> dela for usada num laudo, se vocês quiserem.
>
> Seguem o termo de uso dos dados e a forma de revogar a qualquer momento. Fico à disposição para conversar.

## Termo de uso dos dados

1. **Finalidade**: pesquisa de mercado para avaliações de imóveis conforme a ABNT NBR 14653 (laudos, pareceres e
   estudos estatísticos). Os dados não são revendidos, republicados como anúncio nem usados para captar clientes
   da imobiliária.
2. **Formato**: arquivo XML no padrão que a imobiliária já usa nos portais (VivaReal/ZAP), por URL de acesso
   restrito ou envio periódico. A imobiliária escolhe a frequência.
3. **Ausência de dado pessoal**: o feed não deve conter nome, CPF, telefone ou e-mail de proprietários, clientes
   ou corretores. Se vier algum, o campo é descartado na importação e não é guardado, e a imobiliária é avisada.
4. **Base legal (LGPD, Lei 13.709/2018)**: como o feed combinado não traz dado pessoal, a LGPD não se aplica a ele.
   Se um dado pessoal chegar por engano, o tratamento se limita a apagá-lo (art. 6º, III, necessidade), e o
   legítimo interesse (art. 7º, IX) cobre apenas o registro do descarte.
5. **Guarda**: o feed bruto fica em ambiente privado, fora de repositórios públicos, e cada amostra usada num laudo
   guarda só o que a norma pede para identificá-la (fonte, data, preço, áreas, região).
6. **Revogação**: a imobiliária pode encerrar o envio a qualquer momento por mensagem ao avaliador; os dados ainda
   não usados em laudo são apagados em até 30 dias, e os já citados em laudos emitidos permanecem neles, como
   registro técnico.
7. **Crédito**: a imobiliária pode pedir para ser citada como fonte ou para aparecer só como "imobiliária de
   Goiânia".
