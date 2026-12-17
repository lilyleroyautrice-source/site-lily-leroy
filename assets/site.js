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
        return '<a class="couv" style="--c:' + it.col + '" href="' + base + it.sl + '.html#' + it.b + '"><span class="cadre">' + img +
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
    $('#form-recherche').addEventListener('submit', function (ev) { ev.preventDefault(); rendre(); });
    $$('.suggestions button').forEach(function (b) {
      b.addEventListener('click', function () { input.value = b.textContent; rendre(); input.focus(); });
    });
  }
})();
