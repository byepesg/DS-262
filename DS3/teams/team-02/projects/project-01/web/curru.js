/* Curru, la mascota de AEGIS. Pixel art 16x16 dibujado como SVG con el DOM.
   Sin estilos en línea en el HTML (compatible con style-src 'self'); la posición al caminar se fija por CSSOM.
   Colores y animaciones en bundle.css (.ae-owl).

   AEGISCurru.render(el, { state, px, decorative, idle })
     el: el contenedor. Su ancho es el área donde Curru puede caminar.
     state: 'watch' (reposo con personalidades) | 'think' | 'alert' | 'rest'
   AEGISCurru.fly(desdeEl, hastaEl, { state, px, idle, decorative })
     vuela en arco del contenedor viejo al nuevo y se queda ahí (p. ej., de una respuesta a la siguiente)
   AEGISCurru.react(el, 'saludo' | 'feliz' | 'susto' | 'enojo')
     saludo: salta, saluda con el ala y se pone contento
     enojo:  easter egg (se dispara solo con 6 toques seguidos): se pone rojo, frunce el ceño, echa humo y patalea
     feliz:  ojitos ^ ^ y saltito
     susto:  se sobresalta, se esponja, da dos vueltas y se sacude ('esponjado' es un alias) */
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  var BASE = [
    '..j..........j..', '..jj........jj..', '..jjjjjjjjjjjj..', '.jjjjjjjjjjjjjj.',
    '.jwwwwjjjjwwwwj.', '.wwkkwwjjwwkkww.', '.wwkkwwjjwwkkww.', '.jwwwwjbbjwwwwj.',
    '.jjjjjjbbjjjjjj.', '.jhhsssssssshhj.', '.jhhssvssvsshhj.', '.jhhsssssssshhj.',
    '.jhhssvssvsshhj.', '..jhhsssssshhj..', '...jjjjjjjjjj...', '....ff....ff....'
  ];
  var EYES = {
    think: ['.jwkkwjjjjwkkwj.', '.wwkkwwjjwwkkww.', '.wwwwwwjjwwwwww.', '.jwwwwjbbjwwwwj.'],
    alert: ['.jwwwwjjjjwwwwj.', '.wwwwwwjjwwwwww.', '.wwwrwwjjwwrwww.', '.jwwwwjbbjwwwwj.'],
    rest:  ['.jjjjjjjjjjjjjj.', '.jjjjjjjjjjjjjj.', '.jkkkkjjjjkkkkj.', '.jjjjjjbbjjjjjj.']
  };
  var HAPPY = { 5: '.wwkkwwjjwwkkww.', 6: '.wkwwkwjjwkwwkw.' };
  var SCARED = { 6: '.wwwrwwjjwwrwww.' };
  var ANGRY = { 4: '..kk........kk..', 5: '....kk....kk....', 6: '...kk......kk...' };
  // Ala izquierda extendida [x, y, color]; la derecha se refleja (x → 15 − x)
  var WING_UP   = [[1, 9, 'h'], [0, 9, 'h'], [0, 8, 'h'], [-1, 8, 'h'], [-1, 7, 'h'], [-2, 7, 'j'], [-2, 6, 'j'], [-3, 6, 'j'], [-3, 5, 'j']];
  var WING_DOWN = [[1, 10, 'h'], [0, 10, 'h'], [0, 11, 'h'], [-1, 11, 'h'], [-1, 12, 'h'], [-2, 12, 'j'], [-2, 13, 'j'], [-3, 13, 'j'], [-3, 14, 'j']];
  var LABEL = { watch: 'Curru vigilando', think: 'Curru pensando', alert: 'Curru en alerta', rest: 'Curru descansando' };

  // ---- Ajustes ----
  var MOODS = [['paseo', 35], ['curioso', 30], ['vigia', 20], ['jugueton', 15]]; // personalidad en reposo y su peso
  var OPEN_DELAY = 1200;                     // una personalidad al aparecer
  var IDLE_MIN = 60000, IDLE_MAX = 150000;   // después, una cada 1–2,5 min
  var QUIET_AFTER_INPUT = 15000;             // nunca si tocaste teclado, mouse o scroll hace menos de 15 s
  var MAX_PER_VIEW = 8;                      // tope por cada vez que aparece
  var WALK_SPEED = 28;                       // px por segundo
  var DUR = { curioso: 6000, vigia: 6000, jugueton: 2900 };
  var REACT = { saludo: 2400, feliz: 1900, susto: 2800, enojo: 3400 };
  var POKES_TO_ANGER = 6, POKE_WINDOW = 3000;  // easter egg: 6 toques en 3 s y se enoja
  var COOLDOWN = { saludo: 8000, feliz: 0, susto: 20000, enojo: 12000 };   // para no repetirse con cada evento

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var lastInput = 0;
  ['keydown', 'pointerdown', 'pointermove', 'wheel'].forEach(function (t) {
    window.addEventListener(t, function () { lastInput = Date.now(); }, { passive: true });
  });

  function rect(x, y, cls, w, h) {
    var r = document.createElementNS(NS, 'rect');
    r.setAttribute('x', x); r.setAttribute('y', y);
    r.setAttribute('width', w || 1.02); r.setAttribute('height', h || 1.02);
    if (cls) r.setAttribute('class', cls);
    return r;
  }
  function group(cls) { var g = document.createElementNS(NS, 'g'); g.setAttribute('class', cls); return g; }
  var ALL = ['is-curioso', 'is-vigia', 'is-jugueton', 'is-paseo', 'is-saludo', 'is-feliz', 'is-susto', 'is-enojo'];
  function clearMood(svg) { ALL.forEach(function (c) { svg.classList.remove(c); }); }
  function stop(el) { clearTimeout(el._curruTimer); el._curruTimer = null; }

  function pickMood(el) {
    var opts = MOODS.filter(function (m) { return m[0] !== 'paseo' || walkRoom(el) > 40; });
    var total = 0, i; for (i = 0; i < opts.length; i++) total += opts[i][1];
    var n = Math.random() * total;
    for (i = 0; i < opts.length; i++) { n -= opts[i][1]; if (n < 0) return opts[i][0]; }
    return opts[0][0];
  }
  function walkRoom(el) { return el._curruSvg ? el.clientWidth - el._curruSvg.getBoundingClientRect().width : 0; }
  function freeze(el) { // deja a Curru donde va si se interrumpe la caminata
    var svg = el._curruSvg; if (!svg || !svg.classList.contains('is-paseo')) return;
    var m = new DOMMatrixReadOnly(getComputedStyle(svg).transform);
    el._curruX = m.m41;
    svg.style.setProperty('--ae-owl-walk', '0s');
    svg.style.transform = 'translateX(' + el._curruX + 'px)';
  }

  function walk(el) {
    var svg = el._curruSvg, room = walkRoom(el), from = el._curruX || 0;
    var to = Math.round(Math.random() * room);
    if (Math.abs(to - from) < 30) to = from > room / 2 ? Math.max(0, from - room / 2) : Math.min(room, from + room / 2);
    var secs = Math.max(1.2, Math.abs(to - from) / WALK_SPEED);
    svg.classList.toggle('is-left', to < from);
    svg.classList.add('is-paseo');
    svg.style.setProperty('--ae-owl-walk', secs + 's');
    void svg.getBoundingClientRect();
    svg.style.transform = 'translateX(' + to + 'px)';
    el._curruX = to;
    el._curruTimer = setTimeout(function () {
      clearMood(svg);
      // a veces, al llegar, mira alrededor
      if (Math.random() < 0.5) { svg.classList.add('is-curioso'); el._curruTimer = setTimeout(function () { clearMood(svg); idle(el); }, DUR.curioso); }
      else idle(el);
    }, secs * 1000 + 100);
  }

  function playMood(el) {
    var svg = el._curruSvg, mood = pickMood(el);
    el._curruCount = (el._curruCount || 0) + 1;
    clearMood(svg);
    if (mood === 'paseo') return walk(el);
    svg.classList.add('is-' + mood);
    el._curruTimer = setTimeout(function () { clearMood(svg); idle(el); }, DUR[mood]);
  }
  function idle(el, first) {
    stop(el);
    if (reduce || !el._curruSvg || el._curruState !== 'watch') return;
    if ((el._curruCount || 0) >= MAX_PER_VIEW) return;
    var wait = first ? OPEN_DELAY : IDLE_MIN + Math.random() * (IDLE_MAX - IDLE_MIN);
    el._curruTimer = setTimeout(function tryPlay() {
      if (!el.isConnected) return;
      var busy = Date.now() - lastInput < QUIET_AFTER_INPUT;
      if (!first && (document.hidden || busy)) { el._curruTimer = setTimeout(tryPlay, 30000); return; }
      playMood(el);
    }, wait);
  }

  function render(el, opts) {
    opts = opts || {};
    stop(el);
    var state = opts.state || 'watch', px = opts.px || 6;
    var rows = BASE.slice();
    if (EYES[state]) for (var i = 0; i < 4; i++) rows[4 + i] = EYES[state][i];
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '-4 -3 24 20');
    svg.setAttribute('width', 24 * px); svg.setAttribute('height', 20 * px);
    svg.setAttribute('shape-rendering', 'crispEdges');
    svg.setAttribute('class', 'ae-owl ae-owl--' + state);
    if (opts.decorative) svg.setAttribute('aria-hidden', 'true');
    else { svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', LABEL[state]); }

    var dir = group('ae-owl__dir'), spin = group('ae-owl__spin'), whole = group('ae-owl__whole'), G = {
      tL: group('ae-owl__tuftL'), tR: group('ae-owl__tuftR'), wL: group('ae-owl__wingL'), wR: group('ae-owl__wingR'),
      core: group('ae-owl__core'), pup: group('ae-owl__pupils'), happy: group('ae-owl__happy'),
      scared: group('ae-owl__scared'), lid: group('ae-owl__lid')
    };
    rows.forEach(function (row, y) {
      for (var x = 0; x < row.length; x++) {
        var ch = row[x]; if (ch === '.') continue;
        if (y <= 1) G[x < 8 ? 'tL' : 'tR'].appendChild(rect(x, y, 'o-' + ch));
        else if (ch === 'h') G[x < 8 ? 'wL' : 'wR'].appendChild(rect(x, y, 'o-h'));
        else if ((ch === 'k' || ch === 'r') && y >= 4 && y <= 7 && state !== 'rest') { G.core.appendChild(rect(x, y, 'o-w')); G.pup.appendChild(rect(x, y, 'o-' + ch)); }
        else G.core.appendChild(rect(x, y, 'o-' + ch));
      }
    });
    if (state === 'watch') {
      [4, 5, 6, 7].forEach(function (y) {
        for (var x = 1; x < 15; x++) {
          if ('wk'.indexOf(rows[y][x]) < 0) continue;
          G.lid.appendChild(rect(x, y, 'o-j'));
          G.happy.appendChild(rect(x, y, (HAPPY[y] && HAPPY[y][x] === 'k') ? 'o-k' : 'o-w'));
          G.scared.appendChild(rect(x, y, (SCARED[y] && SCARED[y][x] === 'r') ? 'o-r' : 'o-w'));
        }
      });
      [2, 3, 4, 5, 10, 11, 12, 13].forEach(function (x) { G.lid.appendChild(rect(x, 6, 'o-k')); });
    }
    // Ojos de enojo (cejas fruncidas) para el easter egg
    if (state === 'watch') {
      G.angry = group('ae-owl__angry');
      [4, 5, 6, 7].forEach(function (y) {
        for (var x = 1; x < 15; x++) {
          if ('wk'.indexOf(rows[y][x]) < 0) continue;
          var k = ANGRY[y] && ANGRY[y][x] === 'k';
          G.angry.appendChild(rect(x, y, k ? 'o-k' : 'o-w'));
        }
      });
    }
    ['tL', 'tR', 'wL', 'wR', 'core', 'pup', 'happy', 'scared', 'angry', 'lid'].forEach(function (k) { if (G[k]) whole.appendChild(G[k]); });
    // Alas extendidas para volar: dos cuadros (arriba / abajo) que se alternan
    var fw = group('ae-owl__flywings');
    [['up', WING_UP], ['down', WING_DOWN]].forEach(function (f) {
      var g = group('ae-owl__wf ae-owl__wf--' + f[0]);
      f[1].forEach(function (c) { g.appendChild(rect(c[0], c[1], 'o-' + c[2])); g.appendChild(rect(15 - c[0], c[1], 'o-' + c[2])); });
      fw.appendChild(g);
    });
    whole.insertBefore(fw, whole.firstChild);
    spin.appendChild(whole); dir.appendChild(spin); svg.appendChild(dir);

    if (state === 'think') [[17, 2, 'd1'], [19, 1, 'd2'], [21, 0, 'd3']].forEach(function (d) { svg.appendChild(rect(d[0], d[1], 'o-m ae-owl__dot ' + d[2], 1, 1)); });
    if (state === 'alert' || state === 'watch') { var f = group('ae-owl__flash'); f.appendChild(rect(18, -2, 'o-r', 1, 4)); f.appendChild(rect(18, 3, 'o-r', 1, 1)); svg.appendChild(f); }
    if (state === 'rest') { var z = group('o-m ae-owl__zz'); z.appendChild(rect(17, -1, null, 3, 1)); z.appendChild(rect(18, 0, null, 1, 1)); z.appendChild(rect(17, 1, null, 3, 1)); svg.appendChild(z); }

    if (state === 'watch') {
      var smoke = group('ae-owl__smoke');
      [[1, -1, 's1'], [3, -2, 's2'], [13, -1, 's3'], [11, -2, 's4'], [2, -3, 's5'], [12, -3, 's6']].forEach(function (p) {
        smoke.appendChild(rect(p[0], p[1], 'o-smoke ' + p[2], 1.4, 1.4));
      });
      svg.appendChild(smoke);
    }
    el.replaceChildren(svg);
    el._curruSvg = svg; el._curruState = state; el._curruCount = 0;
    if (el._curruX) svg.style.transform = 'translateX(' + Math.min(el._curruX, Math.max(0, walkRoom(el))) + 'px)';
    if (state === 'watch' && opts.idle !== false) idle(el, true);
    if (!el._curruPoke && opts.easterEgg !== false) {
      el._curruPoke = [];
      el.addEventListener('pointerdown', function () {
        var now = Date.now();
        el._curruPoke = el._curruPoke.filter(function (t) { return now - t < POKE_WINDOW; });
        el._curruPoke.push(now);
        if (el._curruPoke.length >= POKES_TO_ANGER) { el._curruPoke = []; react(el, 'enojo'); }
      });
    }
    return svg;
  }

  function react(el, name) {
    if (name === 'esponjado') name = 'susto';
    var svg = el._curruSvg; if (!svg || el._curruState !== 'watch' || reduce || !REACT[name]) return;
    el._curruLast = el._curruLast || {};
    var now = Date.now();
    if (COOLDOWN[name] && now - (el._curruLast[name] || 0) < COOLDOWN[name]) return;
    el._curruLast[name] = now;
    stop(el); freeze(el); clearMood(svg); void svg.getBoundingClientRect();
    svg.classList.add('is-' + name);
    el._curruTimer = setTimeout(function () { clearMood(svg); idle(el); }, REACT[name]);
  }

  // Volar de un contenedor a otro: se dibuja en el destino y se anima desde donde estaba (técnica FLIP).
  // Usa la Web Animations API (no estilos en línea), así que funciona con style-src 'self'.
  var FLY_LIFT = 56;                          // px que sube en el punto alto del arco
  function fly(fromEl, toEl, opts) {
    opts = opts || {};
    var old = fromEl && fromEl._curruSvg && fromEl._curruSvg.isConnected ? fromEl._curruSvg : null;
    var a = old ? old.getBoundingClientRect() : null;
    if (fromEl && fromEl !== toEl) { stop(fromEl); fromEl.replaceChildren(); fromEl._curruSvg = null; }
    var svg = render(toEl, opts);
    if (!a || reduce || !svg.animate) return svg;
    var b = svg.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top;
    if (Math.abs(dx) + Math.abs(dy) < 4) return svg;
    stop(toEl);
    svg.classList.toggle('is-left', dx > 0);
    svg.classList.add('is-volando');
    var dist = Math.sqrt(dx * dx + dy * dy);
    var anim = svg.animate([
      { transform: 'translate(' + dx + 'px,' + dy + 'px)' },
      { transform: 'translate(' + dx * 0.88 + 'px,' + (dy * 0.88 - FLY_LIFT * 0.6) + 'px)', offset: 0.18 },
      { transform: 'translate(' + dx * 0.5 + 'px,' + (dy * 0.5 - FLY_LIFT) + 'px)', offset: 0.5 },
      { transform: 'translate(' + dx * 0.12 + 'px,' + (dy * 0.12 - FLY_LIFT * 0.5) + 'px)', offset: 0.82 },
      { transform: 'translate(0,0)' }
    ], { duration: Math.min(2000, 1000 + dist * 1.1), easing: 'cubic-bezier(.4,0,.3,1)' });
    anim.onfinish = function () {
      svg.classList.remove('is-volando', 'is-left');
      svg.classList.add('is-aterriza');
      setTimeout(function () {
        svg.classList.remove('is-aterriza');
        if ((opts.state || 'watch') === 'watch' && opts.idle !== false) idle(toEl);
        if (opts.onLand) opts.onLand();
      }, 320);
    };
    return svg;
  }

  // Para demos: pasear ahora mismo
  function walkNow(el) { if (reduce || !el._curruSvg || walkRoom(el) < 40) return; stop(el); freeze(el); clearMood(el._curruSvg); walk(el); }

  window.AEGISCurru = { render: render, react: react, fly: fly, walk: walkNow };
})();
