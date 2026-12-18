# collapse-roadmap

Fonte oficial do roadmap do jogo **Collapse**. A lista é mantida pela equipe (com apoio do Claude) e publicada na comunidade do Discord por um script que roda no PC.

- **Painel público:** https://collapsegame.github.io/collapse-roadmap/
- **Repositório:** https://github.com/collapsegame/collapse-roadmap
- **Anúncio no Discord:** https://discord.com/channels/1581833116534706229/1582580588815192125/1583620285020643538
- **Canal no Discord:** https://discord.com/channels/1581833116534706229/1582580588815192125

![Prévia do painel do Collapse](assets/preview.png)

## Arquivos

- `roadmap.json`: a lista de itens (fonte para o site e para os scripts). Cada item tem `id`, `titulo` (nome curto), `descricao` (a explicação completa de quem pediu), `item` (texto de uma linha, usado pelo site e pelos scripts), `status`, `nivel` e `pedido_por`, e o arquivo tem `atualizado_em`.
  - `status`: `a_fazer`, `em_andamento`, `corrigido_falta_testar` ou `concluido`
  - `nivel` (só em `a_fazer`): `mais_urgente`, `menos_urgente` ou `depois`; vazio nos outros status
- `ROADMAP.md`: a mesma lista em formato legível, agrupada e com contagem.
- `index.html`: painel público (GitHub Pages). Ele lê o `roadmap.json` do próprio repositório, então o site acompanha a lista automaticamente.
- `assets/preview.png`: imagem de marca usada nas meta tags OpenGraph e como fallback de prévia.
- `gerar_previa.py`: gera a imagem resumida (contagens atuais) anexada ao anúncio do Discord. Usa Pillow.
- `post_discord.py`: lê o `roadmap.json`, monta o anúncio, gera a prévia e envia por webhook.
- `.gitignore`: ignora `__pycache__/` e `.env`.

## Como publicar uma atualização

1. Atualize `roadmap.json` e `ROADMAP.md` aqui no repositório e faça commit/push.
2. No PC, dentro desta pasta, rode:

```bash
python post_discord.py --dry-run   # confere o texto e a prévia sem enviar
python post_discord.py             # puxa a versão nova e envia
```

O `post_discord.py` já executa `git pull --ff-only` antes de cada envio de verdade e anexa uma imagem atualizada do painel. Use `--no-pull` para pular a atualização do repositório ou `--no-image` para enviar só o texto/cartão.

A URL do webhook fica **somente** na variável de ambiente `DISCORD_WEBHOOK_URL` no PC. Nunca coloque a URL no código nem no repositório.

No Windows (PowerShell), para configurar uma vez:

```powershell
[Environment]::SetEnvironmentVariable("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/...", "User")
```

Depois de configurar, abra um terminal novo (ou rode `$env:DISCORD_WEBHOOK_URL = [Environment]::GetEnvironmentVariable("DISCORD_WEBHOOK_URL","User")` na sessão atual).

## Publicação do painel

O `index.html` é publicado pelo GitHub Pages a partir da branch `main`, na raiz do repositório. A página e o `roadmap.json` são públicos; não coloque dados internos nem segredos no repositório.
