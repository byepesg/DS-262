(function () {
  var d = document.documentElement, ls = null;
  try { ls = window.localStorage; } catch (e) {}
  function save(k, v) { try { ls && ls.setItem(k, v); } catch (e) {} }
  var TITLES = { es: 'Curru · Triaje SOC local con MITRE ATT&CK', en: 'Curru · Local SOC triage with MITRE ATT&CK' };

  /* Idioma */
  function setLang(l) {
    d.setAttribute('data-lang', l); d.setAttribute('lang', l); document.title = TITLES[l]; save('curru-lang', l);
    document.querySelectorAll('[data-set-lang]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.setLang === l ? 'true' : 'false'); });
  }
  document.querySelectorAll('[data-set-lang]').forEach(function (b) { b.addEventListener('click', function () { setLang(b.dataset.setLang); }); });
  setLang(d.getAttribute('data-lang') || 'es');

  /* Tema */
  var meta = document.querySelector('meta[name="theme-color"]');
  function setTheme(t) { d.setAttribute('data-theme', t); save('curru-theme', t); if (meta) meta.setAttribute('content', t === 'dark' ? '#0b1110' : '#f2f6f4'); }
  document.getElementById('theme').addEventListener('click', function () { setTheme(d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); });
  setTheme(d.getAttribute('data-theme') || 'dark');

  /* Capturas */
  var tabs = document.querySelectorAll('[data-shot]');
  tabs.forEach(function (b) {
    b.addEventListener('click', function () {
      var g = b.dataset.shot;
      tabs.forEach(function (x) { var on = x === b; x.setAttribute('aria-selected', on); x.setAttribute('aria-pressed', on); });
      document.querySelectorAll('.shot').forEach(function (img) { img.classList.toggle('is-on', img.dataset.group === g); });
      document.querySelectorAll('[data-cap]').forEach(function (c) { c.hidden = c.dataset.cap !== g; });
    });
  });

  /* Copiar */
  var copy = document.getElementById('copy');
  if (copy) copy.addEventListener('click', function () {
    var txt = copy.getAttribute('data-text');
    var done = function () { var es = copy.querySelector('[data-l="es"]'), en = copy.querySelector('[data-l="en"]'); es.textContent = 'Copiado'; en.textContent = 'Copied'; setTimeout(function () { es.textContent = 'Copiar'; en.textContent = 'Copy'; }, 1800); };
    if (navigator.clipboard) navigator.clipboard.writeText(txt).then(done, done); else done();
  });

  /* Aparición al hacer scroll */
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
  } else document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('is-in'); });

  /* Curru */
  var C = window.AEGISCurru, owl = document.getElementById('owl'), bubble = document.getElementById('bubble'), foot = document.getElementById('owl-foot');
  if (!C || !owl) return;
  var small = window.matchMedia('(max-width: 620px)').matches;
  C.render(owl, { state: 'watch', px: small ? 8 : 10, decorative: true });
  if (foot) C.render(foot, { state: 'rest', px: 5, idle: false, decorative: true });

  var LINES = [
    ['Hola, soy Curru. Vigilo el turno contigo.', 'Hi, I’m Curru. I keep watch with you.'],
    ['Vivo en tu máquina: un binario y un archivo SQLite.', 'I live on your machine: one binary and one SQLite file.'],
    ['Agrupo alertas y te digo por qué van juntas.', 'I group alerts and tell you why they belong together.'],
    ['Si hablo con un LLM, primero tapo las IPs.', 'If I talk to an LLM, I mask the IPs first.'],
    ['Te muestro candidatas, no veredictos.', 'I show you candidates, not verdicts.'],
    ['Soy un búho de 16 × 16 píxeles. Pequeño, pero atento.', 'I’m a 16 × 16 pixel owl. Small, but sharp.']
  ];
  var ANGRY = ['¡Oye! Con calma, que estoy de turno.', 'Hey! Easy, I’m on shift.'];
  var i = 0, pokes = [], hideT;
  var typeT, swapT, reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function say(pair) {
    var es = bubble.querySelector('[data-l="es"]'), en = bubble.querySelector('[data-l="en"]');
    clearTimeout(hideT); clearTimeout(swapT); clearInterval(typeT);
    function put() {
      var showEs = es.offsetParent !== null, vis = showEs ? es : en, other = showEs ? en : es, full = showEs ? pair[0] : pair[1];
      other.textContent = showEs ? pair[1] : pair[0];
      bubble.style.width = bubble.style.height = '';
      vis.textContent = full; bubble.hidden = false;
      if (reduce) { bubble.classList.remove('swap'); }
      else {
        /* mide la frase completa y fija el tamaño: la burbuja no salta mientras se escribe */
        bubble.style.width = bubble.offsetWidth + 'px'; bubble.style.height = bubble.offsetHeight + 'px';
        bubble.classList.remove('swap');
        var n = 0; vis.textContent = '';
        typeT = setInterval(function () {
          n += 1; vis.textContent = full.slice(0, n);
          if (n >= full.length) { clearInterval(typeT); bubble.style.width = bubble.style.height = ''; }
        }, 24);
      }
      hideT = setTimeout(function () { bubble.hidden = true; }, 3600 + full.length * 50);
    }
    if (!bubble.hidden && !reduce) { bubble.classList.add('swap'); swapT = setTimeout(put, 180); } else put();
  }
  hideT = setTimeout(function () { bubble.hidden = true; }, 6000);
  function poke() {
    var now = Date.now();
    pokes = pokes.filter(function (t) { return now - t < 3000; }); pokes.push(now);
    if (pokes.length >= 6) { pokes = []; say(ANGRY); return; } /* el enojo lo dispara curru.js solo */
    i = (i + 1) % LINES.length; say(LINES[i]);
    if (pokes.length === 1) C.react(owl, 'feliz');
  }
  owl.addEventListener('pointerenter', function () { C.react(owl, 'saludo'); });
  owl.addEventListener('click', poke);
  owl.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); owl.dispatchEvent(new PointerEvent('pointerdown')); poke(); }
  });
})();
