/* Portal R2 · páginas de kit e de revista.
   - Kit: escolha de estilo (1 Clássico, 2 Claro, 3 Moderno), quando o kit tem os três.
   - Kit no celular: "Salvar / postar" abre a tela de compartilhar do aparelho (Fotos, Instagram,
     WhatsApp, Facebook, TikTok) e já copia a legenda. No computador, continua baixando.
   - Revista: botão redondo de compartilhar o link. */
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

  /* ---------- kit: estilo escolhido ---------- */
  var estilo = 1, botoes = [], cache = {};
  var base = function (u) { return u.replace(/arquivos\/e[23]\//, 'arquivos/'); };
  var doEstilo = function (u) { u = base(u); return estilo === 1 ? u : u.replace('arquivos/', 'arquivos/e' + estilo + '/'); };
  function pegar(url) {
    if (!cache[url]) cache[url] = fetch(url).then(function (r) { return r.blob(); }).then(function (b) {
      var nome = url.split('/').pop();
      return new File([b], nome, { type: b.type || (nome.endsWith('.mp4') ? 'video/mp4' : 'image/jpeg') });
    });
    return cache[url];
  }
  function prepararTudo() { if (temArquivo) botoes.forEach(function (b) { b._urls().forEach(pegar); }); }

  function aplicarEstilo(n) {
    estilo = n;
    document.querySelectorAll('[src*="arquivos/"],[poster*="arquivos/"],a[href*="arquivos/"]').forEach(function (el) {
      ['src', 'poster', 'href'].forEach(function (at) {
        var v = el.getAttribute(at); if (v && v.indexOf('arquivos/') >= 0) el.setAttribute(at, doEstilo(v));
      });
    });
    var v = document.querySelector('#reels video'); if (v) v.load();
    document.querySelectorAll('.estilos button').forEach(function (b) { b.setAttribute('aria-pressed', String(+b.dataset.e === n)); });
    try { localStorage.setItem('r2-kit-estilo', String(n)); } catch (e) {}
    prepararTudo();
  }

  /* ---------- kit no celular: Salvar / postar ---------- */
  function legenda(id) { var el = document.getElementById(id); return el ? el.textContent : ''; }
  // arquivos do estilo atual + legenda copiada antes (o Instagram não recebe texto junto com a foto)
  function botao(rotulo, urlsBase, idLegenda) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'btn dl'; b.textContent = rotulo;
    b._urls = function () { return urlsBase.map(doEstilo); };
    b.addEventListener('click', function () {
      if (idLegenda && navigator.clipboard) navigator.clipboard.writeText(legenda(idLegenda)).catch(function () {});
      Promise.all(b._urls().map(pegar)).then(function (files) {
        if (!navigator.canShare({ files: files })) throw new Error('sem suporte');
        return navigator.share({ files: files });
      }).then(function () {
        if (idLegenda) aviso('Legenda copiada: é só colar na publicação.');
      }).catch(function (e) {
        if (e && e.name === 'AbortError') return;
        aviso('Não deu para abrir. Toque e segure a imagem para salvar.');
      });
    });
    botoes.push(b);
    return b;
  }
  if (temArquivo) {
    var imgs = Array.prototype.map.call(document.querySelectorAll('#car img'), function (i) { return base(i.getAttribute('src')); });
    var bc = document.querySelector('#carrossel .btns');
    if (bc && imgs.length) bc.insertBefore(botao('Salvar / postar carrossel (' + imgs.length + ' fotos)', imgs, 'l-ig'), bc.firstChild);
    document.querySelectorAll('a.btn.dl[download]').forEach(function (a) {
      var href = a.getAttribute('href');
      if (/\.zip$/.test(href)) { if (toque) a.style.display = 'none'; return; }   // .zip não abre no celular
      var leg = /reels/.test(href) ? 'l-tt' : (/post-/.test(href) ? 'l-ig' : null);
      a.replaceWith(botao(a.textContent.replace(/^Baixar/, 'Salvar / postar'), [base(href)], leg));
    });
    document.querySelectorAll('.row.st').forEach(function (r) {   // stories: as 2 telas de uma opção juntas
      var u = Array.prototype.map.call(r.querySelectorAll('img'), function (i) { return base(i.getAttribute('src')); });
      var bx = r.nextElementSibling;
      if (bx && u.length) bx.insertBefore(botao('Salvar / postar opção ' + r.dataset.op + ' (' + u.length + ' telas)', u, null), bx.firstChild);
    });
    var zipNav = document.querySelector('nav.tabs a[href$=".zip"]');
    if (zipNav && toque) zipNav.style.display = 'none';
    var hint = document.querySelector('#carrossel .hint');
    if (hint) hint.insertAdjacentHTML('beforeend', ' <b>No celular:</b> toque em "Salvar / postar" e escolha Salvar imagens, Instagram ou WhatsApp. A legenda já vai copiada.');
  }

  /* ---------- computador: "Baixar tudo" monta o .zip do estilo escolhido na hora ---------- */
  function lista() {
    var u = Array.prototype.map.call(document.querySelectorAll('#car img'), function (i) { return i.getAttribute('src'); });
    document.querySelectorAll('[src*="arquivos/"],[href*="arquivos/"]').forEach(function (el) {
      var v = el.getAttribute('src') || el.getAttribute('href'); if (v && u.indexOf(v) < 0) u.push(v);
    });
    return u.filter(function (x) { return /\.(jpg|mp4)$/.test(x); });
  }
  function baixarTudo(ev) {
    ev.preventDefault();
    aviso('Preparando o arquivo…');
    var carregar = window.JSZip ? Promise.resolve() : new Promise(function (ok, erro) {
      var s = document.createElement('script'); s.src = 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js';
      s.onload = ok; s.onerror = erro; document.head.appendChild(s);
    });
    carregar.then(function () {
      var z = new JSZip();
      return Promise.all(lista().map(function (u) {
        return fetch(u).then(function (r) { return r.blob(); }).then(function (b) { z.file(u.split('/').pop(), b); });
      })).then(function () { return z.generateAsync({ type: 'blob' }); });
    }).then(function (blob) {
      var a = document.createElement('a'); a.href = URL.createObjectURL(blob);
      a.download = 'kit-' + location.pathname.split('/').filter(Boolean).pop() + '-estilo-' + estilo + '.zip';
      document.body.appendChild(a); a.click(); a.remove();
    }).catch(function () { aviso('Não deu para montar o arquivo. Baixe as imagens uma a uma.'); });
  }
  document.querySelectorAll('a[href$=".zip"]').forEach(function (a) {
    if (toque) { a.style.display = 'none'; return; }
    a.removeAttribute('download'); a.addEventListener('click', baixarTudo);
  });

  /* ---------- seletor de estilo (kits com 3 estilos) ---------- */
  if (document.body.dataset.estilos === '3') {
    var css = document.createElement('style');
    css.textContent = '.estilos{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;padding:14px 20px 4px}' +
      '.estilos span{width:100%;text-align:center;font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#9a7a2e;font-weight:600}' +
      '.estilos button{font:600 14px Montserrat,system-ui,sans-serif;padding:10px 16px;border-radius:22px;border:1px solid #0e2340;background:#fff;color:#0e2340;cursor:pointer;display:flex;gap:8px;align-items:center}' +
      '.estilos button i{width:14px;height:14px;border-radius:50%;display:inline-block}' +
      '.estilos button[aria-pressed=true]{background:#0e2340;color:#fff}';
    document.head.appendChild(css);
    var box = document.createElement('div'); box.className = 'estilos';
    box.innerHTML = '<span>Escolha o estilo das artes</span>' +
      '<button type="button" data-e="1"><i style="background:linear-gradient(135deg,#0e2340 50%,#c9a24a 50%)"></i>1 · Clássico</button>' +
      '<button type="button" data-e="2"><i style="background:linear-gradient(135deg,#0b1a33 50%,#e9e2d3 50%);border:1px solid #0e2340"></i>2 · Elegante</button>' +
      '<button type="button" data-e="3"><i style="background:linear-gradient(135deg,#0b1a33 50%,#fff 50%);border:1px solid #0e2340"></i>3 · Moderno</button>';
    box.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) aplicarEstilo(+b.dataset.e); });
    var nav = document.querySelector('nav.tabs');
    if (nav) nav.insertAdjacentElement('afterend', box); else document.querySelector('main').prepend(box);
    var salvo = 1; try { salvo = +(new URLSearchParams(location.search).get('estilo') || localStorage.getItem('r2-kit-estilo') || 1); } catch (e) {}
    aplicarEstilo([1, 2, 3].indexOf(salvo) >= 0 ? salvo : 1);
  } else {
    prepararTudo();
  }
})();
