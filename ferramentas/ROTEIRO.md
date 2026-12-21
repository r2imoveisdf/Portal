# Roteiro: revista + kit de redes sociais (Portal R2 Imóveis)

> **Desde 21/12/2026 os pedidos são atendidos pelo robô `ferramentas/robo.py`** (GitHub Actions, workflow
> "Pedidos do portal", a cada 5 min das 7h às 22h). Só são aceitos links do site da R2 (r2imoveisdf.com.br);
> link do WImóveis recebe um e-mail pedindo o link do site. Este roteiro manual vale só como plano B.

Entrada: pedidos do formulário Jotform **263536380614054** ("Pedir revista do imóvel").
Saída: revista em `revista/<slug>/`, kit em `kit/<slug>/`, publicados em https://portal.r2imoveisdf.com.br, e e-mail ao corretor.

## Regras fixas (nunca quebrar)
1. **Só anúncios da R2 Imóveis ou da Atalaia.** Aceitar link do site `r2imoveisdf.com.br` ou do **WImóveis** em que o anunciante seja **R2 Imóveis** (CRECI 28126) ou **Atalaia** (Atalaia Assessoria Imobiliária, antiga imobiliária do Robert, CRECI 17.841). Qualquer outro link: não gerar; enviar ao corretor o aviso educado (modelo abaixo). Os materiais saem sempre com a marca e os dados da **R2 Imóveis**, mesmo quando o anúncio é da Atalaia.
2. **Só dados que o anúncio informa.** O que o anúncio não traz, fica de fora (sem "a confirmar"). Se o anúncio tiver valores divergentes (ex.: condomínio no campo e outro na descrição), usar os **campos estruturados do portal**.
3. **Nunca publicar andar, número da unidade ou bloco**, mesmo que o anúncio traga.
4. **Corretor em destaque = quem pediu** (nome, CRECI e WhatsApp do formulário). **Captador no rodapé = Rodrigo Robert, CRECI-DF 21.688 · (61) 98345-0900** (todo anúncio em nome da R2 ou da Atalaia é captação dele).
5. **Fotos:** até 24, na ordem do anúncio, com marca d'água R2 (o script aplica). Fotos com marca ou nome da Atalaia são permitidas (era a imobiliária do Robert); nesse caso, coloque `"marca_y": 0.82` no JSON para a marca d'água da R2 não ficar em cima da marca da Atalaia (exemplo: `exemplos/casa-park-way.json`). Nada de foto de outras imobiliárias.
6. Não inventar características. Destaques e legendas só com o que está no anúncio ou nas fotos.
7. Nunca enviar e-mail para ninguém além do corretor que pediu (com cópia para rodrigorobert.r2imoveis@gmail.com). Nunca enviar duas vezes o mesmo pedido.

## Passo a passo
1. **Pedidos pendentes:** listar envios do formulário 263536380614054. Pendente = o `id` do envio não está em `ferramentas/pedidos.json`.
2. **Validar o link** (regra 1). Ler o anúncio com WebFetch: título, preço, finalidade (venda/locação), área, quartos, suítes, banheiros, vagas, condomínio, IPTU, idade, pets, descrição, itens do condomínio, anunciante.
3. **Fotos (WImóveis):** o caminho das fotos segue o código do anúncio. Ex.: anúncio `...-3054148704.html` → `https://imgbr.imovelwebcdn.com/avisos/resize/2/30/54/14/87/04/1200x1200/<ID>.jpg` (prefixo `2/` + código em pares). O WebFetch do anúncio devolve alguns `<ID>`; as fotos do anúncio ficam num bloco de IDs consecutivos (ex.: 7708147800 a 7708147823). Começando do menor ID encontrado, testar IDs vizinhos para baixo e para cima até dar 404, juntando até 24.
   - O servidor do workspace **não** acessa esse CDN. Capturar cada foto pelo **navegador na nuvem** (`mcp__remote-browser__*`): `browser_batch` com pares `browser_navigate` (URL da foto) + `browser_take_screenshot` (`save: true`, `type: "jpeg"`), **no máximo 7 pares por chamada** (acima disso a chamada para no meio; continue de onde parou). **Não** coloque `browser_resize` dentro do lote: ele interrompe o lote (a janela padrão já é 1200×800). Cada captura salva aparece em `/tmp/claude-tool-results/<pasta>/mcp-remote-browser-blob-*.jpg`; o resultado mostra o caminho exato ("Image source") de cada uma, use esses caminhos na ordem.
   - Ao ver cada foto, anotar o ambiente (sala, varanda, cozinha, suíte, banheiro, serviço, fachada, lazer) para as legendas e a ordem.
   - Rodar `python3 ferramentas/preparar_fotos.py /tmp/fotos/<slug> <capturas na ordem>` → gera `f00.jpg`…
   - Se o navegador na nuvem não estiver disponível ou as fotos não puderem ser capturadas: **não gerar**; enviar e-mail de aviso para rodrigorobert.r2imoveis@gmail.com explicando o pedido pendente.
4. **Slug:** se já existe revista do **mesmo imóvel para o mesmo corretor**, gere de novo na mesma pasta (atualiza). **Slug:** nome do edifício/condomínio sem acentos, minúsculo, com hífens (ex.: `quattro-mirante`). Se já existir pasta com esse slug de **outro** imóvel, acrescentar a quadra (ex.: `quattro-mirante-qd204`). Mesmo imóvel pedido por outro corretor: acrescentar o primeiro nome do corretor (ex.: `quattro-mirante-ana`), para cada corretor ter a revista com o próprio contato.
5. **Dados:** criar `/tmp/<slug>.json` no formato de `ferramentas/exemplos/quattro-mirante.json` (mesmas chaves). Pontos de atenção:
   - `corretor.whats` só dígitos com DDD (11 dígitos). `captador` sempre "Rodrigo Robert, CRECI-DF 21.688 · (61) 98345-0900".
   - `ficha`: só itens que o anúncio informa. Nunca andar/unidade/bloco.
   - `social` e `intima`: distribuir as fotos pelos ambientes; legendas curtas e fiéis ao que aparece. Seção sem fotos pode ficar com lista vazia (some da revista).
   - `condominio`: itens de lazer do anúncio; `foto` = fachada/aérea/lazer, se houver.
   - `kit.slides` (4 cards), `kit.reels` (6 quadros), `kit.destaques` (4 linhas) e `kit.legendas` (instagram, tiktok, whatsapp). A legenda de WhatsApp termina com o link da revista `https://portal.r2imoveisdf.com.br/revista/<slug>/` e o nome/CRECI/WhatsApp do corretor que pediu. Todas trazem "R2 Imóveis · CRECI 28126" e "@r2i.moveis · www.r2imoveisdf.com.br" (Instagram e site da R2).
   - Locação: `"finalidade": "Locação"` e `preco` = aluguel mensal.
6. **Gerar:**
   - `python3 ferramentas/gerar_revista.py /tmp/<slug>.json /tmp/fotos/<slug> revista/<slug> "/tmp/Revista R2 - <Nome>.pdf"`
   - `python3 ferramentas/gerar_kit.py /tmp/<slug>.json /tmp/fotos/<slug> kit/<slug>`
   - Dependências: `pip install pillow playwright --break-system-packages` se faltar; Chrome em `/usr/bin/google-chrome`; `ffmpeg`.
7. **Conferir** (obrigatório antes de publicar): abrir as capturas de 2 cards, 1 story e as 5 páginas da revista (screenshot 390×844 com Playwright). Conferir preço, nome do corretor, ausência de andar/unidade e marca d'água.
8. **Publicar:** registrar em `ferramentas/pedidos.json` `{ "id": <id do envio>, "slug": ..., "data": ..., "status": "enviado" }` (sem nome/e-mail de ninguém), `git add`, `git commit`, `git push`. Aguardar ~2 min e confirmar que `https://portal.r2imoveisdf.com.br/revista/<slug>/` abre.
9. **E-mail ao corretor** (Gmail `send_message`, `htmlBody`), para o e-mail do formulário, **cc rodrigorobert.r2imoveis@gmail.com**, assunto `Revista e kit prontos · <Nome do imóvel>`, com: link da revista, link do kit, aviso "envie o link da revista ao cliente pelo WhatsApp", e o PDF da revista anexado (anexo por referência `sha256:<hash>:<caminho>`). Assinatura: "Portal R2 Imóveis". Incluir no fim o **link pessoal do corretor**, que salva os dados dele no aparelho e faz os próximos pedidos abrirem preenchidos: `https://portal.r2imoveisdf.com.br/?nome=<nome>&creci=<creci>&whats=<só dígitos>&email=<email>` (valores com encodeURIComponent), com o texto "Salve este link: abrindo o portal por ele, seus dados já vão preenchidos nos próximos pedidos (avaliação e revista)." Se algo da conferência falhar ou o e-mail do formulário for inválido: em vez de enviar, enviar e-mail de aviso para rodrigorobert.r2imoveis@gmail.com descrevendo o problema.

## Leitura do envio no Jotform
Use `mcp__Jotform__fetch` com o id do envio; as respostas vêm em `metadata.answers` (JSON). Campos: "Nome completo do corretor" (`nomeCompleto`), "CRECI do corretor", "WhatsApp do corretor" (`prettyFormat`), "E-mail do corretor", "Link do anúncio", "Observações para a revista". Se faltar nome, e-mail ou link, não gerar: e-mail de aviso para rodrigorobert.r2imoveis@gmail.com explicando.

## Campos dos formulários (para links pré-preenchidos)
- Revista (263536380614054): `nomeCompleto`, `textbox` (CRECI), `phone` (só dígitos), `email`.
- Avaliação (263513003722041): `nomeDo`, `email2`, `phone`.

## Modelo do aviso (link que não é da R2)
Assunto: `Pedido de revista · link não aceito`
"Olá, <nome>! Recebemos seu pedido de revista, mas o link enviado não é de um anúncio da R2 Imóveis nem da Atalaia. A revista e o kit só são gerados a partir de anúncios da R2 Imóveis ou da Atalaia: no site r2imoveisdf.com.br ou no WImóveis (anunciante R2 Imóveis ou Atalaia). Para imóveis do DF Imóveis, use o link do site da R2. É só enviar um novo pedido em portal.r2imoveisdf.com.br. Equipe R2 Imóveis"
