#!/usr/bin/env python3
"""Lê roadmap.json e envia um resumo ao Discord por webhook.

A URL do webhook vem SOMENTE da variável de ambiente DISCORD_WEBHOOK_URL.
Nunca coloque a URL neste arquivo nem no repositório.

Uso:
    python post_discord.py            # envia
    python post_discord.py --dry-run  # só mostra as mensagens no terminal
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

LIMITE = 2000  # limite de caracteres por mensagem do Discord
ARQUIVO = Path(__file__).with_name("roadmap.json")

GRUPOS = [
    ("concluido", "", "✅ Concluído"),
    ("corrigido_falta_testar", "", "🧪 Corrigido, falta testar mais a fundo"),
    ("em_andamento", "", "🔧 Em andamento"),
    ("a_fazer", "mais_urgente", "🔴 A fazer: mais urgente"),
    ("a_fazer", "menos_urgente", "🟡 A fazer: menos urgente"),
    ("a_fazer", "depois", "⚪ A fazer: pode ficar para depois"),
]


def montar_texto(dados):
    itens = dados["itens"]
    linhas = [f"**Roadmap do Collapse**, atualizado em {dados['atualizado_em']}", ""]
    for status, nivel, titulo in GRUPOS:
        grupo = [i for i in itens if i["status"] == status and i["nivel"] == nivel]
        linhas.append(f"**{titulo} ({len(grupo)})**")
        if not grupo:
            linhas.append("- (nada ainda)")
        for i in grupo:
            linhas.append(f"- {i['item']}")
        linhas.append("")
    return "\n".join(linhas)


def dividir(texto, limite=LIMITE):
    """Divide em mensagens de até `limite` caracteres, quebrando por linha."""
    partes, atual = [], ""
    for linha in texto.split("\n"):
        while len(linha) > limite:  # linha sozinha maior que o limite
            if atual:
                partes.append(atual)
                atual = ""
            partes.append(linha[:limite])
            linha = linha[limite:]
        candidato = f"{atual}\n{linha}" if atual else linha
        if len(candidato) > limite:
            partes.append(atual)
            atual = linha
        else:
            atual = candidato
    if atual.strip():
        partes.append(atual)
    return partes


def enviar(url, conteudo):
    corpo = json.dumps({"content": conteudo, "allowed_mentions": {"parse": []}}).encode("utf-8")
    req = urllib.request.Request(
        url, data=corpo, headers={"Content-Type": "application/json", "User-Agent": "collapse-roadmap"}
    )
    with urllib.request.urlopen(req) as resp:
        resp.read()


def main():
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    mensagens = dividir(montar_texto(dados))
    if "--dry-run" in sys.argv:
        for n, m in enumerate(mensagens, 1):
            print(f"--- mensagem {n} ({len(m)} caracteres) ---\n{m}\n")
        return
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        sys.exit("Defina a variável de ambiente DISCORD_WEBHOOK_URL.")
    for m in mensagens:
        enviar(url, m)
        time.sleep(1)  # evita o limite de envios do Discord
    print(f"{len(mensagens)} mensagem(ns) enviada(s).")


if __name__ == "__main__":
    main()
