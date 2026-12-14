/* Fija idioma y tema antes de pintar, para que no parpadee. */
(function () {
  var d = document.documentElement, ls = null;
  try { ls = window.localStorage; } catch (e) {}
  var lang = (ls && ls.getItem('curru-lang')) || ((navigator.language || 'es').toLowerCase().indexOf('es') === 0 ? 'es' : 'en');
  var theme = (ls && ls.getItem('curru-theme')) || (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
  d.setAttribute('data-lang', lang); d.setAttribute('lang', lang); d.setAttribute('data-theme', theme);
})();
