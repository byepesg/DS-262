/* Fija el tema antes de pintar (evita el destello). Archivo propio porque la CSP no permite scripts en linea. */
(function () {
  var t = null;
  try { t = localStorage.getItem("aegis-theme"); } catch (e) { /* sin almacenamiento */ }
  if (t !== "light" && t !== "dark") t = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", t);
})();
