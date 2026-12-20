"""Prepara as fotos capturadas do anúncio (capturas de tela do navegador) para a revista e o kit.

Uso: python3 preparar_fotos.py PASTA_SAIDA captura1.jpg captura2.jpg ...
- Corta as faixas pretas que o navegador põe em volta da imagem.
- Salva na ordem recebida como f00.jpg, f01.jpg, ... (no máximo 24).
"""
import pathlib, sys
from PIL import Image, ImageChops

saida = pathlib.Path(sys.argv[1]); saida.mkdir(parents=True, exist_ok=True)
for i, arq in enumerate(sys.argv[2:26]):
    im = Image.open(arq).convert("RGB")
    fundo = Image.new("RGB", im.size, im.getpixel((0, 0)))
    caixa = ImageChops.difference(im, fundo).convert("L").point(lambda v: 255 if v > 18 else 0).getbbox()
    if caixa and (caixa[2] - caixa[0]) * (caixa[3] - caixa[1]) > 0.3 * im.width * im.height:
        im = im.crop(caixa)
    if im.width > 1400:
        im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
    im.save(saida / f"f{i:02d}.jpg", quality=90)
    print(f"f{i:02d}.jpg", im.size, "<-", pathlib.Path(arq).name)
