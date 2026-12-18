#!/usr/bin/env python3
"""Gera as imagens de prévia do roadmap do Collapse.

- `gerar_previa(dados, destino, generico=False)`: imagem resumida com as
  contagens atuais, usada como anexo da mensagem do Discord.
- `gerar_previa(dados, destino, generico=True)`: imagem de marca, sem
  contagens, usada nas meta tags OpenGraph da página pública.

Depende de Pillow. Se o Pillow não estiver instalado, quem chama deve usar uma
imagem estática de fallback (assets/preview.png).
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover - fallback tratado por quem chama
    Image = ImageDraw = ImageFilter = ImageFont = None

W, H = 1200, 630

BG_TOP = (15, 18, 26)
BG_BOTTOM = (9, 11, 15)
PANEL = (20, 24, 33)
CARD = (23, 27, 37)
LINE = (38, 44, 58)
TEXT = (232, 235, 242)
MUTED = (152, 162, 179)
FAINT = (111, 120, 137)
RED = (239, 83, 80)
AMBER = (226, 163, 54)
GREEN = (63, 185, 80)
BLUE = (107, 138, 253)
GRAY = (139, 147, 163)

CATEGORIAS = [
    ("mais_urgente", "Mais urgente", RED),
    ("menos_urgente", "Menos urgente", AMBER),
    ("depois", "Pode ficar para depois", GREEN),
    ("em_andamento", "Em andamento", BLUE),
    ("corrigido_falta_testar", "Corrigido, falta testar", GRAY),
    ("concluido", "Concluído", GREEN),
]


def _fonte(tamanho: int, negrito: bool = False):
    if ImageFont is None:
        raise RuntimeError("Pillow não está instalado")
    candidatos = []
    windir = Path(r"C:\Windows\Fonts")
    if negrito:
        candidatos += [windir / "segoeuib.ttf", windir / "arialbd.ttf", windir / "DejaVuSans-Bold.ttf"]
    else:
        candidatos += [windir / "segoeui.ttf", windir / "arial.ttf", windir / "DejaVuSans.ttf"]
    for p in candidatos:
        try:
            return ImageFont.truetype(str(p), tamanho)
        except Exception:
            continue
    return ImageFont.load_default(size=tamanho)


def _contagens(itens):
    cont = {chave: 0 for chave, _, _ in CATEGORIAS}
    a_fazer = 0
    for item in itens:
        if item.get("status") == "a_fazer":
            a_fazer += 1
            chave = item.get("nivel") or "depois"
        else:
            chave = item.get("status") or "concluido"
        if chave in cont:
            cont[chave] += 1
    cont["a_fazer"] = a_fazer
    return cont


def _data_br(iso: str) -> str:
    try:
        d = datetime.fromisoformat(iso)
        return d.strftime("%d/%m/%Y às %H:%M")
    except Exception:
        return iso or ""


def _quebrar(draw, texto: str, fonte, largura: int, max_linhas: int = 2):
    palavras = (texto or "").split()
    linhas: list[str] = []
    atual = ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if draw.textlength(teste, font=fonte) <= largura:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
            if len(linhas) == max_linhas:
                break
    if atual and len(linhas) < max_linhas:
        linhas.append(atual)
    if not linhas:
        return []
    # Se ainda sobrou texto, marca a última linha com reticências.
    total_palavras = len(" ".join(linhas).split())
    if total_palavras < len(palavras):
        ultima = linhas[-1]
        while ultima and draw.textlength(ultima + "…", font=fonte) > largura:
            ultima = ultima[:-1].rstrip()
        linhas[-1] = (ultima + "…") if ultima else "…"
    return linhas


def _fundo():
    img = Image.new("RGB", (W, H), BG_BOTTOM)
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(1, H - 1)
        cor = tuple(int(BG_TOP[i] * (1 - t) + BG_BOTTOM[i] * t) for i in range(3))
        draw.line([(0, y), (W, y)], fill=cor)
    # Brilho suave vermelho no canto superior esquerdo.
    brilho = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(brilho)
    bdraw.ellipse([-260, -330, 720, 330], fill=(*RED, 28))
    bdraw.ellipse([880, -380, 1550, 300], fill=(*BLUE, 16))
    brilho = brilho.filter(ImageFilter.GaussianBlur(120))
    img = Image.alpha_composite(img.convert("RGBA"), brilho).convert("RGB")
    return img


def _cabecalho(draw, subtitulo: str):
    draw.text((60, 38), "COLLAPSE", font=_fonte(16, True), fill=(255, 107, 107))
    draw.rounded_rectangle([166, 34, 322, 61], radius=13, outline=RED, width=1, fill=(38, 24, 27))
    draw.text((187, 39), "ROADMAP PÚBLICO", font=_fonte(12, True), fill=(255, 179, 179))
    draw.text((60, 82), "Painel de correções e melhorias", font=_fonte(50, True), fill=TEXT)
    draw.text((62, 150), subtitulo, font=_fonte(22), fill=MUTED)


def _rodape(draw):
    draw.text((60, 586), "collapsegame.github.io/collapse-roadmap", font=_fonte(17, True), fill=(155, 184, 255))
    texto = "github.com/collapsegame/collapse-roadmap"
    fonte = _fonte(15)
    x = W - 60 - draw.textlength(texto, font=fonte)
    draw.text((x, 588), texto, font=fonte, fill=FAINT)


def _tiles(draw, cont):
    itens = [
        ("EM ANDAMENTO", cont.get("em_andamento", 0), BLUE),
        ("CORRIGIDO, FALTA TESTAR", cont.get("corrigido_falta_testar", 0), GRAY),
        ("A FAZER", cont.get("a_fazer", 0), AMBER),
        ("CONCLUÍDOS", cont.get("concluido", 0), GREEN),
    ]
    esquerda, largura, gap = 60, 258, 16
    for i, (rotulo, n, cor) in enumerate(itens):
        x = esquerda + i * (largura + gap)
        draw.rounded_rectangle([x, 198, x + largura, 302], radius=14, fill=CARD, outline=LINE, width=1)
        draw.rounded_rectangle([x, 198, x + 5, 302], radius=2, fill=cor)
        draw.text((x + 20, 214), rotulo, font=_fonte(12, True), fill=MUTED)
        draw.text((x + 20, 242), str(n), font=_fonte(40, True), fill=TEXT)


def _bloco_itens(draw, itens, titulo, cor, x, y, largura, altura):
    draw.rounded_rectangle([x, y, x + largura, y + altura], radius=14, fill=PANEL, outline=LINE, width=1)
    draw.ellipse([x + 20, y + 22, x + 32, y + 34], fill=cor)
    draw.text((x + 42, y + 17), titulo, font=_fonte(17, True), fill=TEXT)
    if not itens:
        draw.text((x + 20, y + 60), "Nada por aqui ainda.", font=_fonte(17), fill=FAINT)
        return
    atual_y = y + 56
    fonte = _fonte(16)
    for item in itens[:2]:
        linhas = _quebrar(draw, item.get("item", ""), fonte, largura - 40, max_linhas=2)
        for linha in linhas:
            draw.text((x + 20, atual_y), linha, font=fonte, fill=(225, 229, 238))
            atual_y += 21
        atual_y += 6


def gerar_previa(dados, destino, generico: bool = False):
    """Gera a imagem em `destino` (Path/str). Retorna o caminho.

    `generico=True` produz o cartão de marca usado em OpenGraph.
    """
    if Image is None:
        raise RuntimeError("Pillow não está instalado")
    itens = dados.get("itens") or []
    cont = _contagens(itens)
    img = _fundo()
    draw = ImageDraw.Draw(img)

    if generico:
        _cabecalho(draw, "Roadmap público do Collapse")
        draw.text((60, 194), "Acompanhe o que está sendo corrigido, melhorado e planejado no jogo.",
                  font=_fonte(22), fill=(200, 208, 222))
        # Painel decorativo com as faixas do roadmap (sem números).
        draw.rounded_rectangle([60, 250, 1140, 548], radius=16, fill=PANEL, outline=LINE, width=1)
        draw.text((86, 270), "O que você encontra no painel", font=_fonte(18, True), fill=MUTED)
        larguras = [430, 300, 190, 130, 92, 60]
        for i, ((_, rotulo, cor), largura) in enumerate(zip(CATEGORIAS, larguras)):
            yy = 304 + i * 36
            draw.text((86, yy - 1), rotulo, font=_fonte(15), fill=MUTED)
            draw.rounded_rectangle([424, yy, 1094, yy + 23], radius=5, fill=(29, 34, 45))
            draw.rounded_rectangle([424, yy, 424 + largura, yy + 23], radius=5, fill=cor)
        draw.text((86, 510), "Lista completa, com detalhes e histórico, no link abaixo.", font=_fonte(15), fill=FAINT)
        _rodape(draw)
    else:
        _cabecalho(draw, "Atualizado em " + _data_br(dados.get("atualizado_em", "")))
        _tiles(draw, cont)
        andamento = [i for i in itens if i.get("status") == "em_andamento"]
        corrigidos = [i for i in itens if i.get("status") == "corrigido_falta_testar"]
        _bloco_itens(draw, andamento, f"EM ANDAMENTO ({len(andamento)})", BLUE, 60, 330, 520, 220)
        _bloco_itens(draw, corrigidos, f"CORRIGIDO, FALTA TESTAR ({len(corrigidos)})", GRAY, 600, 330, 540, 220)
        _rodape(draw)

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "PNG", optimize=True)
    return destino


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Gera a prévia do roadmap do Collapse.")
    parser.add_argument("--dados", default=str(Path(__file__).with_name("roadmap.json")))
    parser.add_argument("--saida", default=str(Path(__file__).with_name("assets") / "preview.png"))
    parser.add_argument("--generico", action="store_true", help="Gera o cartão de marca para OpenGraph.")
    args = parser.parse_args()

    dados = json.loads(Path(args.dados).read_text(encoding="utf-8"))
    saida = gerar_previa(dados, args.saida, generico=args.generico)
    print(saida)


if __name__ == "__main__":
    sys.exit(main())
