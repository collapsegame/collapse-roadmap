# collapse-roadmap

Fonte oficial do roadmap do jogo **Collapse**. O Claude mantém este repositório atualizado; a DeepSeek (no PC) lê daqui e posta o andamento no Discord.

## Arquivos

- `roadmap.json`: a lista de itens (fonte para scripts). Cada item tem `id`, `item`, `status`, `nivel` e `pedido_por`, e o arquivo tem `atualizado_em`.
  - `status`: `a_fazer`, `em_andamento`, `corrigido_falta_testar` ou `concluido`
  - `nivel` (só em `a_fazer`): `mais_urgente`, `menos_urgente` ou `depois`; vazio nos outros status
- `ROADMAP.md`: a mesma lista em formato legível, agrupada e com contagem.
- `post_discord.py`: script de exemplo que lê `roadmap.json` e envia o resumo ao Discord.

## Como a DeepSeek deve usar

1. `git pull` neste repositório para pegar a versão mais recente.
2. Ler `roadmap.json` e montar a mensagem (ou usar o `post_discord.py` pronto).
3. Enviar ao webhook do canal do Discord.

A URL do webhook fica **só** na variável de ambiente `DISCORD_WEBHOOK_URL` no PC. Nunca coloque a URL no código nem no repositório. Cada mensagem do Discord aceita no máximo 2000 caracteres; o script divide o texto em várias mensagens quando precisa.

```bash
git pull
export DISCORD_WEBHOOK_URL="(cole aqui só no seu terminal)"
python post_discord.py --dry-run   # confere o texto sem enviar
python post_discord.py             # envia
```

No Windows (PowerShell): `$env:DISCORD_WEBHOOK_URL="..."` antes de rodar.
