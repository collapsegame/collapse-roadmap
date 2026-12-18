#!/usr/bin/env python3
"""Publica o resumo do roadmap do Collapse no Discord.

Lê `roadmap.json`, monta o anúncio e envia por webhook. O endereço do webhook
fica SOMENTE na variável de ambiente DISCORD_WEBHOOK_URL. Antes de cada envio
de verdade o script tenta `git pull --ff-only` (use --no-pull para pular).

Uso:
    python post_discord.py --dry-run   # mostra o texto/prévia, não envia
    python post_discord.py             # puxa a versão nova e envia
    python post_discord.py --no-pull   # envia sem tentar atualizar o repositório
    python post_discord.py --no-image  # envia sem anexar a prévia em imagem
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RAIZ = Path(__file__).resolve().parent
ARQUIVO = RAIZ / "roadmap.json"
PREVIA_FALLBACK = RAIZ / "assets" / "preview.png"

SITE_URL = "https://collapsegame.github.io/collapse-roadmap/"
REPO_URL = "https://github.com/collapsegame/collapse-roadmap"
LIMITE_CONTEUDO = 2000

MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def _parse_data(iso: str):
    try:
        return datetime.fromisoformat(str(iso))
    except Exception:
        return None


def _data_extenso(dt) -> str:
    if dt is None:
        return "hoje"
    return f"{dt.day} de {MESES[dt.month - 1]}"


def _data_hora(dt, iso: str) -> str:
    if dt is None:
        return str(iso or "")
    return f"{dt.day:02d}/{dt.month:02d}/{dt.year} às {dt.hour:02d}:{dt.minute:02d}"


def _versao(dt, iso: str) -> str:
    if dt is None:
        return str(iso or "—")
    return f"{dt.year}.{dt.month:02d}.{dt.day:02d}-{dt.hour:02d}{dt.minute:02d}"


def _contagens(itens):
    cont = {
        "a_fazer": 0, "mais_urgente": 0, "menos_urgente": 0, "depois": 0,
        "em_andamento": 0, "corrigido_falta_testar": 0, "concluido": 0,
    }
    for item in itens:
        if item.get("status") == "a_fazer":
            cont["a_fazer"] += 1
            nivel = item.get("nivel")
            if nivel in ("mais_urgente", "menos_urgente", "depois"):
                cont[nivel] += 1
        elif item.get("status") in cont:
            cont[item["status"]] += 1
    return cont


def _grupo(itens, status, nivel=None):
    return [
        i for i in itens
        if i.get("status") == status and (nivel is None or i.get("nivel") == nivel)
    ]


def _resumir(texto: str, limite: int = 130) -> str:
    texto = " ".join(str(texto or "").split()).rstrip(" .;")
    if len(texto) <= limite:
        return texto
    corte = texto[:limite].rsplit(" ", 1)[0].rstrip(" ,;:")
    return corte + "…"


def _citar(itens, limite=130):
    partes = [_resumir(i.get("item", ""), limite) for i in itens]
    if not partes:
        return "nada por aqui ainda"
    if len(partes) <= 3:
        return "; ".join(partes)
    return "; ".join(partes[:3]) + f"; e mais {len(partes) - 3}"


def montar_conteudo(dados):
    itens = dados.get("itens") or []
    iso = dados.get("atualizado_em", "")
    dt = _parse_data(iso)
    cont = _contagens(itens)

    em_andamento = _grupo(itens, "em_andamento")
    corrigidos = _grupo(itens, "corrigido_falta_testar")

    linhas = [
        f"# Roadmap do Collapse — atualização de {_data_extenso(dt)}",
        f"Versão do roadmap {_versao(dt, iso)}",
        "",
        "Agora o andamento das correções e melhorias do Collapse está aberto para toda a comunidade acompanhar. "
        "A lista será atualizada conforme cada item avança.",
        "",
        f"- **Em andamento ({len(em_andamento)}):** {_citar(em_andamento)}.",
        f"- **Corrigido, falta testar ({len(corrigidos)}):** {_citar(corrigidos)}.",
        f"- **A fazer ({cont['a_fazer']}):** {cont['mais_urgente']} itens mais urgentes, "
        f"{cont['menos_urgente']} menos urgentes e {cont['depois']} planejados para depois.",
        f"- **Concluídos até agora:** {cont['concluido']}.",
        "",
        f"[Abrir o painel completo]({SITE_URL}) · [Lista e histórico no GitHub]({REPO_URL})",
    ]
    conteudo = "\n".join(linhas).strip()

    if len(conteudo) > LIMITE_CONTEUDO:
        raise SystemExit(
            f"O texto ficou com {len(conteudo)} caracteres (limite {LIMITE_CONTEUDO}). "
            "Reduza os itens em andamento/corrigidos antes de postar."
        )

    total = len(itens)
    embed = {
        "title": "Collapse: painel de correções e melhorias",
        "url": SITE_URL,
        "description": (
            f"Prévia do roadmap público com os {total} itens. "
            "Os números e a lista completa são atualizados no repositório."
        ),
        "color": 0xE5484D,
        "footer": {"text": f"Roadmap público do Collapse • atualizado em {_data_hora(dt, iso)}"},
    }
    return conteudo, embed, dt, iso


def _fazer_pull():
    if not (RAIZ / ".git").exists():
        print("Aviso: esta pasta não é um clone do git; não há o que puxar.", file=sys.stderr)
        return True
    try:
        r = subprocess.run(
            ["git", "-C", str(RAIZ), "pull", "--ff-only"],
            capture_output=True, text=True, timeout=120,
        )
    except Exception as exc:
        print(f"Erro ao rodar git pull: {exc}", file=sys.stderr)
        return False
    if r.returncode != 0:
        print("git pull falhou:", file=sys.stderr)
        print((r.stderr or r.stdout or "").strip(), file=sys.stderr)
        return False
    saida = (r.stdout or "").strip()
    if saida:
        print(saida)
    return True


def _gerar_imagem(dados, usar_imagem: bool):
    """Retorna (caminho, nome_do_anexo) ou (None, None)."""
    if not usar_imagem:
        return None, None
    try:
        from gerar_previa import gerar_previa
    except Exception:
        gerar_previa = None
    if gerar_previa is not None:
        try:
            destino = Path(tempfile.gettempdir()) / "collapse-roadmap-painel.png"
            gerar_previa(dados, destino, generico=False)
            return destino, "painel.png"
        except Exception as exc:
            print(f"Aviso: não foi possível gerar a prévia nova ({exc}); usando a estática.", file=sys.stderr)
    if PREVIA_FALLBACK.exists():
        return PREVIA_FALLBACK, "preview.png"
    print("Aviso: nenhuma imagem de prévia disponível; o anúncio irá sem imagem anexada.", file=sys.stderr)
    return None, None


def _multipart(payload, imagem: Path | None, nome_anexo: str | None):
    boundary = "----collapse-roadmap-" + os.urandom(12).hex()
    partes = []
    partes.append(
        f"--{boundary}\r\n"
        "Content-Disposition: form-data; name=\"payload_json\"\r\n"
        "Content-Type: application/json; charset=utf-8\r\n\r\n"
    )
    partes.append(json.dumps(payload, ensure_ascii=False))
    partes.append("\r\n")
    if imagem is not None and nome_anexo:
        partes.append(
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"files[0]\"; filename=\"{nome_anexo}\"\r\n"
            "Content-Type: image/png\r\n\r\n"
        )
        corpo = "".join(partes).encode("utf-8")
        corpo += imagem.read_bytes()
        corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
    else:
        corpo = ("".join(partes) + f"\r\n--{boundary}--\r\n").encode("utf-8")
    return corpo, f"multipart/form-data; boundary={boundary}"


def enviar(url: str, payload, imagem: Path | None, nome_anexo: str | None):
    corpo, content_type = _multipart(payload, imagem, nome_anexo)
    separador = "&" if "?" in url else "?"
    req = urllib.request.Request(
        url + separador + "wait=true",
        data=corpo,
        headers={
            "Content-Type": content_type,
            "User-Agent": "collapse-roadmap",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detalhe = exc.read().decode("utf-8", "replace")[:800]
        raise SystemExit(f"Discord respondeu {exc.code}: {detalhe}")


def main():
    parser = argparse.ArgumentParser(description="Publica o roadmap do Collapse no Discord.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra o conteúdo sem enviar.")
    parser.add_argument("--no-pull", action="store_true", help="Não tenta git pull antes de enviar.")
    parser.add_argument("--no-image", action="store_true", help="Não anexa a prévia em imagem.")
    parser.add_argument("--pull", action="store_true", help="Força git pull também no --dry-run.")
    args = parser.parse_args()

    if not args.dry_run and not args.no_pull:
        if not _fazer_pull():
            raise SystemExit("Postagem cancelada porque o git pull falhou. Resolva e tente de novo.")
    elif args.dry_run and args.pull:
        if not _fazer_pull():
            raise SystemExit("git pull falhou.")

    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    conteudo, embed, _, _ = montar_conteudo(dados)
    imagem, nome_anexo = _gerar_imagem(dados, not args.no_image)
    if imagem is not None and nome_anexo:
        embed["image"] = {"url": f"attachment://{nome_anexo}"}
    else:
        embed["image"] = {"url": SITE_URL + "assets/preview.png"}

    payload = {
        "content": conteudo,
        "embeds": [embed],
        "allowed_mentions": {"parse": []},
    }

    if args.dry_run:
        print("--- conteúdo ---")
        print(conteudo)
        print("\n--- embed ---")
        print(json.dumps(embed, ensure_ascii=False, indent=2))
        print("\n--- anexo ---")
        print(imagem if imagem else "nenhum")
        print(f"\nTamanho do conteúdo: {len(conteudo)}/{LIMITE_CONTEUDO} caracteres.")
        return

    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        raise SystemExit("Defina a variável de ambiente DISCORD_WEBHOOK_URL antes de postar.")

    try:
        resposta = enviar(url, payload, imagem, nome_anexo)
    except Exception as exc:
        raise SystemExit(f"Falha ao enviar para o Discord: {exc}")

    msg_id = resposta.get("id")
    canal = resposta.get("channel_id")
    guild = resposta.get("guild_id")
    print(f"Mensagem publicada. ID: {msg_id}")
    if guild and canal and msg_id:
        print(f"Link: https://discord.com/channels/{guild}/{canal}/{msg_id}")


if __name__ == "__main__":
    main()
