# ADR 0001 — Hospedagem portátil, fora da Vercel, escolhida por teste de rede

- Status: aceita (provedor final pendente do teste)
- Data: 18/12/2026

## Contexto

O dono do produto precisa usar o sistema no computador da Volga. O filtro de rede da Volga bloqueia endereços da
Vercel (já aconteceu com o app Planejamento Volga, que funciona no celular e não no PC). Pedir liberação ao TI não é
uma opção. Não sabemos se o bloqueio é por domínio (`*.vercel.app`), por categoria ("hospedagem", "domínio novo")
ou por IP.

## Decisão

1. **Nada no projeto depende de um provedor.** A API é um contêiner (Dockerfile padrão); a interface é exportada como
   site estático. Qualquer provedor que rode contêiner e sirva arquivos estáticos serve.
2. **Um domínio só.** O navegador fala apenas com o domínio do sistema. Banco de dados, armazenamento de fotos e
   serviços de terceiros são chamados pela API, nunca direto do navegador. Assim o filtro precisa liberar um endereço,
   não cinco (por exemplo, `*.supabase.co` chamado do navegador seria um segundo ponto de bloqueio).
3. **Domínio próprio** (registro.br, cerca de R$ 40/ano). Contorna bloqueios por domínio de plataforma.
   Ressalva: filtros que bloqueiam "domínio recém-registrado" podem barrar por 30 dias; registrar cedo.
4. **O provedor é escolhido por teste**, antes do primeiro sprint com tela publicada: uma página de teste em cada
   candidato, aberta no PC da Volga.

## Candidatos ao teste

| Provedor | Endereço padrão | Por que entra |
| --- | --- | --- |
| Cloudflare (Pages + Workers/Containers) | `*.pages.dev`, `*.workers.dev` | rede grande, bom plano gratuito, domínio próprio simples |
| Render | `*.onrender.com` | roda o contêiner da API sem ajuste |
| Fly.io | `*.fly.dev` | contêiner perto do Brasil (região GRU) |
| Azure App Service / Static Web Apps | `*.azurewebsites.net`, `*.azurestaticapps.net` | redes corporativas com Microsoft 365 costumam liberar |
| GitHub Pages (só para o teste) | `*.github.io` | custo zero para a página de teste |

Teste preliminar, antes de criar contas: abrir no PC da Volga páginas públicas já hospedadas em cada provedor —
`https://images.pages.dev` (demo oficial da Cloudflare), `https://express.onrender.com` (demo oficial da Render) e
`https://mdn.github.io/dom-examples/` (GitHub Pages). Página do provedor carregada = endereço liberado; página de
bloqueio do filtro = descartado.

Critério: abre no PC da Volga e no celular, latência aceitável a partir de Goiânia, custo mensal até R$ 100 na F1.

## Consequências

- A F1 roda inteira localmente (linha de comando e interface em `localhost`), o que não depende de rede nenhuma.
- O teste de rede vira item do backlog, antes do sprint que publica a interface.
