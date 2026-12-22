"""Gera o kit de redes sociais de um imóvel (carrossel, post, stories, quadros do reels)."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).resolve().parent
F = AQUI / "fontes"
base = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
FOTOS = pathlib.Path(sys.argv[2]).resolve()
saida = pathlib.Path(sys.argv[3]).resolve() / "_quadros"; saida.mkdir(parents=True, exist_ok=True)
LOGO = (AQUI / "logo.jpg").as_uri()
k_ = base["kit"]
dados = {"nome": base["nome"], "local": base["local"], "area": k_["area"], "suites": k_["suites"], "vagas": k_["vagas"],
         "preco": "R$ " + f'{base["preco"]:,.0f}'.replace(",", ".") + ("/mês" if base.get("finalidade") == "Locação" else ""),
         "corretor": {"nome": base["corretor"]["nome"], "creci": base["corretor"]["creci"],
                      "whats": "({}) {}-{}".format(base["corretor"]["whats"][:2], base["corretor"]["whats"][2:7], base["corretor"]["whats"][7:])},
         "slides": k_["slides"], "lazer": k_.get("lazer", []), "destaques": k_["destaques"], "reels": k_["reels"],
         "capa": int(base["capa"][1:]), "post": int(k_.get("post", base["capa"])[1:]), "story2": int(k_.get("story2", base["duo"][-1][0])[1:]),
         "lazer_foto": (base.get("condominio") or {}).get("foto") or base["capa"]}
dados["capa"] = base["capa"]; dados["post"] = k_.get("post", base["capa"]); dados["story2"] = k_.get("story2", base["duo"][-1][0])
MARCA = (AQUI / "logo-marca.png").as_uri()
c = dados["corretor"]

def foto(n): return (FOTOS / (n if isinstance(n, str) else f"f{n:02d}") ).with_suffix(".jpg").as_uri()

CSS = f"""
@font-face{{font-family:Corm;src:url({(F/'cormorant-garamond-latin-600-normal.woff2').as_uri()})}}
@font-face{{font-family:Corm;font-style:italic;src:url({(F/'cormorant-garamond-latin-600-italic.woff2').as_uri()})}}
@font-face{{font-family:Mont;font-weight:400;src:url({(F/'montserrat-latin-400-normal.woff2').as_uri()})}}
@font-face{{font-family:Mont;font-weight:600;src:url({(F/'montserrat-latin-600-normal.woff2').as_uri()})}}
@font-face{{font-family:Mont;font-weight:700;src:url({(F/'montserrat-latin-700-normal.woff2').as_uri()})}}
*{{box-sizing:border-box;margin:0}}
body{{width:var(--w);height:var(--h);overflow:hidden;font-family:Mont;color:#fff;background:#0e2340;position:relative}}
.bg{{position:absolute;inset:0;background-size:cover;background-position:center}}
.shade{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,24,48,.55) 0,rgba(10,24,48,0) 22%,rgba(10,24,48,0) 45%,rgba(10,24,48,.92) 78%)}}
.logo{{position:absolute;top:60px;left:60px;width:220px;height:auto;opacity:.95;filter:drop-shadow(0 2px 8px rgba(0,0,0,.45))}}
.logo,.wm{{display:none!important}}
.brand{{position:absolute;top:150px;left:50%;transform:translateX(-50%);width:380px;opacity:.95}}
.wmc{{position:absolute;left:50%;top:var(--wy,50%);transform:translate(-50%,-50%);width:var(--ww,42%);opacity:.32;filter:drop-shadow(0 0 6px rgba(0,0,0,.35));pointer-events:none}}
.tag{{position:absolute;top:92px;right:56px;border:2px solid #c9a24a;color:#c9a24a;background:rgba(10,24,48,.55);font-weight:600;font-size:26px;letter-spacing:.2em;padding:12px 26px;border-radius:40px}}
.txt{{position:absolute;left:64px;right:64px;bottom:var(--b,90px)}}
.kick{{color:#c9a24a;font-weight:600;font-size:28px;letter-spacing:.2em;text-transform:uppercase;margin-bottom:14px}}
h1{{font-family:Corm;font-weight:600;font-size:118px;line-height:.98;margin-bottom:26px}}
h2{{font-family:Corm;font-weight:600;font-size:84px;line-height:1.02;margin-bottom:18px}}
h1 i,h2 i{{color:#c9a24a}}
.chips{{display:flex;gap:14px;flex-wrap:wrap}}
.chips span{{border:2px solid rgba(255,255,255,.45);border-radius:40px;padding:10px 24px;font-size:30px}}
.price{{font-family:Corm;font-size:96px;color:#c9a24a;line-height:1;margin-top:28px}}
p.lead{{font-size:34px;line-height:1.4;color:#e6ecf5;max-width:900px}}
.foot{{position:absolute;left:0;right:0;bottom:0;padding:22px 64px;background:#0e2340;color:#a9b8cc;font-size:24px;display:flex;justify-content:space-between}}
.foot b{{color:#fff;font-weight:600}}
.num{{position:absolute;top:96px;right:64px;font-size:26px;letter-spacing:.15em;color:rgba(255,255,255,.85);background:rgba(10,24,48,.55);padding:8px 18px;border-radius:30px}}
.wm{{position:absolute;width:180px;height:auto;top:56px;left:56px;opacity:.95;filter:drop-shadow(0 2px 8px rgba(0,0,0,.45))}}
.split .ph{{position:absolute;left:0;right:0;top:0;height:var(--ph);background-size:cover;background-position:center}}
.split .ph2{{position:absolute;right:64px;top:calc(var(--ph) - 170px);width:420px;height:280px;border-radius:18px;border:6px solid #0e2340;background-size:cover;background-position:center}}
.split .txt{{bottom:var(--b,150px)}}
ul.l{{list-style:none;padding:0;font-size:34px;line-height:1.7;color:#e6ecf5}}
ul.l li::before{{content:"◆  ";color:#c9a24a}}
.cta{{display:inline-flex;align-items:center;gap:16px;margin-top:34px;background:#25d366;color:#fff;font-weight:700;font-size:38px;padding:20px 36px;border-radius:20px;box-shadow:0 10px 26px rgba(37,211,102,.35);text-shadow:none}}
.small{{font-size:28px;color:#a9b8cc;margin-top:22px;line-height:1.5}}
"""

# ---------- estilos: 1 Clássico (azul e dourado), 2 Claro (editorial), 3 Moderno (faixas de cor) ----------
FF = lambda nome, arq, peso: f"@font-face{{font-family:{nome};font-weight:{peso};src:url({(F/arq).as_uri()})}}"
TEMAS = {1: "", 2: FF("Jost", "jost-latin-300-normal.woff2", 300) + FF("Jost", "jost-latin-500-normal.woff2", 500) + """
body{background:#fff;color:#0e2340;font-family:Jost}
.bg{inset:56px 56px var(--pb,560px) 56px;border-radius:4px}
.shade{display:none}
.tag{background:#fff;color:#0e2340;border:1px solid #0e2340;top:86px;right:86px;font-family:Jost;font-weight:500;letter-spacing:.3em}
.txt{left:90px;right:90px;text-align:center}
.kick{color:#8a93a3;font-family:Jost;font-weight:500;letter-spacing:.32em;font-size:24px}
h1,h2{font-family:Jost;font-weight:300;letter-spacing:.01em;color:#0e2340}
h1{font-size:92px!important;line-height:1.04}h2{font-size:68px!important;line-height:1.08}
h1::after,h2::after{content:"";display:block;width:90px;height:2px;background:#c9a24a;margin:26px auto 0}
h1 i,h2 i{font-style:normal;font-weight:500}
.chips{justify-content:center}.chips span{border:1px solid #d5d9e0;color:#24364f;font-family:Jost;font-weight:500}
.price{color:#0e2340;font-family:Jost;font-weight:500;font-size:70px!important}
.foot{background:#fff;border-top:1px solid #e6e8ec;color:#8a93a3;font-family:Jost}.foot b{color:#0e2340;font-weight:500}
.num{background:none;color:#8a93a3;top:86px;right:86px;font-family:Jost}
.split .ph{left:56px;right:56px;top:56px;border-radius:4px}
.split .ph2{border:8px solid #fff;right:96px;border-radius:4px}
ul.l{color:#24364f;display:inline-block;text-align:left;font-family:Jost}ul.l li::before{content:"—  ";color:#c9a24a}
.small{color:#8a93a3}.cta{font-family:Jost;font-weight:500}
/* capa, post e story 1: foto inteira com véu claro subindo de baixo, moldura fina dourada */
body.capa .bg{inset:0;border-radius:0}
body.capa .shade{display:block;background:linear-gradient(0deg,#fff 0,#fff 22%,rgba(255,255,255,.93) 34%,rgba(255,255,255,.55) 48%,rgba(255,255,255,0) 64%)}
body.capa::after{content:"";position:absolute;inset:30px 30px 96px 30px;border:1.5px solid rgba(201,162,74,.85);pointer-events:none}
body.capa .txt{bottom:150px!important}
body.capa .kick{display:flex;align-items:center;justify-content:center;gap:20px;color:#6d7686}
body.capa .kick::before,body.capa .kick::after{content:"";width:60px;height:1.5px;background:#c9a24a}
body.capa h1,body.capa h2{font-size:104px!important;font-weight:300;line-height:1}
body.capa h1::after,body.capa h2::after{display:none}
body.capa .chips span{border:0;padding:0 4px;font-size:30px;color:#24364f;letter-spacing:.06em}
body.capa .chips span+span::before{content:"·";margin-right:14px;color:#c9a24a}
body.capa .price{margin-top:18px}
body.capa .tag{top:66px;right:66px}
body.s1080x1920.capa .txt{bottom:260px!important}
body.s1080x1920.capa h1{font-size:118px!important}
body.s1080x1920.reel .bg{bottom:56px}
body.s1080x1920.reel .txt{background:#fff;padding:40px 44px}
.brand{background:#0e2340;padding:34px 40px;border-radius:4px;width:360px}
.txt .small[style*="c9a24a"]{color:#b08a36!important}
[style*="e6ecf5"]{color:#8a93a3!important}
""", 3: FF("Outfit", "outfit-latin-200-normal.woff2", 200) + FF("Outfit", "outfit-latin-300-normal.woff2", 300) + """
/* Moderno: só a escrita sobre a foto, sem faixa nem fundo (cor do texto segue a luz da foto) */
body{background:#0b1a33;--c:#fff;--sh:0 2px 18px rgba(0,0,0,.45)}
body.luz{--c:#0e2340;--sh:0 1px 14px rgba(255,255,255,.55)}
.shade{background:linear-gradient(180deg,rgba(6,14,30,.35) 0,rgba(6,14,30,0) 45%)}
body.luz .shade{background:linear-gradient(180deg,rgba(255,255,255,.28) 0,rgba(255,255,255,0) 45%)}
.txt{top:150px;bottom:auto!important;left:80px;right:80px;color:var(--c);text-shadow:var(--sh)}
.kick{color:var(--c);font-weight:600;font-size:26px;letter-spacing:.3em;opacity:.9}
h1,h2{font-family:Outfit;font-weight:200;text-transform:uppercase;letter-spacing:-.045em;color:var(--c);margin-bottom:22px}
h1{font-size:132px!important;line-height:.92}h2{font-size:92px!important;line-height:.95}
h1 i,h2 i{font-style:normal;color:var(--c);font-weight:300}
.chips{gap:0}.chips span{border:0;background:none;padding:0;color:var(--c);font-weight:700;font-size:32px!important;letter-spacing:.1em}
.chips span+span::before{content:"|";margin:0 18px;font-weight:400}
.chips[style*="gap:12px"]{display:grid;grid-template-columns:1fr 1fr;gap:6px 30px!important}
.chips[style*="gap:12px"] span::before{content:none!important}
.price{display:inline-block;color:var(--c);font-family:Montserrat,Mont;font-weight:700;font-size:58px!important;border:2px solid var(--c);border-radius:14px;padding:12px 26px;margin-top:30px}
ul.l{color:var(--c);font-weight:700;letter-spacing:.06em;font-size:30px}ul.l li::before{content:"";}
ul.l li+li::before{content:""}
.tag{top:auto!important;bottom:120px;left:80px;right:auto;background:none;border:2px solid var(--c);color:var(--c)}
.num{top:auto;bottom:120px;right:80px;background:none;color:var(--c);border:1px solid var(--c)}
.foot{background:none;color:var(--c);opacity:.9}.foot b{color:var(--c)}
.split .ph{inset:0;height:auto}
.split .ph2{top:auto;bottom:200px;left:80px;right:auto;width:360px;height:240px;border:3px solid #fff;border-radius:6px}
.wmc{top:auto!important;left:auto!important;bottom:190px;right:70px;transform:none;width:23%!important;opacity:.55}
.small{color:var(--c)}
.txt .small[style*="c9a24a"]{color:var(--c)!important}
body.s1080x1920 .txt{top:260px}
.brand{top:auto;bottom:260px;width:320px}
"""}
WA = ('<svg viewBox="0 0 32 32" width="46" height="46" style="flex:none"><path d="M16 3a13 13 0 0 0-11.2 19.6L3 29l6.6-1.7A13 13 0 1 0 16 3z" fill="#fff"/>'
      '<path d="M16 5.4a10.6 10.6 0 0 0-9 16.2l.3.4-1 3.8 3.9-1 .4.2A10.6 10.6 0 1 0 16 5.4z" fill="#25d366"/>'
      '<path d="M12.2 9.8c-.3-.6-.6-.6-.9-.6h-.8c-.3 0-.7.1-1 .5-.4.4-1.3 1.3-1.3 3.1s1.4 3.6 1.5 3.9c.2.2 2.6 4.2 6.5 5.7 3.2 1.3 3.9 1 4.6 1 .7-.1 2.3-.9 2.6-1.9.3-.9.3-1.7.2-1.9-.1-.2-.4-.3-.8-.5l-2.7-1.3c-.4-.1-.6-.2-.9.2l-1.2 1.5c-.2.3-.4.3-.8.1-.4-.2-1.6-.6-3.1-1.9-1.1-1-1.9-2.3-2.1-2.7-.2-.4 0-.6.2-.8l.6-.7.4-.6c.1-.3.1-.5 0-.7l-1.2-3.1z" fill="#fff"/></svg>')
def foot():
    return f'<div class="foot"><span><b>{c["nome"]}</b> · {c["creci"]}</span><span>R2 Imóveis · CRECI 28126</span></div>'

d = dados
MY = base.get("marca_y")
CARDS = {}
# Carrossel 4:5
W, H = 1080, 1350
CARDS["carrossel-01"] = (W, H, f'''<div class="bg" style="background-image:url({foto(d["capa"])});background-position:58% center"></div><div class="shade"></div><img class="wmc" src="{MARCA}" style="--wy:{int((.22 if MY else .40)*100)}%">
<img class="logo" src="{MARCA}"><div class="tag">À VENDA</div>
<div class="txt" style="--b:110px"><div class="kick">{d["local"]}</div><h1>{d["nome"]}</h1>
<div class="chips"><span>{d["area"]}</span><span>{d["suites"]}</span><span>{d["vagas"]}</span></div></div>{foot()}''')
for i, (n, n2, kick, tit, itens) in enumerate(d["slides"], start=2):
    CARDS[f"carrossel-{i:02d}"] = (W, H, f'''<div class="split" style="--ph:760px"><div class="ph" style="background-image:url({foto(n)})"></div><img class="wmc" src="{MARCA}" style="--wy:calc(var(--ph) * {MY or .5})">
{f'<div class="ph2" style="background-image:url({foto(n2)})"></div>' if n2 is not None else ''}
<img class="wm" src="{MARCA}"><div class="num">{i:02d} / {len(d["slides"])+3}</div>
<div class="txt"><div class="kick">{kick}</div><h2>{tit}</h2><ul class="l">{"".join(f"<li>{x}</li>" for x in itens)}</ul></div></div>{foot()}''')
k = len(d["slides"]) + 2
CARDS[f"carrossel-{k:02d}"] = (W, H, f'''<div class="split" style="--ph:640px"><div class="ph" style="background-image:url({foto(d["lazer_foto"])})"></div><img class="wmc" src="{MARCA}" style="--wy:calc(var(--ph) * {MY or .5})">
<img class="wm" src="{MARCA}"><div class="num">{k:02d} / {k+1}</div>
<div class="txt" style="--b:130px"><div class="kick">Condomínio</div><h2>Lazer <i>completo</i></h2>
<div class="chips" style="gap:12px">{"".join(f"<span style='font-size:27px;padding:8px 20px'>{x}</span>" for x in d["lazer"])}</div></div></div>{foot()}''')
k += 1
CARDS[f"carrossel-{k:02d}"] = (W, H, f'''<img class="brand" src="{MARCA}"><div class="num">{k:02d} / {k}</div>
<div class="txt" style="--b:150px"><div class="kick">{d["nome"]} · {d["local"]}</div><h2>Agende sua <i>visita</i></h2>
<div class="price">{d["preco"]}</div>
<div class="small">{d["area"]} · {d["suites"]} · {d["vagas"]}</div>
<div class="cta">{WA}<span>WhatsApp {c["whats"]}</span></div>
<div class="small">Revista completa do imóvel no link da bio</div>
<div class="small" style="margin-top:14px;color:#c9a24a">@r2i.moveis · www.r2imoveisdf.com.br</div></div>{foot()}''')

# Post quadrado
CARDS["post-1080x1080"] = (1080, 1080, f'''<div class="bg" style="background-image:url({foto(d["post"])})"></div><div class="shade"></div><img class="wmc" src="{MARCA}" style="--wy:{int((.22 if MY else .40)*100)}%">
<img class="logo" src="{MARCA}"><div class="tag">À VENDA</div>
<div class="txt" style="--b:100px"><div class="kick">{d["local"]}</div><h2 style="font-size:96px">{d["nome"]}</h2>
<div class="chips"><span>{d["area"]}</span><span>{d["suites"]}</span><span>{d["vagas"]}</span></div>
<div class="price" style="font-size:80px;margin-top:20px">{d["preco"]}</div></div>{foot()}''')

# Stories 9:16
SW, SH = 1080, 1920
CARDS["stories-01"] = (SW, SH, f'''<div class="bg" style="background-image:url({foto(d["capa"])});background-position:58% center"></div><div class="shade"></div><img class="wmc" src="{MARCA}" style="--wy:{int((.22 if MY else .40)*100)}%">
<img class="logo" src="{MARCA}" style="top:120px"><div class="tag" style="top:156px">À VENDA</div>
<div class="txt" style="--b:330px"><div class="kick">{d["local"]}</div><h1 style="font-size:130px">{d["nome"]}</h1>
<div class="chips"><span>{d["area"]}</span><span>{d["suites"]}</span><span>{d["vagas"]}</span></div>
<div class="price">{d["preco"]}</div></div>
<div style="position:absolute;left:0;right:0;bottom:170px;text-align:center;font-size:32px;color:#e6ecf5;letter-spacing:.05em">Toque no link para ver a revista ↑</div>{foot()}''')
CARDS["stories-02"] = (SW, SH, f'''<div class="split" style="--ph:1060px"><div class="ph" style="background-image:url({foto(d["story2"])})"></div><img class="wmc" src="{MARCA}" style="--wy:calc(var(--ph) * {MY or .5})">
<img class="wm" src="{MARCA}" style="top:120px">
<div class="txt" style="--b:200px"><div class="kick">Destaques</div><h2>Feito para <i>receber</i></h2>
<ul class="l">{"".join(f"<li>{x}</li>" for x in d["destaques"])}</ul>
<div class="cta">{WA}<span>WhatsApp {c["whats"]}</span></div>
<div class="small" style="margin-top:18px;color:#c9a24a">@r2i.moveis · www.r2imoveisdf.com.br</div></div></div>{foot()}''')

# Quadros do Reels (9:16)
for i,(n,kick,tit) in enumerate(d["reels"],start=1):
    CARDS[f"_reel-{i:02d}"] = (SW, SH, f'''<div class="bg" style="background-image:url({foto(n)})"></div>
<div class="shade" style="background:linear-gradient(180deg,rgba(10,24,48,.5) 0,rgba(10,24,48,0) 18%,rgba(10,24,48,0) 55%,rgba(10,24,48,.9) 85%)"></div><img class="wmc" src="{MARCA}" style="--wy:{int((.22 if MY else .42)*100)}%">
<img class="logo" src="{MARCA}" style="top:120px;width:130px;height:130px">
<div class="txt" style="--b:300px"><div class="kick">{kick}</div><h2 style="font-size:104px">{tit}</h2></div>{foot()}''')

import re as _re
from PIL import Image as _Img
def claro(body):
    m = _re.search(r"url\((file://[^)]+\.jpg)\)", body)
    if not m: return False
    im = _Img.open(m.group(1)[7:]).convert("L"); W_, H_ = im.size
    reg = im.crop((0, int(H_ * .08), W_, int(H_ * .45))).resize((64, 64))
    return sum(reg.getdata()) / 4096 > 128
html = lambda w, h, body, tema, extra: (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>:root{{--w:{w}px;--h:{h}px}}{CSS}{TEMAS[tema]}</style></head>'
                                        f'<body class="s{w}x{h} {extra}">{body}</body></html>')
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
    for tema in (1, 2, 3):
        pasta = saida / f"e{tema}"; pasta.mkdir(parents=True, exist_ok=True)
        for nome, (w, h, body) in CARDS.items():
            pg = nav.new_page(viewport={"width": w, "height": h})
            tmp = pasta / f"_{nome}.html"; tmp.write_text(html(w, h, body, tema, ("reel " if nome.startswith("_reel") else "") + ("luz " if tema == 3 and claro(body) else "") + ("capa" if nome in ("carrossel-01", "post-1080x1080", "stories-01") else "")), encoding="utf-8")
            pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
            pg.screenshot(path=str(pasta / f"{nome}.jpg"), type="jpeg", quality=90)
            tmp.unlink(); pg.close()
    nav.close()

import shutil, subprocess, zipfile
kit = saida.parent; arq = kit / "arquivos"
if arq.exists(): shutil.rmtree(arq)
arq.mkdir()
Dur, Fd = 3.3, 0.5
for tema in (1, 2, 3):
    pasta = saida / f"e{tema}"
    dest = arq if tema == 1 else arq / f"e{tema}"; dest.mkdir(exist_ok=True)
    for f in pasta.glob("*.jpg"):
        if not f.name.startswith("_"): shutil.copy(f, dest / f.name)
    # vídeo Reels/TikTok: quadros do reels + story de destaques no final
    quadros = sorted(pasta.glob("_reel-*.jpg")) + [pasta / "stories-02.jpg"]
    args = []
    for q in quadros: args += ["-loop", "1", "-t", str(Dur), "-i", str(q)]
    fc = "".join(f"[{i}:v]scale=1620:2880,zoompan=z='min(zoom+0.0007,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=99:s=1080x1920:fps=30,setsar=1,format=yuv420p,trim=duration={Dur}[v{i}];" for i in range(len(quadros)))
    prev = "v0"
    for i in range(1, len(quadros)):
        fc += f"[{prev}][v{i}]xfade=transition=fade:duration={Fd}:offset={round(i*(Dur-Fd),2)}[x{i}];"; prev = f"x{i}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex", fc.rstrip(";"), "-map", f"[{prev}]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-movflags", "+faststart", str(dest / f"reels-{kit.name}.mp4")], check=True)
shutil.rmtree(saida)
# o .zip é montado no próprio navegador (kit-share.js), para não ocupar espaço no site
for velho in kit.glob("kit-*.zip"): velho.unlink()
shutil.copy(AQUI / "logo.jpg", kit / "logo.jpg")
import html as H
n_car = len(sorted(arq.glob("carrossel-*.jpg")))
leg = base["kit"]["legendas"]
pg = (AQUI / "kit_modelo.html").read_text(encoding="utf-8")
rep = {"{{NOME}}": H.escape(base["nome"]), "{{LOCAL}}": H.escape(base["local"]),
       "{{CORRETOR}}": H.escape(f'{base["corretor"]["nome"]}, {base["corretor"]["creci"]}'),
       "{{SLUG}}": kit.name, "{{NCAR}}": str(n_car),
       "{{REVISTA}}": f"https://portal.r2imoveisdf.com.br/revista/{kit.name}/",
       "{{LEG_IG}}": H.escape(leg["instagram"]), "{{LEG_TT}}": H.escape(leg["tiktok"]), "{{LEG_WA}}": H.escape(leg["whatsapp"])}
for a, b in rep.items(): pg = pg.replace(a, b)
(kit / "index.html").write_text(pg, encoding="utf-8")
print("kit:", f"https://portal.r2imoveisdf.com.br/kit/{kit.name}/")
