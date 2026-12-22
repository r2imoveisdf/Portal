/* Portal R2 · botões "Salvar / postar" no celular.
   No celular (Android e iPhone), abre a tela de compartilhar do aparelho com as imagens ou o vídeo:
   dá para salvar em Fotos/Galeria ou mandar direto para Instagram, WhatsApp, Facebook, TikTok.
   No computador, os botões continuam baixando os arquivos. Serve para todas as páginas de kit e de revista. */
(function () {
  var temArquivo = false;
  try {
    temArquivo = !!(navigator.canShare && navigator.canShare({ files: [new File([''], 'x.jpg', { type: 'image/jpeg' })] }));
  } catch (e) {}
  var toque = matchMedia('(pointer:coarse)').matches;

  function aviso(t) {
    var el = document.getElementById('toast');
    if (!el) { el = document.createElement('div'); el.id = 'toast'; document.body.appendChild(el); }
    el.textContent = t; el.classList.add('on');
    clearTimeout(el._t); el._t = setTimeout(function () { el.classList.remove('on'); }, 2600);
  }

  /* ---------- revista: botão Compartilhar ---------- */
  if (!document.getElementById('car')) {
    if (!navigator.share) return;
    var bt = document.createElement('button');
    bt.type = 'button'; bt.title = 'Compartilhar';
    bt.setAttribute('aria-label', 'Compartilhar a revista');
    bt.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#c9a24a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="M7 8l5-5 5 5"/><path d="M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>';
    bt.style.cssText = 'position:fixed;right:22px;bottom:150px;z-index:60;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;' +
      'background:#0e2340;border:1px solid #c9a24a;box-shadow:0 6px 18px rgba(0,0,0,.35);cursor:pointer;padding:0';
    bt.onclick = function () { navigator.share({ title: document.title, url: location.href.split('#')[0] }).catch(function () {}); };
    document.body.appendChild(bt);
    return;
  }

  /* ---------- kit ---------- */
  if (!temArquivo) return;           // computador ou navegador sem suporte: mantém os downloads
  var cache = {};
  function pegar(url) {
    if (!cache[url]) cache[url] = fetch(url).then(function (r) { return r.blob(); }).then(function (b) {
      var nome = url.split('/').pop();
      return new File([b], nome, { type: b.type || (nome.endsWith('.mp4') ? 'video/mp4' : 'image/jpeg') });
    });
    return cache[url];
  }
  function legenda(id) { var el = document.getElementById(id); return el ? el.textContent : ''; }

  // botão: arquivos + legenda copiada antes (o Instagram não recebe texto junto com a foto)
  function botao(rotulo, urls, idLegenda) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'btn dl'; b.textContent = rotulo;
    b.addEventListener('click', function () {
      if (idLegenda && navigator.clipboard) navigator.clipboard.writeText(legenda(idLegenda)).catch(function () {});
      Promise.all(urls.map(pegar)).then(function (files) {
        if (!navigator.canShare({ files: files })) throw new Error('sem suporte');
        return navigator.share({ files: files });
      }).then(function () {
        if (idLegenda) aviso('Legenda copiada: é só colar na publicação.');
      }).catch(function (e) {
        if (e && e.name === 'AbortError') return;
        aviso('Não deu para abrir. Toque e segure a imagem para salvar.');
      });
    });
    urls.forEach(pegar);             // já deixa os arquivos prontos para o toque ser instantâneo
    return b;
  }

  // carrossel
  var imgs = Array.prototype.map.call(document.querySelectorAll('#car img'), function (i) { return i.getAttribute('src'); });
  var bc = document.querySelector('#carrossel .btns');
  if (bc && imgs.length) {
    bc.insertBefore(botao('Salvar / postar carrossel (' + imgs.length + ' fotos)', imgs, 'l-ig'), bc.firstChild);
  }
  // post, stories, vídeo: troca o "Baixar" por "Salvar / postar"
  document.querySelectorAll('a.btn.dl[download]').forEach(function (a) {
    var href = a.getAttribute('href');
    if (/\.zip$/.test(href)) { if (toque) a.style.display = 'none'; return; }   // .zip não abre no celular
    var leg = /reels/.test(href) ? 'l-tt' : (/post-/.test(href) ? 'l-ig' : null);
    var rot = a.textContent.replace(/^Baixar/, 'Salvar / postar');
    a.replaceWith(botao(rot, [href], leg));
  });
  var zipNav = document.querySelector('nav.tabs a[href$=".zip"]');
  if (zipNav && toque) zipNav.style.display = 'none';

  // dica no topo do carrossel
  var hint = document.querySelector('#carrossel .hint');
  if (hint) hint.insertAdjacentHTML('beforeend', ' <b>No celular:</b> toque em "Salvar / postar" e escolha Salvar imagens, Instagram ou WhatsApp. A legenda já vai copiada.');
})();
