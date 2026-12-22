"""Robô do Portal R2 Imóveis: revista + kit de redes sociais, sem intervenção.

Roda no GitHub Actions (.github/workflows/pedidos.yml), a cada 5 minutos, das 7h às 22h (Brasília).
1. Lê os pedidos novos do formulário Jotform 263536380614054.
2. Aceita só link do site da R2 (r2imoveisdf.com.br). Link do WImóveis: pede o link do site da R2.
3. Lê os dados e as fotos do anúncio no site da R2 (__NEXT_DATA__).
4. Pede ao Claude (API da Anthropic) os textos da revista e do kit, no formato dos exemplos.
5. Gera a revista e o kit, publica no GitHub Pages e envia o e-mail ao corretor (cópia para a R2).
Falhas viram e-mail de aviso para rodrigorobert.r2imoveis@gmail.com. Nunca falha em silêncio.

Segredos (GitHub > Settings > Secrets > Actions): ANTHROPIC_API_KEY, JOTFORM_API_KEY, GMAIL_APP_PASSWORD.
Uso:  python3 robo.py --verificar      (só diz se há pedido novo; escreve tem=1/0 em $GITHUB_OUTPUT)
      python3 robo.py                  (processa os pedidos novos)
      python3 robo.py --teste LINK     (gera a partir de um link e envia só para a R2)
"""
import base64, datetime as dt, hashlib, html, io, json, os, pathlib, re, smtplib, subprocess, sys, time, traceback
import unicodedata, urllib.parse, urllib.request
from email.message import EmailMessage

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
PEDIDOS = AQUI / "pedidos.json"
FORM = "263536380614054"
ID_MINIMO = 6736231219229322836          # envios até este já foram tratados à mão
R2_EMAIL = "rodrigorobert.r2imoveis@gmail.com"
PORTAL = "https://portal.r2imoveisdf.com.br"
MODELO = os.environ.get("ROBO_MODELO", "claude-sonnet-5-5")
CAPTADOR = "Rodrigo Robert, CRECI-DF 21.688 · (61) 98345-0900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
PROIBIDO = re.compile(r"\b(andar|andares|unidade|bloco)\b", re.I)


class Recusa(Exception):
    """Pedido que não deve ser gerado; o texto vai para o corretor."""
    def __init__(self, assunto, texto):
        super().__init__(texto); self.assunto = assunto; self.texto = texto


def log(*a):
    print(*a, flush=True)


def aviso_actions(titulo, msg):
    print(f"::notice title={titulo}::{msg}".replace("\n", " "), flush=True)


# ---------------------------------------------------------------- rede
def get(url, headers=None, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def post_json(url, dados, headers):
    req = urllib.request.Request(url, data=json.dumps(dados).encode(), method="POST",
                                 headers={"content-type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


# ---------------------------------------------------------------- pedidos
def carregar_pedidos():
    return json.loads(PEDIDOS.read_text(encoding="utf-8")) if PEDIDOS.exists() else []


def salvar_pedidos(lista):
    PEDIDOS.write_text(json.dumps(lista, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def envios_jotform():
    chave = os.environ["JOTFORM_API_KEY"].strip()
    erros = []
    for base in ("https://api.jotform.com", "https://eu-api.jotform.com"):
        url = f"{base}/form/{FORM}/submissions?limit=50&orderby=created_at&direction=DESC"
        for extra in ({"APIKEY": chave}, None):
            try:
                u = url if extra else url + "&apiKey=" + urllib.parse.quote(chave)
                return json.loads(get(u, extra or {}))["content"]
            except Exception as e:
                erros.append(f"{base.split('//')[1]}: {e}")
    raise RuntimeError("; ".join(erros))


def novos(envios, pedidos):
    feitos = {str(p["id"]) for p in pedidos if p.get("status") != "tentar de novo"}
    out = []
    for e in envios:
        if e.get("status") not in (None, "ACTIVE", "CUSTOM"):
            continue
        if int(e["id"]) <= ID_MINIMO or str(e["id"]) in feitos:
            continue
        out.append(e)
    return sorted(out, key=lambda e: int(e["id"]))


def respostas(envio):
    """Devolve nome, creci, whats, email, link, obs a partir de um envio do Jotform."""
    r = {"nome": "", "creci": "", "whats": "", "email": "", "link": "", "obs": ""}
    for a in envio.get("answers", {}).values():
        nome, rot, ans = a.get("name", ""), (a.get("text") or "").lower(), a.get("answer")
        txt = a.get("prettyFormat") or (" ".join(str(v) for v in ans.values() if v) if isinstance(ans, dict) else ans) or ""
        txt = str(txt).strip()
        if nome == "nomeCompleto" or "nome" in rot and "corretor" in rot:
            r["nome"] = txt
        elif "creci" in rot or nome == "textbox":
            r["creci"] = txt
        elif a.get("type") == "control_phone" or "whats" in rot:
            r["whats"] = re.sub(r"\D", "", txt)
        elif a.get("type") == "control_email" or "e-mail" in rot:
            r["email"] = txt
        elif "link" in rot:
            r["link"] = txt
        elif "observa" in rot:
            r["obs"] = txt
    r["nome"] = re.sub(r"\s+", " ", r["nome"]).strip().title()
    if len(r["whats"]) == 13 and r["whats"].startswith("55"):
        r["whats"] = r["whats"][2:]
    return r


# ---------------------------------------------------------------- anúncio no site da R2
def validar_link(link):
    m = re.search(r"https?://[^\s]+", link or "")
    url = m.group(0).rstrip(").,;") if m else ""
    host = urllib.parse.urlparse(url).hostname or ""
    if host.endswith("r2imoveisdf.com.br") or host.endswith("rrassessoriaimob.site.arboimoveis.com.br"):
        return url
    if "wimoveis" in host or "imovelweb" in host:
        raise Recusa("Pedido de revista · envie o link do site da R2",
                     "Recebemos seu pedido de revista, mas agora a revista e o kit são gerados automaticamente a partir "
                     "do anúncio no site da R2 Imóveis. Abra o imóvel em www.r2imoveisdf.com.br, copie o endereço da "
                     "página e faça um novo pedido em portal.r2imoveisdf.com.br. Em poucos minutos a revista chega no seu e-mail.")
    raise Recusa("Pedido de revista · link não aceito",
                 "Recebemos seu pedido de revista, mas o link enviado não é de um anúncio do site da R2 Imóveis. "
                 "A revista e o kit só são gerados a partir dos anúncios em www.r2imoveisdf.com.br. "
                 "É só abrir o imóvel no site da R2, copiar o endereço da página e enviar um novo pedido em portal.r2imoveisdf.com.br.")


def ler_anuncio(url):
    try:
        pagina = get(url).decode("utf-8", "replace")
    except Exception as e:
        raise RuntimeError(f"não consegui abrir o anúncio ({e})")
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', pagina, re.S)
    if not m:
        raise RuntimeError("a página do anúncio não trouxe os dados do imóvel (__NEXT_DATA__)")
    im = (json.loads(m.group(1)).get("props", {}).get("pageProps", {}) or {}).get("imovel")
    if not im:
        raise Recusa("Pedido de revista · anúncio não encontrado",
                     "Recebemos seu pedido, mas o link não abre um anúncio de imóvel no site da R2 "
                     "(pode ter sido retirado do ar). Confira o link no site www.r2imoveisdf.com.br e envie um novo pedido.")
    if not im.get("imv_ativo", True):
        raise Recusa("Pedido de revista · anúncio inativo",
                     "Recebemos seu pedido, mas esse anúncio está inativo no site da R2. Escolha um imóvel ativo e envie um novo pedido.")
    return im


def resumo_anuncio(im):
    """Só os campos úteis, sem andar, unidade ou bloco."""
    campos = {
        "titulo": im.get("imv_titulo"), "condominio_nome": im.get("imv_nome_cond"),
        "preco_venda": im.get("imv_preco_venda"), "preco_locacao": im.get("imv_preco_locacao"),
        "condominio_valor_mensal": im.get("imv_preco_cond"), "iptu": im.get("imv_preco_iptu"),
        "area_util_m2": im.get("imv_area_util"), "area_total_m2": im.get("imv_area_total"),
        "area_construida_m2": im.get("imv_area_construida"), "area_terreno_m2": im.get("imv_area_terreno"),
        "quartos": im.get("imv_qtd_dorm"), "suites": im.get("imv_qtd_suite"), "banheiros": im.get("imv_qtd_banheiros"),
        "vagas": im.get("imv_qtd_vagas"), "cidade": im.get("imv_cidade"), "bairro": im.get("imv_bairro"),
        "endereco": im.get("imv_endereco"), "uf": im.get("imv_estado"),
        "descricao": im.get("imv_obs"),
        "comodidades": [((c.get("comodidade") or {}).get("cmd_nome")) for c in im.get("comodidades") or []],
        "codigo": im.get("imv_cod_gaia") or im.get("imv_cod_origem"),
    }
    for k in ("titulo", "descricao"):  # tira menções a andar, unidade ou bloco antes de mandar ao Claude
        if campos.get(k):
            campos[k] = re.sub(r"\s*[-–,;]?\s*\b(andar|unidade|bloco)\b[^-–,;.\n*]*", "", campos[k], flags=re.I)
    return {k: v for k, v in campos.items() if v not in (None, "", [], 0)}


def baixar_fotos(im, url_anuncio, pasta):
    from PIL import Image
    pasta.mkdir(parents=True, exist_ok=True)
    origem = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url_anuncio))
    fotos = [f.get("imvft_url") for f in im.get("fotos") or [] if f.get("imvft_url")][:24]
    ok = []
    for u in fotos:
        n = len(ok)
        tentativas = [f"{origem}/_next/image?url={urllib.parse.quote(u, safe='')}&w=1920&q=90",
                      f"https://www.r2imoveisdf.com.br/_next/image?url={urllib.parse.quote(u, safe='')}&w=1920&q=90"]
        for t in tentativas:
            try:
                dado = get(t, {"Accept": "image/jpeg,image/*", "Referer": url_anuncio})
                img = Image.open(io.BytesIO(dado)).convert("RGB")
                break
            except Exception:
                img = None
        if img is None:
            log("foto não baixou:", u); continue
        if img.width > 1400:
            img = img.resize((1400, round(img.height * 1400 / img.width)), Image.LANCZOS)
        img.save(pasta / f"f{n:02d}.jpg", quality=90)
        ok.append(f"f{n:02d}")
    if len(ok) < 4:
        raise RuntimeError(f"só {len(ok)} fotos baixadas do anúncio (mínimo 4)")
    return ok


# ---------------------------------------------------------------- Claude
REGRAS = """Você prepara os textos da revista digital e do kit de redes sociais de um imóvel da R2 Imóveis (Brasília/DF).
Responda SOMENTE com um objeto JSON válido, com exatamente as mesmas chaves do EXEMPLO (sem "corretor" e sem "captador",
que o sistema preenche). Regras que nunca podem ser quebradas:
1. Só use informações que o anúncio traz (campos e descrição) ou que aparecem claramente nas fotos. Não invente nada.
   O que o anúncio não informa fica de fora (sem "a confirmar"). Se houver divergência entre campo e descrição, use o campo.
2. Nunca mencione andar, posição do andar ("andar alto"), número da unidade ou bloco, em nenhum texto.
3. Fotos: use só os códigos da lista recebida (f00, f01...). Distribua as fotos por ambiente: "social" (salas, varanda,
   cozinha, lavabo...), "intima" (quartos, suítes, banheiros, área de serviço) e "condominio.foto" (fachada, área comum, lazer).
   Legendas curtas e fiéis ao que aparece. Marque com true (terceiro item) as fotos de destaque, no máximo 2 por seção.
   "capa" = a foto mais bonita e representativa (de preferência sala, fachada ou vista). Não repita a mesma foto no "duo".
4. "kit.slides": 4 cards [foto_fundo, foto_detalhe, chamada curta, título com <i>...</i>, 3 itens]; "kit.reels": 6 quadros
   [foto, chamada, título com <i>...</i>]; "kit.destaques": 4 linhas; "kit.lazer": itens de lazer; "kit.area", "kit.suites",
   "kit.vagas": textos curtos (se não houver vaga, use outra informação forte, como no exemplo).
5. "kit.legendas": instagram, tiktok e whatsapp, no estilo do exemplo, com o nome, o CRECI e o WhatsApp do CORRETOR informado,
   "R2 Imóveis · CRECI 28126" e "@r2i.moveis · www.r2imoveisdf.com.br". A do WhatsApp traz o link da revista informado.
6. "preco": número inteiro (venda) ou aluguel mensal (locação, com "finalidade": "Locação").
7. "marca_y": 0.82 somente se as fotos tiverem logotipo ou nome da Atalaia (ou outra marca d'água) no centro; senão, omita.
   Se as fotos tiverem marca d'água de imobiliária que não seja R2 nem Atalaia, responda {"recusar": "motivo"}.
8. Português do Brasil, tom elegante e direto. "titulo" e títulos de seção podem ter um trecho em <i>...</i>.
"""


def pedir_ao_claude(anuncio, fotos_ok, pasta, corretor, slug, obs, aviso_extra=""):
    from PIL import Image
    exemplo = json.loads((AQUI / "exemplos" / "casa-park-way.json").read_text(encoding="utf-8"))
    exemplo.pop("corretor", None); exemplo.pop("captador", None)
    conteudo = [{"type": "text", "text": "EXEMPLO (formato a seguir):\n" + json.dumps(exemplo, ensure_ascii=False)}]
    conteudo.append({"type": "text", "text": "ANÚNCIO (site da R2):\n" + json.dumps(anuncio, ensure_ascii=False, indent=1)})
    conteudo.append({"type": "text", "text": (
        f"CORRETOR que pediu: {corretor['nome']} · {corretor['creci']} · WhatsApp ({corretor['whats'][:2]}) "
        f"{corretor['whats'][2:7]}-{corretor['whats'][7:]}\nLink da revista: {PORTAL}/revista/{slug}/\n"
        + (f"Observações do corretor (siga se não contrariarem as regras): {obs}\n" if obs else "")
        + f"FOTOS do anúncio, na ordem ({len(fotos_ok)}): " + ", ".join(fotos_ok))})
    for f in fotos_ok:
        im = Image.open(pasta / f"{f}.jpg"); im.thumbnail((560, 560))
        b = io.BytesIO(); im.save(b, "JPEG", quality=70)
        conteudo.append({"type": "text", "text": f})
        conteudo.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                     "data": base64.b64encode(b.getvalue()).decode()}})
    if aviso_extra:
        conteudo.append({"type": "text", "text": aviso_extra})
    resp = post_json("https://api.anthropic.com/v1/messages",
                     {"model": MODELO, "max_tokens": 12000, "system": REGRAS,
                      "messages": [{"role": "user", "content": conteudo}]},
                     {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    texto = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")
    m = re.search(r"\{.*\}", texto, re.S)
    if not m:
        raise RuntimeError("o Claude não devolveu JSON")
    return json.loads(m.group(0))


def problemas(d, fotos_ok):
    p = []
    if "recusar" in d:
        return p
    for k in ("nome", "local", "resumo", "preco", "meta", "capa", "titulo", "destaques", "duo", "ficha", "social",
              "intima", "condominio", "custos", "kit"):
        if k not in d:
            p.append(f"falta a chave {k}")
    if p:
        return p
    texto = json.dumps(d, ensure_ascii=False)
    for t in set(PROIBIDO.findall(texto)):
        p.append(f'o texto menciona "{t}" (proibido: andar, unidade, bloco)')
    for f in set(re.findall(r'"(f\d\d)"', texto)):
        if f not in fotos_ok:
            p.append(f"foto {f} não existe")
    k = d["kit"]
    for c in ("area", "suites", "vagas", "slides", "reels", "destaques", "legendas", "lazer"):
        if c not in k:
            p.append(f"falta kit.{c}")
    if len(k.get("slides", [])) != 4: p.append("kit.slides precisa de 4 cards")
    if len(k.get("reels", [])) != 6: p.append("kit.reels precisa de 6 quadros")
    if not isinstance(d.get("preco"), (int, float)): p.append("preco precisa ser número")
    return p


# ---------------------------------------------------------------- slug
def slugify(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"^(residencial|edificio|condominio|ed\.?|cond\.?)\s+", "", t.strip())
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40].strip("-") or "imovel"


def escolher_slug(base, codigo, ch_corretor, primeiro_nome, pedidos):
    for p in pedidos:
        if p.get("codigo") == codigo and p.get("corretor") == ch_corretor and p.get("slug"):
            return p["slug"]
    mesmo_imovel = any(p.get("codigo") == codigo for p in pedidos)
    slug = f"{base}-{slugify(primeiro_nome)}" if mesmo_imovel else base
    def ocupado(s):
        return (RAIZ / "revista" / s).exists() and not any(
            p.get("slug") == s and p.get("codigo") == codigo and p.get("corretor") == ch_corretor for p in pedidos)
    if ocupado(slug):
        slug = f"{slug}-{slugify(codigo.split('_')[0])}"
    n = 2
    while ocupado(slug):
        slug = re.sub(r"-\d+$", "", slug) + f"-{n}"; n += 1
    return slug


# ---------------------------------------------------------------- e-mail
def enviar_email(para, assunto, corpo_html, anexo=None, copia_r2=True):
    msg = EmailMessage()
    msg["From"] = f"Portal R2 Imóveis <{R2_EMAIL}>"
    msg["To"] = para
    if copia_r2 and para.lower() != R2_EMAIL:
        msg["Cc"] = R2_EMAIL
    msg["Subject"] = assunto
    msg.set_content(re.sub(r"<[^>]+>", "", corpo_html.replace("<br>", "\n").replace("</p>", "\n\n")))
    msg.add_alternative(corpo_html, subtype="html")
    if anexo:
        msg.add_attachment(anexo.read_bytes(), maintype="application", subtype="pdf", filename=anexo.name)
    senha = re.sub(r"\s", "", os.environ["GMAIL_APP_PASSWORD"])
    erros = []
    for tentativa in range(2):
        for porta in (465, 587):
            etapa = "conexão"
            try:
                srv = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) if porta == 465 else smtplib.SMTP("smtp.gmail.com", 587, timeout=60)
                with srv as s:
                    if porta == 587:
                        s.ehlo(); s.starttls(); s.ehlo()
                    etapa = "login"
                    s.login(R2_EMAIL, senha)
                    etapa = "envio"
                    s.send_message(msg)
                return
            except smtplib.SMTPAuthenticationError as e:
                raise RuntimeError(f"o Gmail recusou a senha de app (GMAIL_APP_PASSWORD): {e.smtp_code}")
            except Exception as e:
                erros.append(f"porta {porta}, {etapa}: {type(e).__name__} {e}")
        time.sleep(10)
    raise RuntimeError("e-mail não saiu: " + " | ".join(erros))


def aviso_r2(assunto, texto):
    try:
        enviar_email(R2_EMAIL, f"[Robô do portal] {assunto}",
                     f"<p>{html.escape(texto).replace(chr(10), '<br>')}</p><p>Portal R2 Imóveis</p>", copia_r2=False)
    except Exception as e:
        log("aviso para a R2 não saiu:", e)


def email_pronto(c, d, slug, pdf):
    e = html.escape
    link_rev, link_kit = f"{PORTAL}/revista/{slug}/", f"{PORTAL}/kit/{slug}/"
    pessoal = f"{PORTAL}/?" + urllib.parse.urlencode({"nome": c["nome"], "creci": c["creci"], "whats": c["whats"], "email": c["email"]},
                                                     quote_via=urllib.parse.quote)
    corpo = f"""<div style="font-family:Arial,sans-serif;font-size:15px;color:#0e2340;line-height:1.5">
<p>Olá, {e(c['nome'].split()[0])}!</p>
<p>A revista e o kit de redes sociais do imóvel <b>{e(d['nome'])}</b> estão prontos.</p>
<p><b>Revista digital:</b> <a href="{link_rev}">{link_rev}</a><br>
<b>Kit para redes sociais</b> (carrossel, post, stories, reels e legendas): <a href="{link_kit}">{link_kit}</a></p>
<p>Envie o link da revista ao cliente pelo WhatsApp. O PDF da revista vai anexado a este e-mail.</p>
<p style="font-size:13px;color:#555">Salve este link: abrindo o portal por ele, seus dados já vão preenchidos nos próximos pedidos
(avaliação e revista).<br><a href="{e(pessoal)}">{e(pessoal)}</a></p>
<p>Portal R2 Imóveis<br>R2 Imóveis · CRECI 28126 · DF Century Plaza, sala 603B, Águas Claras/DF<br>
Instagram @r2i.moveis · www.r2imoveisdf.com.br</p></div>"""
    enviar_email(c["email"], f"Revista e kit prontos · {d['nome']}", corpo, pdf)


def email_recusa(c, r):
    corpo = (f"<p>Olá, {html.escape((c['nome'] or 'corretor').split()[0])}!</p><p>{html.escape(r.texto)}</p>"
             "<p>Equipe R2 Imóveis</p>")
    enviar_email(c["email"], r.assunto, corpo)


# ---------------------------------------------------------------- git / Pages
def sh(*cmd, **kw):
    log("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=RAIZ, check=True, **kw)


def publicar(slug, msg):
    caminhos = ["ferramentas/pedidos.json"] + ([f"revista/{slug}", f"kit/{slug}"] if slug else [])
    sh("git", "add", "-A", *caminhos)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode == 0:
        return
    sh("git", "-c", "user.name=R2 Imóveis", "-c", "user.email=r2imoveisdf@users.noreply.github.com", "commit", "-q", "-m", msg)
    for i in range(4):
        if subprocess.run(["git", "push", "-q"], cwd=RAIZ).returncode == 0:
            return
        subprocess.run(["git", "pull", "-q", "--rebase"], cwd=RAIZ)
        time.sleep(5)
    raise RuntimeError("não consegui publicar no GitHub (git push)")


def esperar_pages(slug, marca, limite=480):
    fim = time.time() + limite
    while time.time() < fim:
        try:
            if marca in get(f"{PORTAL}/revista/{slug}/?v={int(time.time())}", {"Cache-Control": "no-cache"}).decode("utf-8", "replace"):
                return True
        except Exception:
            pass
        time.sleep(15)
    return False


# ---------------------------------------------------------------- um pedido
def processar(envio_id, c, pedidos, teste=False):
    agora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
    anterior = next((p for p in pedidos if str(p.get("id")) == str(envio_id) and p.get("status") == "tentar de novo"), None)
    if anterior:
        pedidos.remove(anterior)
    reg = {"id": ("teste-" + agora.strftime("%Y%m%d%H%M")) if teste else str(envio_id), "slug": "",
           "data": agora.strftime("%Y-%m-%d"), "status": "em andamento",
           "tentativas": (anterior or {}).get("tentativas", 0) + 1}
    pedidos.append(reg)
    publicado = False
    try:
        if not c["email"] or "@" not in c["email"]:
            raise RuntimeError("o pedido veio sem e-mail válido do corretor")
        if not c["nome"]:
            raise RuntimeError("o pedido veio sem o nome do corretor")
        if len(c["whats"]) != 11:
            raise RuntimeError(f"WhatsApp do corretor inválido ({c['whats'] or 'vazio'})")
        if c["creci"] and not c["creci"].upper().startswith("CRECI"):
            c["creci"] = "CRECI-DF " + c["creci"]
        url = validar_link(c["link"])
        im = ler_anuncio(url)
        anuncio = resumo_anuncio(im)
        codigo = anuncio.get("codigo") or hashlib.sha1(url.encode()).hexdigest()[:8]
        ch = hashlib.sha256(c["email"].lower().encode()).hexdigest()[:12]
        base = slugify(anuncio.get("condominio_nome") or anuncio.get("titulo"))
        slug = (anterior or {}).get("slug") or escolher_slug(base, codigo, ch, c["nome"].split()[0], pedidos)   # refazer mantém o mesmo link
        reg.update(slug=slug, codigo=codigo, corretor=ch, link=url)
        pasta = pathlib.Path("/tmp/fotos") / slug
        fotos_ok = baixar_fotos(im, url, pasta)
        log(f"{len(fotos_ok)} fotos; slug {slug}")
        d = pedir_ao_claude(anuncio, fotos_ok, pasta, c, slug, c["obs"])
        p = problemas(d, fotos_ok)
        if p:
            log("ajustes pedidos ao Claude:", p)
            d = pedir_ao_claude(anuncio, fotos_ok, pasta, c, slug, c["obs"],
                                "ATENÇÃO, corrija estes problemas da sua resposta anterior: " + "; ".join(p))
            p = problemas(d, fotos_ok)
            if p:
                raise RuntimeError("os textos gerados não passaram na conferência: " + "; ".join(p))
        if "recusar" in d:
            raise Recusa("Pedido de revista · fotos não aceitas",
                         "Recebemos seu pedido, mas as fotos desse anúncio têm marca de outra imobiliária, e a revista só "
                         "é gerada com fotos da R2 Imóveis. Fale com a R2 para ajustar o anúncio.")
        reg.update(nome=d["nome"], tipo="revista")
        d["corretor"] = {"nome": c["nome"], "creci": c["creci"] or "CRECI-DF", "whats": c["whats"]}
        d["captador"] = CAPTADOR
        jarq = pathlib.Path(f"/tmp/{slug}.json"); jarq.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        pdf = pathlib.Path(f"/tmp/Revista R2 - {re.sub(r'[^0-9A-Za-zÀ-ÿ .-]', '', d['nome']).strip()}.pdf")
        sh(sys.executable, str(AQUI / "gerar_revista.py"), str(jarq), str(pasta), str(RAIZ / "revista" / slug), str(pdf))
        sh(sys.executable, str(AQUI / "gerar_kit.py"), str(jarq), str(pasta), str(RAIZ / "kit" / slug))
        rev = RAIZ / "revista" / slug / "index.html"
        idx = rev.read_text(encoding="utf-8")
        if PROIBIDO.search(re.sub(r"<[^>]+>", " ", idx)):
            raise RuntimeError("a revista gerada menciona andar/unidade/bloco; nada foi publicado")
        marca = f"r2-{int(time.time())}"
        rev.write_text(idx.replace("</body>", f"<!-- {marca} --></body>"), encoding="utf-8")
        reg["status"] = "enviado (teste)" if teste else "enviado"
        salvar_pedidos(pedidos)
        publicar(slug, f"Revista e kit: {slug}")
        publicado = True
        if not esperar_pages(slug, marca):
            aviso_actions("Pages", "a página demorou a atualizar; e-mail enviado assim mesmo")
        email_pronto(c, d, slug, pdf)
        aviso_actions("Pedido", f"{reg['id']}: {slug} enviado")
    except Recusa as r:
        reg["status"] = "recusado: " + r.assunto
        try:
            email_recusa(c, r)
        except Exception as e:
            aviso_r2("aviso ao corretor não saiu", f"Pedido {envio_id}: {r.texto}\nErro: {e}")
        aviso_actions("Pedido recusado", f"{envio_id}: {r.assunto}")
    except Exception as e:
        detalhe = traceback.format_exc()[-1500:]
        log(detalhe)
        if publicado:
            reg["status"] = "publicado, e-mail não saiu"
        else:
            reg["status"] = "erro" if (teste or reg["tentativas"] >= 2) else "tentar de novo"
        if reg["status"] != "tentar de novo":
            aviso_r2(f"pedido {envio_id} com problema",
                     f"O pedido {envio_id} (link: {c.get('link')}) não foi concluído.\nSituação: {reg['status']}\n"
                     f"Motivo: {e}\n\nO corretor ainda não recebeu o e-mail. Detalhe técnico:\n{detalhe}")
        aviso_actions("Erro", f"{envio_id}: {e}")
    if reg["status"] not in ("enviado", "enviado (teste)"):
        reg.pop("corretor", None) if not reg.get("slug") else None
        salvar_pedidos(pedidos)
        try:
            publicar("", f"Pedido {reg['id']}: {reg['status']}")
        except Exception as e:
            log("registro do pedido não foi publicado:", e)


def vigiar(minutos):
    """Plantão: verifica os pedidos a cada minuto até as 22h de Brasília (ou o limite em minutos)."""
    inicio = time.time(); falhas = 0
    while time.time() - inicio < minutos * 60:
        hora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).hour
        if not 7 <= hora < 22:
            aviso_actions("Plantão", "fora do horário (7h às 22h)"); return
        try:
            subprocess.run(["git", "pull", "-q", "--rebase"], cwd=RAIZ)
            pedidos = carregar_pedidos()
            for e in novos(envios_jotform(), pedidos):
                processar(e["id"], respostas(e), pedidos)
            falhas = 0
        except Exception as e:
            falhas += 1
            log("verificação falhou:", e)
            if falhas == 3:
                aviso_actions("Jotform", f"não consegui ler os pedidos: {e}")
                aviso_r2("não consigo ler os pedidos do Jotform", f"Três tentativas seguidas falharam.\nMotivo: {e}")
        time.sleep(60)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--teste"] and args[1].strip().lower() == "email":
        senha = re.sub(r"\s", "", os.environ.get("GMAIL_APP_PASSWORD", ""))
        aviso_actions("Senha de app", f"{len(senha)} caracteres; formato de senha de app: {bool(re.fullmatch(r'[a-z]{16}', senha))}; "
                      f"só ASCII: {senha.isascii()}")
        import ssl, socket
        passos = []
        try:
            c = ssl.create_default_context().wrap_socket(socket.create_connection(("smtp.gmail.com", 465), 20), server_hostname="smtp.gmail.com")
            f = c.makefile("rb")
            def linha(cmd=None):
                if cmd: c.sendall(cmd + b"\r\n")
                out = []
                while True:
                    l = f.readline().decode(errors="replace").strip(); out.append(l)
                    if len(l) < 4 or l[3] != "-": break
                return " / ".join(out)[:300]
            passos.append("banner: " + linha())
            passos.append("ehlo: " + linha(b"EHLO portal-r2.local"))
            usuario = base64.b64encode(f"\0{R2_EMAIL}\0{senha}".encode()).decode().encode()
            r = linha(b"AUTH PLAIN " + usuario)
            passos.append("auth: " + r[:3] + (" (aceito)" if r.startswith("235") else " " + r[4:120]))
        except Exception as e:
            passos.append(f"falhou: {type(e).__name__} {e}")
        aviso_actions("SMTP passo a passo", " | ".join(passos))
        try:
            env = envios_jotform()
            aviso_actions("Jotform", f"chave aceita; {len(env)} envios lidos; novos: {len(novos(env, carregar_pedidos()))}")
        except Exception as e:
            aviso_actions("Jotform", f"falhou: {e}")
        try:
            enviar_email(R2_EMAIL, "Teste do robô do portal", "<p>E-mail de teste do robô do Portal R2 Imóveis.</p>", copia_r2=False)
            aviso_actions("E-mail", "enviado")
        except Exception as e:
            aviso_actions("E-mail", str(e))
        return
    if args[:1] == ["--ensaio"]:
        # sem chaves: confere só a leitura do anúncio e das fotos no site da R2
        url = validar_link(args[1]); im = ler_anuncio(url); a = resumo_anuncio(im)
        fotos = baixar_fotos(im, url, pathlib.Path("/tmp/fotos/ensaio"))
        from PIL import Image
        tam = Image.open(f"/tmp/fotos/ensaio/{fotos[0]}.jpg").size
        aviso_actions("Ensaio: anúncio", f"{a.get('titulo')} · R$ {a.get('preco_venda') or a.get('preco_locacao')} · "
                      f"{a.get('quartos')} quartos · {a.get('area_util_m2')} m²")
        aviso_actions("Ensaio: fotos", f"{len(fotos)} fotos baixadas, {tam[0]}x{tam[1]}")
        faltam = [k for k in ("ANTHROPIC_API_KEY", "JOTFORM_API_KEY", "GMAIL_APP_PASSWORD") if not os.environ.get(k)]
        aviso_actions("Chaves", "faltam: " + ", ".join(faltam) if faltam else "as 3 chaves estão cadastradas")
        return
    if args[:1] == ["--teste"]:
        c = {"nome": "Rodrigo Robert", "creci": "CRECI-DF 21.688", "whats": "61983450900",
             "email": R2_EMAIL, "link": args[1], "obs": ""}
        processar("teste", c, carregar_pedidos(), teste=True)
        return
    if args[:1] == ["--vigiar"]:
        vigiar(float(args[1]) if len(args) > 1 else 330)
        return
    pedidos = carregar_pedidos()
    if not os.environ.get("JOTFORM_API_KEY"):
        aviso_actions("Robô parado", "falta o segredo JOTFORM_API_KEY no GitHub")
        with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
            f.write("tem=0\n")
        return
    try:
        lista = novos(envios_jotform(), pedidos)
    except Exception as e:
        aviso_actions("Jotform", f"não consegui ler os pedidos: {e}")
        if args[:1] == ["--verificar"]:
            with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
                f.write("tem=0\n")
        sys.exit(1)
    if args[:1] == ["--verificar"]:
        aviso_actions("Pedidos novos", str(len(lista)))
        with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
            f.write(f"tem={1 if lista else 0}\n")
        return
    for e in lista:
        processar(e["id"], respostas(e), pedidos)


if __name__ == "__main__":
    main()
