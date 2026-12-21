"""Gera a revista digital de um imóvel no Portal R2 Imóveis.

Uso: python3 gerar_revista.py dados.json PASTA_FOTOS_ORIGINAIS PASTA_DESTINO [ARQUIVO_PDF]

- PASTA_FOTOS_ORIGINAIS: fotos f00.jpg, f01.jpg ... (sem marca d'água), em boa resolução.
- PASTA_DESTINO: ex. ../revista/<slug>  (cria index.html, logo.jpg, og.jpg e fotos/ com marca d'água)
- ARQUIVO_PDF (opcional): gera também o PDF A4 da revista.
Regras: nunca colocar andar, unidade ou bloco nos dados; só usar o que o anúncio informa.
"""
import glob, json, os, pathlib, shutil, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = pathlib.Path(__file__).resolve().parent
dados = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
orig = pathlib.Path(sys.argv[2]).resolve()
dest = pathlib.Path(sys.argv[3]).resolve()
pdf = pathlib.Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
BASE_URL = "https://portal.r2imoveisdf.com.br"

for k, _ in dados.get("ficha", []):
    assert k.lower() not in ("andar", "unidade", "bloco", "apartamento", "número"), "Não publicar andar/unidade/bloco"

(dest / "fotos").mkdir(parents=True, exist_ok=True)
shutil.copy(AQUI / "logo.jpg", dest / "logo.jpg")

# máscara do logo para marca d'água
lg = Image.open(AQUI / "logo.jpg").convert("L")
MASK = lg.point(lambda v: 0 if v < 70 else min(255, int((v - 70) * 255 / 110)))
MASK = MASK.crop(MASK.getbbox())

def marca(im):
    W, H = im.size
    def carimbo(out, frac, cx, cy, op, halo=True):
        w = int(W * frac); h = int(MASK.height * w / MASK.width)
        m = MASK.resize((w, h), Image.LANCZOS)
        x, y = int(cx - w / 2), int(cy - h / 2)
        reg = im.crop((x, y, x + w, y + h)).convert("L")
        claro = sum(reg.resize((32, 32)).getdata()) / 1024 > 150
        cor, contra = ((14, 35, 64), (255, 255, 255)) if claro else ((255, 255, 255), (14, 35, 64))
        if halo:
            out.paste(Image.new("RGB", (w, h), contra), (x, y), m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * .18)))
        out.paste(Image.new("RGB", (w, h), cor), (x, y), m.point(lambda v: int(v * (op if claro else op + .12))))
    out = im.copy()
    my = dados.get("marca_y")  # anúncio com marca d'água de outra empresa (ex.: Atalaia): R2 mais abaixo
    carimbo(out, .28 if my else .36, W / 2, H * (my or .5), .30)
    cw = int(W * .13); ch = int(MASK.height * cw / MASK.width)
    carimbo(out, .13, W - cw / 2 - W * .03, H - ch / 2 - H * .04, .55, halo=False)
    return out

def redim(im, larg):
    return im.resize((larg, round(im.height * larg / im.width)), Image.LANCZOS) if im.width > larg else im

fotos = sorted(glob.glob(str(orig / "f*.jpg")))
for f in fotos:
    im = Image.open(f).convert("RGB")
    redim(marca(im), 1100).save(dest / "fotos" / pathlib.Path(f).name, quality=82, progressive=True)
# capa sem a marca central (a capa já exibe o logo grande)
capa_src = orig / f'{dados["capa"]}.jpg'
redim(Image.open(capa_src).convert("RGB"), 1200).save(dest / "fotos" / "capa.jpg", quality=84, progressive=True)

# imagem de prévia do WhatsApp (1200x630)
im = Image.open(capa_src).convert("RGB")
W, H = 1200, 630; r = max(W / im.width, H / im.height)
im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1)); x = (im.width - W) // 2; y = (im.height - H) // 2
im = im.crop((x, y, x + W, y + H)).convert("RGBA")
ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
for i in range(H):
    d.line([(0, i), (W, i)], fill=(10, 24, 48, int(max(0, (i - 200) / (H - 200)) * 235)))
im = Image.alpha_composite(im, ov).convert("RGB")
im.paste(Image.open(AQUI / "logo.jpg").resize((150, 150)), (40, 40))
fonte = glob.glob("/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[[]wght[]].ttf")
d = ImageDraw.Draw(im)
if fonte:
    f1 = ImageFont.truetype(fonte[0], 64); f1.set_variation_by_name("Bold")
    f2 = ImageFont.truetype(fonte[0], 30); f2.set_variation_by_name("Medium")
else:
    f1 = f2 = ImageFont.load_default()
d.text((48, 430), dados["nome"], font=f1, fill="white")
preco = "R$ " + f'{dados["preco"]:,.0f}'.replace(",", ".") + ("/mês" if dados.get("finalidade") == "Locação" else "")
d.text((50, 515), "  ·  ".join(dados["meta"][:3] + [preco]), font=f2, fill=(201, 162, 74))
im.save(dest / "og.jpg", quality=85)

# página
D = dict(dados); D["capa"] = "capa"
slug = dest.name
js = json.dumps(D, ensure_ascii=False).replace("</", "<\\/")
html = (AQUI / "revista_modelo.html").read_text(encoding="utf-8")
html = (html.replace("{{TITLE}}", f'Revista R2 · {dados["nome"]}')
            .replace("{{OG_TITLE}}", f'{dados["nome"]} · {dados["resumo"]} · {preco}'.replace('"', "'"))
            .replace("{{OG_DESC}}", f'Revista do imóvel · {dados["local"]} · R2 Imóveis'.replace('"', "'"))
            .replace("{{OG_IMAGE}}", f"{BASE_URL}/revista/{slug}/og.jpg")
            .replace("{{DADOS}}", js))
(dest / "index.html").write_text(html, encoding="utf-8")
print("revista:", f"{BASE_URL}/revista/{slug}/")

if pdf:
    from playwright.sync_api import sync_playwright
    fontes = AQUI / "fontes"
    css = "".join(
        f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:{st};src:url({(fontes / arq).as_uri()})}}'
        for fam, w, st, arq in [
            ("Cormorant Garamond", 600, "normal", "cormorant-garamond-latin-600-normal.woff2"),
            ("Cormorant Garamond", 600, "italic", "cormorant-garamond-latin-600-italic.woff2"),
            ("Montserrat", 400, "normal", "montserrat-latin-400-normal.woff2"),
            ("Montserrat", 500, "normal", "montserrat-latin-500-normal.woff2"),
            ("Montserrat", 600, "normal", "montserrat-latin-600-normal.woff2"),
            ("Montserrat", 700, "normal", "montserrat-latin-700-normal.woff2")])
    chrome = "/usr/bin/google-chrome"
    with sync_playwright() as pw:
        nav = pw.chromium.launch(**({"executable_path": chrome} if os.path.exists(chrome) else {}))
        pg = nav.new_page()
        pg.route("**/fonts.googleapis.com/**", lambda r: r.abort())
        pg.goto((dest / "index.html").as_uri()); pg.add_style_tag(content=css)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(800)
        pg.emulate_media(media="print")
        pg.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True,
               margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        nav.close()
    print("pdf:", pdf)
