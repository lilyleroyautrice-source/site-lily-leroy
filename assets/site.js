(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ---- Onglets de la page Livres ---- */
  var tabs = $$('.onglet');
  function choisir(id, focus) {
    tabs.forEach(function (b) {
      var on = b.getAttribute('data-tab') === id;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.tabIndex = on ? 0 : -1;
      $('.cta', b).textContent = on ? b.getAttribute('data-on') : b.getAttribute('data-off');
      var p = document.getElementById('panneau-' + b.getAttribute('data-tab'));
      if (p) p.hidden = !on;
      if (on && focus) b.focus();
    });
  }
  if (tabs.length) {
    tabs.forEach(function (b, i) {
      b.addEventListener('click', function () {
        var id = b.getAttribute('data-tab');
        choisir(id);
        try { history.replaceState(null, '', '#' + id); } catch (e) {}
      });
      b.addEventListener('keydown', function (ev) {
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') {
          var n = tabs[(i + (ev.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
          choisir(n.getAttribute('data-tab'), true);
        }
      });
    });
    var h = (location.hash || '').replace('#', '');
    choisir(h === 'sagas' ? 'sagas' : 'dimanche');
    window.addEventListener('hashchange', function () {
      var h2 = (location.hash || '').replace('#', '');
      if (h2 === 'sagas' || h2 === 'dimanche') choisir(h2);
    });
  }

  /* ---- Filtre « Ce soir, j'ai envie… » ---- */
  var envies = $$('.envie');
  envies.forEach(function (b) {
    b.addEventListener('click', function () {
      envies.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      var g = b.getAttribute('data-genres');
      var list = g ? g.split('|') : null, vus = 0;
      $$('#panneau-dimanche .genre').forEach(function (bloc) {
        var ok = !list || list.indexOf(bloc.getAttribute('data-genre')) >= 0;
        bloc.hidden = !ok; if (ok) vus++;
      });
      var a = $('#panneau-dimanche .aucune'); if (a) a.hidden = vus > 0;
    });
  });

  /* ---- Mémoire du navigateur (facultative) ---- */
  function memo(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; }
  }

  /* ---- Fenêtre « Romance du dimanche » sur l'accueil ---- */
  var pop = $('.popup-rdd');
  if (pop && typeof pop.showModal === 'function') {
    // une fois par onglet : chaque nouvel onglet ou nouvelle fenêtre la remontre
    var session = function (v) { try { if (v === undefined) return sessionStorage.getItem('rdd-popup'); sessionStorage.setItem('rdd-popup', v); } catch (e) { return null; } };
    var deja = !!session();
    if (/[?&]popup=1/.test(location.search)) deja = false; // pour tester
    var ouvert = false;
    var ouvrir = function () {
      if (ouvert || deja) return;
      if (document.querySelector('dialog[open]')) return;
      ouvert = true; session('1');
      pop.showModal(); pop.focus();
      pop.dispatchEvent(new Event('ouvert'));
    };
    var fermer = function () { pop.close(); };
    $('.fermer', pop).addEventListener('click', fermer);
    pop.addEventListener('click', function (ev) { if (ev.target === pop) fermer(); });
    if (!deja) {
      setTimeout(ouvrir, 6000);
      var auDefil = function () {
        var h = document.documentElement;
        if ((h.scrollTop + innerHeight) / h.scrollHeight > 0.4) { removeEventListener('scroll', auDefil); ouvrir(); }
      };
      addEventListener('scroll', auDefil, { passive: true });
    }
  }
  /* ---- Bandeau qui roule (accueil) ---- */
  var bandeau = $('.bandeau-rdd');
  if (bandeau) {
    var cellules = $$('.br-cellule', bandeau);
    var calibrer = function () {
      cellules.forEach(function (c) { c.style.setProperty('--d', (c.offsetHeight / 2) + 'px'); });
    };
    calibrer(); addEventListener('resize', calibrer);
    var boite = bandeau.closest('dialog');
    var calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
    var faces = function (c) { return $$('template', c).map(function (t) { return t.innerHTML; }); };
    var centre = $('.br-centre', bandeau), gauche = $('.br-gauche', bandeau), droite = $('.br-droite', bandeau);
    var fc = faces(centre), fg = faces(gauche), fd = faces(droite);
    var ic = 0, ip = 0, pause = false;
    var rouler = function (c, html) {
      var pr = $('.br-prisme', c), av = $('.br-avant', c), de = $('.br-dessous', c);
      if (calme) { av.innerHTML = html; return; }
      de.innerHTML = html;
      pr.classList.add('roule');
      var fini = function () {
        pr.removeEventListener('transitionend', fini);
        av.innerHTML = html; pr.classList.remove('roule'); de.innerHTML = '';
      };
      pr.addEventListener('transitionend', fini);
    };
    var tour = function () {
      if (!pause && !document.hidden && (!boite || boite.open)) {
        ic = (ic + 1) % fc.length; ip = (ip + 1) % fg.length;
        rouler(centre, fc[ic]);
        setTimeout(function () { rouler(gauche, fg[ip]); rouler(droite, fd[ip]); }, 1300);
      }
      setTimeout(tour, 5900);
    };
    if (boite) {
      boite.addEventListener('ouvert', function () { calibrer(); setTimeout(tour, 5000); });
    } else {
      bandeau.addEventListener('mouseenter', function () { pause = true; });
      bandeau.addEventListener('mouseleave', function () { pause = false; });
      setTimeout(tour, 5000);
    }
  }

  /* ---- Club du Dimanche ---- */
  $$('.form-club').forEach(function (f) {
    f.addEventListener('submit', function (ev) {
      var msg = $('.msg', f), box = $('input[type=checkbox]', f);
      if (box && !box.checked) { ev.preventDefault(); msg.textContent = f.getAttribute('data-coche'); return; }
      ev.preventDefault();
      if (f.getAttribute('data-actif') !== '1') { msg.textContent = f.getAttribute('data-msg'); return; }
      var btn = $('button', f), fd = new FormData(f);
      fd.delete('consentement');
      btn.disabled = true;
      var ok = function () {
        msg.textContent = f.getAttribute('data-merci');
        $$('input[type=email],input[type=text],button', f).forEach(function (x) { x.hidden = true; });
        box.closest('label').hidden = true;
        memo('club-inscrite', Date.now());
        window.lilySuivre && window.lilySuivre('Inscription Accès privé', { page: location.pathname });
      };
      fetch(f.action, { method: 'POST', body: fd, headers: { 'Accept': 'application/json' } })
        .then(function (r) { return r.json(); })
        .then(function (j) { if (j && j.success === false) throw new Error('refus'); ok(); })
        .catch(function () {
          // repli si le navigateur bloque la lecture de la réponse
          fetch(f.action, { method: 'POST', body: fd, mode: 'no-cors' }).then(ok).catch(function () {
            btn.disabled = false; msg.textContent = f.getAttribute('data-erreur');
          });
        });
    });
  });

  /* ---- Recherche ---- */
  var zone = $('#resultats');
  if (zone) {
    var input = $('#q'), compte = $('#rech-compte'), data = null;
    var norm = function (s) { return (s || '').toString().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, ' '); };
    var esc = function (s) { return (s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var base = zone.getAttribute('data-base'), racine = zone.getAttribute('data-racine');
    function rendre() {
      var q = norm(input.value).trim();
      if (!data) return;
      if (!q) { zone.innerHTML = ''; compte.textContent = ''; return; }
      var mots = q.split(/\s+/);
      var res = data.filter(function (it) {
        var hay = norm([it.t, it.st, it.s, it.g.join(' '), it.tr.join(' '), it.h, it.k].join(' '));
        return mots.every(function (m) { return hay.indexOf(m) >= 0; });
      });
      compte.textContent = res.length ? res.length + ' ' + zone.getAttribute('data-n') : zone.getAttribute('data-vide');
      zone.innerHTML = res.map(function (it) {
        var img = it.c ? '<img src="' + racine + it.c.replace(/^assets\//, '') + '" alt="" loading="lazy" width="600" height="960">'
                       : '<span class="vide"><b>' + esc(it.t) + '</b><small>LILY LEROY</small></span>';
        return '<a class="couv" style="--c:' + it.col + '" href="' + base + it.sl + '.html"><span class="cadre">' + img +
          '</span><span class="leg"><strong>' + esc(it.t) + '</strong>' + esc(it.s) + '</span></a>';
      }).join('');
    }
    fetch(zone.getAttribute('data-index')).then(function (r) { return r.json(); }).then(function (d) {
      data = d;
      var q = new URLSearchParams(location.search).get('q');
      if (q) input.value = q;
      rendre();
    });
    input.addEventListener('input', rendre);
    var tq; input.addEventListener('input', function () { clearTimeout(tq); tq = setTimeout(function () { var v = input.value.trim(); if (v.length > 2) window.lilySuivre && window.lilySuivre('Recherche', { q: v.toLowerCase() }); }, 1500); });
    $('#form-recherche').addEventListener('submit', function (ev) { ev.preventDefault(); rendre(); });
    $$('.suggestions button').forEach(function (b) {
      b.addEventListener('click', function () { input.value = b.textContent; rendre(); input.focus(); });
    });
  }
})();

/* Carte « Où partir ce soir ? » */
(function () {
  document.querySelectorAll('[data-carte]').forEach(function (root) {
    var svg = root.querySelector('.carte-svg'), g = root.querySelector('.carte-pts'), pop = root.querySelector('.carte-pop');
    var items = JSON.parse(root.querySelector('.carte-data').textContent);
    var NS = 'http://www.w3.org/2000/svg', vb = [0, 0, 1000, 500];
    function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
    function echelle() { return svg.getBoundingClientRect().width / vb[2]; }
    function dessiner() {
      fermer(); g.innerHTML = '';
      var k = echelle(), seuil = 16 / k, grp = [];
      items.forEach(function (it) {
        var c = grp.find(function (q) { return Math.hypot(q.x - it.x, q.y - it.y) < seuil; });
        if (c) { c.its.push(it); } else { grp.push({ x: it.x, y: it.y, its: [it] }); }
      });
      var r = 5.5 / k;
      grp.forEach(function (q) {
        var a = document.createElementNS(NS, 'g');
        a.setAttribute('class', 'carte-pt'); a.setAttribute('tabindex', '0'); a.setAttribute('role', 'button');
        var noms = q.its.map(function (i) { return i.n; }).join(', ');
        a.setAttribute('aria-label', q.its[0].l + ' : ' + noms);
        var col = q.its[0].c;
        var rr = q.its.length > 1 ? r * 1.45 : r;
        a.innerHTML = '<circle class="halo" cx="' + q.x + '" cy="' + q.y + '" r="' + rr + '" fill="' + col + '"/>' +
          '<circle class="coeur" cx="' + q.x + '" cy="' + q.y + '" r="' + rr + '" fill="' + col + '" stroke="#000" stroke-width="' + (1 / k) + '"/>' +
          (q.its.length > 1 ? '<text x="' + q.x + '" y="' + q.y + '" style="font-size:' + (10 / k) + 'px">' + q.its.length + '</text>' : '');
        a.addEventListener('click', function (ev) { ev.stopPropagation(); ouvrir(q, a); });
        a.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ouvrir(q, a); } });
        g.appendChild(a);
      });
    }
    function ouvrir(q, el) {
      var lieux = [];
      q.its.forEach(function (i) { if (lieux.indexOf(i.l) < 0) lieux.push(i.l); });
      pop.innerHTML = '<div class="lieu-t"><span>' + esc(lieux.join(' · ')) + '</span><button type="button" aria-label="Fermer">×</button></div>' +
        q.its.map(function (i) {
          return '<a href="' + esc(i.h) + '">' + (i.img ? '<img src="' + esc(i.img) + '" alt="" loading="lazy">' : '') +
            '<span><b>' + esc(i.n) + '</b><small><i style="background:' + esc(i.c) + '"></i>' + esc(i.sub) + '</small></span></a>';
        }).join('');
      pop.hidden = false;
      window.lilySuivre && window.lilySuivre('Carte', { lieu: lieux.join(' · ') });
      var cadre = root.querySelector('.carte-cadre').getBoundingClientRect(), p = el.getBoundingClientRect();
      var x = p.left - cadre.left + p.width / 2, y = p.top - cadre.top + p.height / 2;
      var w = pop.offsetWidth, h = pop.offsetHeight;
      var left = Math.min(Math.max(8, x - w / 2), cadre.width - w - 8);
      var top = y + 14 + h > cadre.height ? Math.max(8, y - h - 14) : y + 14;
      pop.style.left = left + 'px'; pop.style.top = top + 'px';
      pop.querySelector('button').addEventListener('click', fermer);
      pop.querySelector('a') && pop.querySelector('a').focus({ preventScroll: true });
    }
    function fermer() { pop.hidden = true; }
    document.addEventListener('click', function (ev) { if (!pop.contains(ev.target)) fermer(); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') fermer(); });
    root.querySelectorAll('.carte-vues button').forEach(function (b) {
      b.addEventListener('click', function () {
        root.querySelectorAll('.carte-vues button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        vb = b.dataset.vue.split(' ').map(Number); svg.setAttribute('viewBox', vb.join(' ')); dessiner();
      });
    });
    var t; window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(dessiner, 150); });
    dessiner();
  });
})();

/* Statistiques Umami : clics importants (anonymes, sans cookie) */
(function () {
  function suivre(nom, data) { try { if (window.umami) window.umami.track(nom, data); } catch (e) {} }
  window.lilySuivre = suivre;
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[href]');
    if (!a) return;
    var h = a.getAttribute('href'), page = location.pathname;
    var nom = (a.closest('[data-titre]') && a.closest('[data-titre]').getAttribute('data-titre')) || (a.textContent || '').trim().slice(0, 60);
    if (/amazon\.[a-z.]+\/review\/create-review/.test(h)) suivre('Avis Amazon', { lien: h, page: page });
    else if (/amazon\.[a-z.]+\/stores\//.test(h)) suivre('Page auteur Amazon', { page: page });
    else if (/amazon\.[a-z.]+/.test(h)) suivre('Clic Amazon', { livre: nom, lien: h, page: page });
    else if (/bookfunnel\.com|bookhip\.com/.test(h)) suivre('Épilogue', { lien: h, page: page });
    else if (/instagram\.com|tiktok\.com|facebook\.com/.test(h)) suivre('Réseau social', { reseau: (h.match(/(instagram|tiktok|facebook)/) || [''])[0], page: page });
    else if (/^mailto:/.test(h)) suivre('E-mail contact', { page: page });
  }, true);
})();
