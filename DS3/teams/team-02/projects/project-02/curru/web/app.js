/* Interfaz de Curru segun el sistema de diseno (docs/diseno/). Las alertas mandan; Curru asiste.
   Centro: incidentes. Izquierda: avisos de Curru y consulta. Derecha: ficha del incidente o respuesta con candidatas.
   Todo lo que viene de la API entra con textContent o atributos (nunca como HTML): una alerta o un nombre malicioso no puede ejecutar codigo.
   Sin estilos en linea (CSP): los valores dinamicos se asignan por CSSOM. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  function h(tag, attrs, ...hijos) {
    const e = document.createElement(tag);
    for (const k in (attrs || {})) { if (k === "class") e.className = attrs[k]; else if (attrs[k] !== false && attrs[k] != null) e.setAttribute(k, attrs[k] === true ? "" : attrs[k]); }
    hijos.flat().forEach(c => { if (c != null && c !== false) e.appendChild(typeof c === "string" || typeof c === "number" ? document.createTextNode(String(c)) : c); });
    return e;
  }
  function icono(trazos) { const s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); trazos.forEach(d => { const p = document.createElementNS(NS, d.startsWith("c:") ? "circle" : "path"); if (d.startsWith("c:")) { const [cx, cy, r] = d.slice(2).split(","); p.setAttribute("cx", cx); p.setAttribute("cy", cy); p.setAttribute("r", r); } else p.setAttribute("d", d); s.appendChild(p); }); return s; }
  const ICONOS = {
    cadena: ["M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1", "M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"],
    decision: ["M6 3v6a6 6 0 0 0 6 6h6", "M15 12l3 3-3 3", "c:6,19,2"],
    sol: ["c:12,12,4", "M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"],
    luna: ["M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"],
  };
  async function api(ruta, opciones) {
    let r;
    try { r = await fetch(ruta, opciones); } catch (e) { throw new Error("No hay conexión con el servidor de Curru"); }
    let cuerpo = null; try { cuerpo = await r.json(); } catch (e) { /* sin cuerpo */ }
    if (!r.ok) {
      const det = cuerpo && cuerpo.detail ? (typeof cuerpo.detail === "string" ? cuerpo.detail : "Datos no válidos") : `HTTP ${r.status}`;
      throw new Error(r.status === 429 ? "Demasiadas consultas seguidas; espera un momento" : det);
    }
    return cuerpo;
  }

  /* ---------- nombres en español ---------- */
  const TAC_ES = { TA0043: "Reconocimiento", TA0042: "Desarrollo de recursos", TA0001: "Acceso inicial", TA0002: "Ejecución", TA0003: "Persistencia", TA0004: "Escalada de privilegios", TA0005: "Sigilo", TA0112: "Deterioro de defensas", TA0006: "Acceso a credenciales", TA0007: "Descubrimiento", TA0008: "Movimiento lateral", TA0009: "Recolección", TA0011: "Comando y control", TA0010: "Exfiltración", TA0040: "Impacto" };
  const TAC_NOMBRE_ES = { Reconnaissance: "Reconocimiento", "Resource Development": "Desarrollo de recursos", "Initial Access": "Acceso inicial", Execution: "Ejecución", Persistence: "Persistencia", "Privilege Escalation": "Escalada de privilegios", Stealth: "Sigilo", "Defense Impairment": "Deterioro de defensas", "Credential Access": "Acceso a credenciales", Discovery: "Descubrimiento", "Lateral Movement": "Movimiento lateral", Collection: "Recolección", "Command and Control": "Comando y control", Exfiltration: "Exfiltración", Impact: "Impacto" };
  const tacES = (id, nombre) => TAC_ES[id] || TAC_NOMBRE_ES[nombre] || nombre || id;
  const LVL = { critico: "critical", alto: "high", medio: "medium", bajo: "low" };
  const PALABRA = { critico: "Crítico", alto: "Alto", medio: "Medio", bajo: "Bajo" };
  const NIVELES = ["critico", "alto", "medio", "bajo"];
  const num = (x, d = 2) => Number(x).toLocaleString("es-CO", { minimumFractionDigits: d, maximumFractionDigits: d });
  const hace = (iso) => {
    const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (s < 90) return "hace un momento"; if (s < 3600) return `hace ${Math.round(s / 60)} min`; if (s < 86400) return `hace ${Math.round(s / 3600)} h`;
    return new Date(iso).toLocaleDateString("es-CO", { day: "numeric", month: "short" });
  };
  const hora = (iso) => new Date(iso).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", hour12: false });
  const rd = (x) => Math.round(x);

  /* ---------- tema ---------- */
  const raiz = document.documentElement, btnTema = $("tema");
  function pintarTema() { const oscuro = raiz.getAttribute("data-theme") !== "light"; btnTema.setAttribute("aria-label", oscuro ? "Cambiar a tema claro" : "Cambiar a tema oscuro"); btnTema.textContent = ""; btnTema.appendChild(icono(oscuro ? ICONOS.sol : ICONOS.luna)); }
  btnTema.addEventListener("click", () => {
    const nuevo = raiz.getAttribute("data-theme") === "light" ? "dark" : "light"; raiz.setAttribute("data-theme", nuevo);
    try { localStorage.setItem("aegis-theme", nuevo); } catch (e) { /* sin almacenamiento */ }
    pintarTema();
  });
  pintarTema();

  /* ---------- barra superior ---------- */
  function turno() { const d = new Date(), h24 = d.getHours(), t = h24 >= 6 && h24 < 14 ? "mañana" : h24 >= 14 && h24 < 22 ? "tarde" : "noche"; $("turno").textContent = `Turno de ${t} · ${hora(d)}`; }
  let servicios = {};
  async function estadoServicios() {
    const ul = $("servicios"); ul.textContent = "";
    try {
      servicios = await api("/salud");
      [["qdrant", "Qdrant"], ["embedding", "Embeddings"], ["almacen", "Almacén"], ...("neo4j" in servicios ? [["neo4j", "Neo4j"]] : [])].forEach(([k, nombre]) => {
        const caido = typeof servicios[k] === "string";
        ul.appendChild(h("li", { class: caido ? "is-down" : "" }, nombre, caido ? [" ", h("span", {}, "caído")] : null));
      });
    } catch (e) { servicios = {}; ul.appendChild(h("li", { class: "is-down" }, "Servidor ", h("span", {}, "sin conexión"))); }
    pintarAvisos();
  }

  /* ---------- avisos de Curru ---------- */
  let descartados = new Set();
  try { descartados = new Set(JSON.parse(localStorage.getItem("aegis-descartados") || "[]")); } catch (e) { /* sin almacenamiento */ }
  const descartar = (clave) => { descartados.add(clave); try { localStorage.setItem("aegis-descartados", JSON.stringify([...descartados].slice(-200))); } catch (e) { /* sin almacenamiento */ } pintarAvisos(); };
  let idAviso = 0;
  function aviso(a) {
    const id = `aviso-${++idAviso}`, acc = h("div", { class: "ae-notice__actions" });
    if (a.href) acc.appendChild(h("a", { href: a.href, class: "ae-link ae-link--brand" }, a.accion));
    if (a.extra) { const e = h("button", { type: "button", class: "ae-link ae-link--brand" }, a.extra.texto); e.addEventListener("click", a.extra.fn); acc.appendChild(e); }
    const d = h("button", { type: "button", class: "ae-link" }, "Descartar"); d.addEventListener("click", () => descartar(a.clave)); acc.appendChild(d);
    const fila = h("button", { type: "button", class: "ae-notice__row", "aria-expanded": "false", "aria-controls": id },
      h("span", { class: "ae-notice__icon" }, icono(a.tipo === "chain" ? ICONOS.cadena : a.tipo === "past" ? ["M3 12a9 9 0 1 0 3-6.7", "M3 4v5h5", "M12 8v4l3 2"] : ICONOS.decision)),
      h("span", { class: "ae-notice__label" }, h("span", { class: "ae-notice__line" }, a.urgente ? h("span", { class: "ae-urgent" }, "Urgente") : null, h("span", { class: "ae-notice__title" }, a.titulo)), a.quien ? h("span", { class: "ae-notice__who" }, a.quien) : null),
      h("span", { class: "ae-notice__meta" }, a.riesgo != null ? h("span", { class: "ae-notice__risk" }, String(a.riesgo)) : null, h("span", {}, a.cuando.replace(/^hace /, "").replace(" de ", " "))));
    const li = h("li", { class: `ae-notice ae-notice--${a.tipo}${a.urgente ? " ae-notice--urgent" : ""}${a.nivel ? ` lvl-${a.nivel}` : ""}` }, fila,
      h("div", { class: "ae-notice__more", id }, h("div", {}, h("div", { class: "ae-notice__inner" }, h("p", { class: "ae-notice__text" }, a.texto), acc))));
    const poner = (abierto) => { li.classList.toggle("is-open", abierto); li.classList.toggle("is-closed", !abierto); fila.setAttribute("aria-expanded", String(abierto)); };
    fila.addEventListener("click", () => poner(!li.classList.contains("is-open")));   // clic: fija el detalle abierto; otro clic lo cierra aunque el mouse siga encima
    li.addEventListener("mouseleave", () => li.classList.remove("is-closed"));
    return li;
  }
  let avisosTodos = false, parecidosAvisos = [];
  function pintarAvisos() {
    const lista = [];
    lista_incidentes.filter(i => i.tacticas.length >= 3 && i.riesgo >= 60).slice(0, 12).forEach(i => {
      const nombres = i.tacticas_en_orden.map(t => tacES(t).toLowerCase()), etapas = nombres.slice(0, 4).join(", ") + (nombres.length > 4 ? ` y ${nombres.length - 4} más` : ""), quien = [...i.ips.slice(0, 1), ...i.usuarios.slice(0, 2)].join(", ");
      lista.push({ clave: `chain:${i.id}`, tipo: "chain", urgente: i.riesgo >= 85, riesgo: rd(i.riesgo), nivel: LVL[i.nivel], quien: [...i.ips.slice(0, 1), ...i.usuarios.slice(0, 1)].join(" · "), titulo: "Posible cadena", cuando: hace(i.hasta),
        texto: `Veo ${i.tacticas.length} etapas distintas en un mismo incidente: ${etapas}.${quien ? ` Involucra ${quien}.` : ""} Es una posible cadena, no un veredicto.`, accion: `Abrir el ${rd(i.riesgo)}`, href: `#i/${i.id}` });
    });
    parecidosAvisos.forEach(p => {
      const i = lista_incidentes.find(x => x.id === p.incidente_id), c = p.caso; if (!i) return;
      const veces = c.veces || 1, desglose = Object.entries(c.conteo || {}).map(([k, v]) => `${v} ${({ falso_positivo: "falso positivo", confirmado: "confirmado", mitigado: "mitigado" }[k] || k)}`).join(", ");
      lista.push({ clave: `past:${i.id}:${c.firma || c.id}`, tipo: "past", urgente: false, riesgo: rd(i.riesgo), nivel: LVL[i.nivel], quien: `${Math.round(c.similitud * 100)} % · ${c.titulo}`, titulo: "Parecido a un caso anterior", cuando: hace(i.hasta),
        texto: `Este incidente se parece (${Math.round(c.similitud * 100)} %) a un caso ya cerrado: «${c.titulo}». ${veces > 1 ? `Esa estructura se vio ${veces} veces: ${desglose}.` : `Acabó: ${desglose}.`} Es una sugerencia basada en casos cerrados, no un veredicto.`,
        accion: "Abrir el incidente", href: `#i/${i.id}`, extra: (c.ejemplos || [])[0] ? { texto: "Abrir el caso pasado", fn: () => abrirCaso(c.ejemplos[0]) } : null });
    });
    if (typeof servicios.neo4j === "string") lista.push({ clave: "sys:neo4j", tipo: "sys", titulo: "Uso el grafo local", quien: "Neo4j no responde", cuando: "ahora", texto: "Neo4j no responde. Mientras tanto uso un grafo local con las mismas técnicas y relaciones de ATT&CK." });
    const vis = lista.filter(a => !descartados.has(a.clave));
    $("avisos-urgentes").textContent = ""; $("avisos").textContent = "";
    const MAX = 8, mostrar = avisosTodos ? vis : vis.slice(0, MAX), mas = $("avisos-mas");     // urgentes primero (ya vienen ordenados por riesgo)
    mostrar.filter(a => a.urgente).forEach(a => $("avisos-urgentes").appendChild(aviso(a)));
    mostrar.filter(a => !a.urgente).forEach(a => $("avisos").appendChild(aviso(a)));
    mas.hidden = vis.length <= MAX; mas.textContent = avisosTodos ? "Ver solo los primeros" : `Ver ${vis.length - MAX} avisos más`;
    mas.onclick = () => { avisosTodos = !avisosTodos; pintarAvisos(); };
    if (!vis.length && lista_incidentes.length) $("avisos").appendChild(h("p", { class: "ae-muted small" }, "Todo tranquilo por ahora. Te aviso si veo una cadena."));
    pintarRiel(vis);
  }
  /* riel: un botón por tipo de aviso con contador; los avisos nuevos SOLO suben el contador y se anuncian (la pantalla no se mueve sola) */
  let urgentesVistos = 0, grupoRiel = {}, rielListo = false;
  function pintarRiel(vis) {
    const grupos = [["urgentes", "avisos urgentes", vis.filter(a => a.urgente), ICONOS.cadena, true], ["parecidos", "avisos de parecido a un caso anterior", vis.filter(a => a.tipo === "past"), ["M3 12a9 9 0 1 0 3-6.7", "M3 4v5h5", "M12 8v4l3 2"], false],
      ["otros", "otros avisos", vis.filter(a => !a.urgente && a.tipo !== "past"), ICONOS.decision, false]];
    const riel = $("rail"); riel.textContent = ""; grupoRiel = {};
    grupos.forEach(([k, nombre, items, ic, urg]) => {
      grupoRiel[k] = items; if (!items.length) return;
      const b = h("button", { type: "button", class: `ae-rail__btn${urg ? " ae-rail__btn--urgent" : ""}${abiertoRiel === k ? " is-active" : ""}`, "aria-label": `${items.length} ${nombre}`, "aria-expanded": String(abiertoRiel === k) }, urg ? curru("alert", 1, true) : icono(ic), h("span", { class: "ae-rail__count" }, String(items.length)));
      b.addEventListener("click", () => (urg ? setView("bandeja", { desdeUsuario: true }) : abrirRiel(k, b)));          // el búho: a la Bandeja, donde están los avisos completos
      if (urg) b.title = "Ver los avisos en la Bandeja";
      riel.appendChild(b);
    });
    const nu = (grupoRiel.urgentes || []).length; if (nu > urgentesVistos) { $("anuncio").textContent = `${nu} ${nu === 1 ? "aviso urgente" : "avisos urgentes"}`; const objetivo = curruActual && curruActual.isConnected ? curruActual : (curruVacio && curruVacio.isConnected ? curruVacio : null); if (rielListo && objetivo && window.AEGISCurru) window.AEGISCurru.react(objetivo, "susto"); } urgentesVistos = nu; rielListo = true;
    if (abiertoRiel) abrirRiel(abiertoRiel, null, true);
  }
  let abiertoRiel = null;
  function abrirRiel(k, boton, refrescar) {
    const pop = $("rail-pop"), lista = $("rail-lista");
    if (!refrescar && abiertoRiel === k) { cerrarRiel(); return; }
    abiertoRiel = k; lista.textContent = ""; (grupoRiel[k] || []).forEach(a => lista.appendChild(aviso(a))); pop.hidden = !(grupoRiel[k] || []).length;
    if (!(grupoRiel[k] || []).length) abiertoRiel = null;
    document.querySelectorAll(".ae-rail__btn").forEach(x => x.classList.toggle("is-active", x === boton));
  }
  function cerrarRiel() { abiertoRiel = null; $("rail-pop").hidden = true; document.querySelectorAll(".ae-rail__btn").forEach(x => x.classList.remove("is-active")); }

  /* ---------- incidentes ---------- */
  let lista_incidentes = [], tacticas = [], filtro = null, ultimaCarga = 0, elegido = null, cargando = false;
  const agrupar = (hall) => { const g = []; hall.forEach(x => { const u = g[g.length - 1]; if (u && u.titulo === x.titulo && u.tecnica === x.tecnica) { u.n++; u.fin = x.fecha; if (x.usuario) u.usuarios.add(x.usuario); } else g.push({ titulo: x.titulo, tecnica: x.tecnica, tactica: x.tactica, ini: x.fecha, fin: x.fecha, n: 1, usuarios: new Set(x.usuario ? [x.usuario] : []) }); }); return g; };
  function tira(inc, clase) {
    const t = h("div", { class: `ae-strip ${clase || ""}`, role: "img", "aria-label": `Etapas con actividad: ${inc.tacticas.length} de 15${inc.tacticas.length ? ": " + inc.tacticas_en_orden.map(x => tacES(x).toLowerCase()).join(", ") : ""}` });
    tacticas.forEach(x => t.appendChild(h("i", { class: inc.tacticas.includes(x.id) ? "is-on" : "", title: tacES(x.id, x.nombre) })));
    return t;
  }
  function actividad(inc) { const g = agrupar(inc.hallazgos); return g.length === 1 && inc.n_hallazgos > 1 ? `×${inc.n_hallazgos}, ${inc.usuarios.length} cuenta${inc.usuarios.length === 1 ? "" : "s"}` : `${inc.n_hallazgos} evento${inc.n_hallazgos === 1 ? "" : "s"}`; }
  function fila(inc) {
    const quien = [...inc.ips, ...inc.usuarios].slice(0, 3).join(" · ");
    return h("a", { href: `#i/${inc.id}`, class: `ae-row lvl-${LVL[inc.nivel]}${elegido === inc.id ? " is-selected" : ""}`, "data-id": inc.id },
      h("span", { class: "ae-row__risk" }, rd(inc.riesgo)),
      h("div", { class: "ae-row__main" },
        h("div", { class: "ae-row__tags" }, h("span", { class: "ae-level" }, PALABRA[inc.nivel]),
          inc.tacticas.length >= 3 ? h("span", { class: "ae-flag" }, icono(ICONOS.cadena), "Posible cadena") : null, inc.demo ? h("span", { class: "ae-tag" }, "demo") : null),
        h("span", { class: "ae-row__title" }, inc.titulo), quien ? h("span", { class: "ae-row__who" }, quien) : null),
      tira(inc), h("div", { class: "ae-row__act" }, h("b", {}, actividad(inc)), h("span", {}, hace(inc.hasta))));
  }
  function pintarResumen() { $("resumen").textContent = ultimaCarga ? `${lista_incidentes.length} en la bandeja · actualizado ${Date.now() - ultimaCarga < 8000 ? "hace un momento" : `hace ${Math.round((Date.now() - ultimaCarga) / 1000)} s`}` : ""; }
  function pintarPanel() {
    const cuenta = Object.fromEntries(NIVELES.map(n => [n, lista_incidentes.filter(i => i.nivel === n).length]));
    const ov = $("overview"); ov.hidden = !lista_incidentes.length;
    const cont = $("contadores"); cont.textContent = "";
    NIVELES.forEach(n => { const b = h("button", { type: "button", class: `counter lvl-${LVL[n]}`, "data-n": cuenta[n], "aria-pressed": filtro === n ? "true" : "false", "aria-label": `${cuenta[n]} ${PALABRA[n].toLowerCase()}${filtro === n ? ", filtro activo" : ""}` }, h("b", {}, cuenta[n]), h("span", { class: "ae-level" }, PALABRA[n])); b.addEventListener("click", () => { filtro = filtro === n ? null : n; pintarPanel(); }); cont.appendChild(b); });
    const por = tacticas.map(t => ({ t, c: lista_incidentes.filter(i => i.tacticas.includes(t.id)).length })), max = Math.max(...por.map(x => x.c), 0), barras = $("barras"); barras.textContent = "";
    por.forEach(x => { const i = h("i", { class: x.c === 0 ? "is-0" : x.c === max ? "is-max" : "", title: `${tacES(x.t.id, x.t.nombre)}: ${x.c} incidente${x.c === 1 ? "" : "s"}` }); i.style.height = (x.c === 0 ? 6 : Math.round(14 + 34 * x.c / max)) + "px"; barras.appendChild(i); });
    barras.setAttribute("aria-label", "Incidentes por etapa del ataque: " + por.filter(x => x.c).map(x => `${tacES(x.t.id, x.t.nombre)} ${x.c}`).join(", "));
    const top = por.find(x => x.c === max && max > 0); $("mas-activa").textContent = top ? `Más activa: ${tacES(top.t.id, top.t.nombre).toLowerCase()}` : "";
    const filas = $("filas"); filas.textContent = ""; const vis = lista_incidentes.filter(i => !filtro || i.nivel === filtro);
    vis.forEach(i => filas.appendChild(fila(i)));
    $("tablero").hidden = !vis.length;
    const vacio = $("vacio"); vacio.hidden = vis.length > 0; vacio.textContent = "";
    if (!vis.length) {
      if (filtro) { vacio.appendChild(h("strong", {}, `Sin incidentes de nivel ${PALABRA[filtro].toLowerCase()}`)); const b = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Mostrar todos"); b.addEventListener("click", () => { filtro = null; pintarPanel(); }); vacio.appendChild(b); }
      else { vacio.appendChild(curru("rest", 2, true)); vacio.appendChild(h("strong", {}, "Sin incidentes abiertos")); vacio.appendChild(h("span", { class: "ae-muted" }, "Wazuh no ha enviado hallazgos nuevos todavía.")); const b = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Actualizar"); b.addEventListener("click", () => cargar()); vacio.appendChild(b); }
    }
    pintarResumen(); pintarCompacta(vis); titularChat(); pintarVacio();
  }
  function pintarCompacta(vis) {
    const c = $("lista-compacta"); c.textContent = "";
    vis.forEach(i => c.appendChild(h("a", { href: `#i/${i.id}`, role: "listitem", class: `crow lvl-${LVL[i.nivel]}${elegido === i.id ? " is-selected" : ""}`, "data-id": i.id, "aria-current": elegido === i.id ? "true" : false },
      h("span", { class: "crow__risk" }, rd(i.riesgo)), h("span", { class: "crow__title" }, i.titulo))));
  }
  function titularChat() { const i = elegido && lista_incidentes.find(x => x.id === elegido); $("chat-titulo").textContent = i && shell.dataset.view === "incidente" ? `Preguntar sobre el ${rd(i.riesgo)}` : "Conversación con Curru"; }
  /* si hay más hallazgos que el límite de correlación, se dice (sin esto, los más antiguos desaparecerían sin explicación) */
  function avisoRecorte(texto) {
    let b = document.getElementById("aviso-recorte");
    if (!texto) { if (b) b.remove(); return; }
    if (!b) { b = h("div", { class: "ae-banner", id: "aviso-recorte", role: "status" }); const v = $("vacio"); v.parentNode.insertBefore(b, v); }
    b.textContent = texto;
  }
  async function cargar() {
    if (cargando) return; cargando = true;
    try { const r = await api("/incidentes?limite=200"); lista_incidentes = r.incidentes; tacticas = r.tacticas; avisoRecorte(r.aviso); ultimaCarga = Date.now(); pintarPanel(); pintarAvisos(); enrutar(); api("/avisos/parecidos").then(a => { parecidosAvisos = a.avisos || []; pintarAvisos(); pintarVacio(); }).catch(() => { /* sin avisos de parecidos: la bandeja sigue */ }); }
    catch (e) { const v = $("vacio"); v.hidden = false; v.textContent = ""; v.appendChild(h("div", { class: "ae-banner ae-banner--error", role: "alert" }, h("div", {}, h("strong", {}, "No pude cargar los incidentes. "), `${e.message}. Revisa que la API esté arriba y pulsa Actualizar.`))); }
    finally { cargando = false; }
  }
  $("refrescar").addEventListener("click", cargar);

  /* ---------- panel derecho ---------- */
  const detalle = $("detalle");
  function abrirDetalle(nodo) { detalle.textContent = ""; detalle.appendChild(nodo); detalle.scrollTop = 0; titularChat(); setView("incidente"); }
  function cerrarDetalle() { detalle.textContent = ""; elegido = null; try { history.replaceState(null, "", location.pathname + location.search); } catch (e) { /* sin historial */ } titularChat(); setView("bandeja", { desdeUsuario: true }); pintarPanel(); }
  const botonCerrar = () => {
    const c = h("button", { type: "button", class: "ae-link sheet__close" }, "Cerrar"), v = h("button", { type: "button", class: "ae-link sheet__back" }, "Volver a la lista");
    c.addEventListener("click", cerrarDetalle); v.addEventListener("click", cerrarDetalle);
    return h("div", { class: "sheet__bar" }, v, c);
  };

  /* ---------- grafo ---------- */
  function leyenda() { return h("ul", { class: "ae-legend" }, h("li", { class: "is-technique" }, "Técnica"), h("li", { class: "is-group" }, "Grupo"), h("li", { class: "is-software" }, "Software"), h("li", { class: "is-mitigation" }, "Mitigación"), h("li", { class: "is-edge" }, "Mitiga")); }
  function detalleNodo(cont, n, alContexto) {
    cont.hidden = false; cont.textContent = "";
    cont.appendChild(h("b", {}, n.nombre)); cont.appendChild(h("span", {}, h("span", { class: "ae-mono" }, n.id), ` · ${window.Grafo.TIPOS[n.tipo].toLowerCase()}`));
    if (n.puntaje) cont.appendChild(h("span", { class: "ae-muted" }, `Puntaje de la búsqueda: ${num(n.puntaje)}`));
    if (n.n) cont.appendChild(h("span", { class: "ae-muted" }, `Usa ${n.n} de las técnicas candidatas`));
    cont.appendChild(h("a", { href: window.Grafo.URL_MITRE(n), target: "_blank", rel: "noopener noreferrer" }, "Ver en MITRE ATT&CK"));
    if (n.tipo === "tecnica" && alContexto) { const b = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Ver el contexto de solo esta técnica"); b.addEventListener("click", () => alContexto(n)); cont.appendChild(b); }
  }
  function cajaGrafo() {
    const lienzo = h("div", { class: "graph" }), det = h("div", { class: "graph-detail" }), caja = h("div", { class: "graph-box" }, lienzo, leyenda(), det); det.hidden = true;
    const est = { ctl: null };
    const pintar = (cs, gr) => { const d = window.Grafo.datos(cs, gr); est.ctl = window.Grafo.dibujar(lienzo, d, (n) => { est.ctl.resaltar(n.id); detalleNodo(det, n, contexto); }); if (!gr) { det.hidden = false; det.textContent = "El grafo no está disponible ahora; solo muestro las técnicas."; } else det.hidden = true; };
    const contexto = async (n) => { try { const c = await api(`/contexto/${encodeURIComponent(n.id)}`); pintar([{ id: c.id, nombre: c.nombre, puntaje: null }], c.grafo); } catch (e) { det.hidden = false; det.textContent = `No pude cargar el contexto. ${e.message}.`; } };
    caja.pintar = pintar; caja.contexto = contexto; caja.resaltar = (id) => est.ctl && est.ctl.resaltar(id);
    return caja;
  }

  /* ---------- ficha del incidente ---------- */
  /* avisos del incidente: evidencia nueva tras un cierre previo, y hallazgos que repiten un mismo evento (solo texto: nada del servidor entra como HTML) */
  function avisosFicha(inc) {
    const caja = h("div", {});
    if (inc.evidencia_nueva > 0) caja.appendChild(h("div", { class: "ae-banner", role: "status" }, h("div", {}, h("strong", {}, "Se había cerrado y llegó evidencia nueva. "), `Antes acabó como «${RESULTADO[inc.caso_previo && inc.caso_previo.resultado] || (inc.caso_previo && inc.caso_previo.resultado) || "cerrado"}»; ahora tiene ${inc.evidencia_nueva} hallazgo${inc.evidencia_nueva === 1 ? "" : "s"} más. Revísalo de nuevo.`)));
    if (inc.duplicados > 0) caja.appendChild(h("p", { class: "ae-muted small" }, `${inc.duplicados} hallazgo${inc.duplicados === 1 ? " repite" : "s repiten"} un evento que ya estaba: se muestran, pero no suman al riesgo.`));
    return caja;
  }
  function ficha(inc) {
    const grupos = agrupar(inc.hallazgos), etapas = inc.tacticas_en_orden.map(t => { const x = inc.hallazgos.find(y => y.tactica === t) || {}; return { t, titulo: x.titulo || tacES(t), tec: x.tecnica }; });
    const cadena = h("ol", { class: "ae-chain" }, etapas.map(e => h("li", {}, h("div", {}, h("b", {}, e.titulo), h("small", {}, `${e.tec ? e.tec + " · " : ""}${tacES(e.t)}`)))));
    const lt = h("ol", { class: "ae-timeline" }); let abierta = false;
    const pintarLt = () => { lt.textContent = ""; grupos.slice(0, abierta ? grupos.length : 6).forEach(x => lt.appendChild(h("li", {}, h("time", {}, hora(x.ini)), h("span", {}, x.titulo, x.n > 1 ? h("span", { class: "ae-times" }, `×${x.n}${x.usuarios.size > 1 ? `, ${x.usuarios.size} cuentas` : ""}`) : null)))); };
    pintarLt();
    const d = inc.desglose, items = [["Severidad máxima de los hallazgos", d.severidad_maxima], ["Etapas encadenadas", d.etapas_extra], ["Repetición", d.repeticion], ["Fuerza bruta seguida de acceso", d.secuencia || 0]].filter((x, i) => i === 0 || x[1] > 0);
    const score = h("ul", { class: "ae-score" }, items.map(x => h("li", {}, h("span", {}, x[0]), h("span", {}, `+${num(x[1], 1)}`))), h("li", { class: "is-total" }, h("span", {}, "Riesgo (máximo 100)"), h("span", {}, rd(inc.riesgo))));
    const mas = h("div", { class: "sheet__more" }), preg = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Preguntar a Curru sobre este incidente");
    preg.addEventListener("click", () => analizarIncidente(inc, preg));
    const tec = (inc.hallazgos.slice().sort((a, b) => b.puntaje - a.puntaje).find(x => x.tecnica) || {}).tecnica;
    const grafoDiv = h("div"); let cg = null;
    if (tec) { const bg = h("button", { type: "button", class: "ae-link" }, "Ver el contexto en el grafo"); bg.addEventListener("click", async () => { if (cg) { grafoDiv.hidden = !grafoDiv.hidden; bg.textContent = grafoDiv.hidden ? "Ver el contexto en el grafo" : "Ocultar el grafo"; return; } cg = cajaGrafo(); grafoDiv.appendChild(cg); await cg.contexto({ id: tec }); bg.textContent = "Ocultar el grafo"; }); mas.appendChild(bg); }
    const sec = (titulo, nodo) => h("div", {}, h("h3", {}, titulo), nodo);
    const RES = { falso_positivo: "Falso positivo", confirmado: "Confirmado", mitigado: "Mitigado" };
    const parecidos = h("div", { class: "similar" }, h("p", { class: "ae-muted small" }, "Buscando casos cerrados parecidos…"));
    api(`/incidentes/${inc.id}/parecidos`).then(r => {
      parecidos.textContent = "";
      if (r.abstiene) { parecidos.appendChild(h("p", { class: "ae-muted small" }, r.motivo)); return; }
      const top = r.casos[0], veces = top.veces || 1, conf = (top.conteo || {}).confirmado || 0;       // se resume con el caso MÁS parecido (sumar varios diluye: ver docs)
      parecidos.appendChild(h("p", { class: "small" }, veces > 1 ? `El caso más parecido se vio ${veces} veces y ${conf} acabaron confirmados.` : `El caso más parecido ${conf ? "acabó confirmado" : "no acabó confirmado"}.`));
      const desglose = c => Object.entries(c.conteo || {}).map(([k, v]) => `${v} ${(RES[k] || k).toLowerCase()}`).join(", ");
      r.casos.forEach(c => parecidos.appendChild(h("div", { class: "similar__row" }, h("span", { class: "ae-mono similar__sim" }, `${Math.round(c.similitud * 100)} %`), h("div", {}, h("b", {}, (c.veces || 1) > 1 ? `Visto ${c.veces} veces` : (RES[c.resultado] || c.resultado)), h("span", { class: "ae-muted small" }, ` · ${(c.veces || 1) > 1 ? desglose(c) : c.titulo}`), h("small", { class: "ae-mono ae-muted" }, c.en_comun.slice(0, 4).map(f => f.replace(/^[a-z]+:/, "")).join(" · ")), c.nota ? h("small", { class: "ae-muted" }, c.nota) : null, (c.ejemplos || [])[0] ? (() => { const b = h("button", { type: "button", class: "ae-link ae-link--brand similar__open" }, "Abrir el caso"); b.addEventListener("click", () => abrirCaso(c.ejemplos[0])); return b; })() : null))));
      parecidos.appendChild(h("p", { class: "ae-muted small" }, r.aviso));
    }).catch(() => { parecidos.textContent = ""; parecidos.appendChild(h("p", { class: "ae-muted small" }, "No pude buscar casos parecidos ahora.")); });
    const cierre = h("div", { class: "close" }), bCerrar = h("button", { type: "button", class: "ae-link" }, "Cerrar este incidente");
    bCerrar.addEventListener("click", () => {
      bCerrar.hidden = true; cierre.appendChild(h("p", { class: "ae-muted small" }, "¿Cómo acabó? Queda guardado para reconocer casos parecidos."));
      const fila = h("div", { class: "close__opts" });
      Object.keys(RES).forEach(k => { const b = h("button", { type: "button", class: "ae-chip" }, RES[k]); b.addEventListener("click", async () => { fila.querySelectorAll("button").forEach(x => { x.disabled = true; }); try { await api(`/incidentes/${inc.id}/cerrar`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ resultado: k }) }); cerrarDetalle(); cargar(); } catch (e) { cierre.appendChild(h("p", { class: "ae-muted small" }, `No pude cerrarlo. ${e.message}.`)); fila.querySelectorAll("button").forEach(x => { x.disabled = false; }); } }); fila.appendChild(b); });
      cierre.appendChild(fila);
    });
    cierre.appendChild(bCerrar);
    const verTodos = grupos.length > 6 ? (() => { const b = h("button", { type: "button", class: "ae-link" }, `Ver los ${grupos.length} eventos`); b.addEventListener("click", () => { abierta = !abierta; b.textContent = abierta ? "Ver solo los 6 primeros" : `Ver los ${grupos.length} eventos`; pintarLt(); }); return b; })() : null;
    return h("section", { class: `ae-sheet lvl-${LVL[inc.nivel]}`, "aria-label": `Incidente ${rd(inc.riesgo)}` }, botonCerrar(), avisosFicha(inc),
      h("div", { class: "ae-sheet__top" }, h("span", { class: "ae-sheet__risk" }, rd(inc.riesgo)), h("div", {}, h("span", { class: "ae-level" }, PALABRA[inc.nivel]), inc.demo ? [" ", h("span", { class: "ae-tag" }, "demo")] : null, h("h2", { class: "ae-sheet__title" }, inc.titulo))),
      h("div", { class: "sheet__ask" }, preg),
      tira(inc, "ae-strip--lg"), etapas.length ? sec("Cadena de etapas", cadena) : null, sec("Línea de tiempo", h("div", {}, lt, verTodos)), sec("Cómo se calculó el riesgo", score), sec("Casos parecidos", parecidos), mas, grafoDiv, cierre);
  }
  /* ---------- caso pasado (ya cerrado) ---------- */
  const RESULTADO = { falso_positivo: "Falso positivo", confirmado: "Confirmado", mitigado: "Mitigado" };
  async function abrirCaso(id) {
    let c; try { c = await api(`/casos/${id}`); } catch (e) { abrirDetalle(h("section", { class: "ae-sheet" }, botonCerrar(), h("p", { class: "ae-muted" }, `No pude abrir el caso. ${e.message}.`))); return; }
    const lt = h("ol", { class: "ae-timeline" }); (c.hallazgos || []).forEach(x => lt.appendChild(h("li", {}, h("time", {}, hora(x.fecha)), h("span", {}, x.titulo, x.tecnica ? h("span", { class: "ae-times" }, x.tecnica) : null))));
    abrirDetalle(h("section", { class: "ae-sheet", "aria-label": "Caso pasado" }, botonCerrar(),
      h("div", {}, h("span", { class: "ae-tag" }, "Caso ya cerrado"), h("h2", { class: "ae-sheet__title" }, c.titulo), h("p", { class: "ae-muted small" }, `Acabó: ${RESULTADO[c.resultado] || c.resultado} · cerrado ${hace(c.cerrado)}${c.demo ? " · demo" : ""}`)),
      c.nota ? h("div", {}, h("h3", {}, "Nota del analista"), h("p", {}, c.nota)) : null,
      c.porque ? h("div", {}, h("h3", {}, "Qué pasó"), h("p", { class: "small" }, c.porque)) : null,
      h("div", {}, h("h3", {}, "Línea de tiempo"), lt)));
  }
  function abrirIncidente(inc) { elegido = inc.id; abrirDetalle(ficha(inc)); pintarPanel(); }
  function enrutar() { const m = location.hash.match(/^#i\/([0-9a-f]+)$/); if (!m) { if (!detalle.hidden && elegido) return; return; } const inc = lista_incidentes.find(x => x.id === m[1]); if (inc && elegido !== inc.id) abrirIncidente(inc); }
  addEventListener("hashchange", () => { if (!/^#i\//.test(location.hash) && elegido) { cerrarDetalle(); } else enrutar(); });

  /* ---------- respuesta a una consulta (panel derecho) ---------- */
  /* ---------- Curru (la mascota) y el chat vacío ---------- */
  const curru = (estado, px, deco, idle) => { const d = h("span", { class: "curru" }); if (window.AEGISCurru) window.AEGISCurru.render(d, { state: estado, px, decorative: !!deco, idle: idle !== false }); return d; };
  let tecnicaTema = null, curruVacio = null, curruActual = null, curruAterrizaje = Promise.resolve(), firmaVacio = "";
  const ocultarVacio = () => { const c = $("chat-vacio"); c.hidden = true; c.textContent = ""; curruVacio = null; firmaVacio = ""; };
  const guardarUltima = (texto) => { try { localStorage.setItem("aegis-ultima", JSON.stringify({ texto: texto.slice(0, 200), t: new Date().toISOString() })); } catch (e) { /* sin almacenamiento */ } };
  const leerUltima = () => { try { return JSON.parse(localStorage.getItem("aegis-ultima") || "null"); } catch (e) { return null; } };
  /* Curru acompaña SOLO la última respuesta: nace en la franja del chat vacío, vuela a cada respuesta nueva, piensa mientras Curru escribe y se pone feliz (o descansa si salió sin modelo) */
  function empezarRespuesta(textoPensando) {
    const slot = h("div", { class: "ae-msg__curru" }), msg = h("div", { class: "ae-msg ae-msg--aegis" }, textoPensando ? h("span", { class: "pensando ae-muted" }, textoPensando) : null);
    hilo.appendChild(h("div", { class: "ae-msg-row" }, slot, msg)); bajar();
    const origen = curruActual && curruActual.isConnected ? curruActual : curruVacio;               // se mide ANTES de ocultar el chat vacío
    curruAterrizaje = new Promise(res => {                                                        // el vuelo dura 1 a 2 s: una respuesta instantánea no debe cortarlo
      const s = window.AEGISCurru ? window.AEGISCurru.fly(origen, slot, { state: "think", px: 2, decorative: true, onLand: res }) : null;
      if (!s || !s.classList.contains("is-volando")) res();                                      // sin vuelo (movimiento reducido o sin origen): no hay nada que esperar
    });
    curruActual = slot; ocultarVacio(); $("anuncio").textContent = "Curru está buscando…"; return msg;
  }
  function terminarRespuesta(sinLlm) {
    if (!window.AEGISCurru || !curruActual) return; $("anuncio").textContent = "";
    const slot = curruActual;
    curruAterrizaje.then(() => {
      if (slot !== curruActual || !slot.isConnected) return;                                      // ya llegó otra consulta: Curru se fue a la nueva
      window.AEGISCurru.render(slot, { state: sinLlm ? "rest" : "watch", px: 2, idle: false, decorative: true });
      if (!sinLlm) window.AEGISCurru.react(slot, "feliz");
    });
  }
  function agregarAegis(nodos) { const m = empezarRespuesta(""); [].concat(nodos).forEach(n => { if (n) m.appendChild(n); }); terminarRespuesta(false); return m; }
  async function preguntarTecnica(t) {
    ocultarVacio(); hilo.appendChild(h("div", { class: "ae-msg ae-msg--user" }, `¿Qué mitiga ${t}?`));
    const resp = empezarRespuesta("Reviso el grafo");
    try {
      const d = await api(`/contexto/${encodeURIComponent(t)}`), g = d.grafo; resp.textContent = "";
      resp.appendChild(h("p", {}, h("b", {}, `${d.id} ${d.nombre}`)));
      if (!g) { resp.appendChild(h("p", {}, "No tengo el grafo disponible ahora.")); terminarRespuesta(true); return; }
      resp.appendChild(h("p", {}, g.mitigaciones.length ? `Mitigaciones: ${g.mitigaciones.map(m => `${m.nombre} (${m.id})`).join(", ")}.` : "No encontré mitigaciones directas para esta técnica."));
      const gr = g.actores.filter(a => a.tipo === "grupo").slice(0, 4); if (gr.length) resp.appendChild(h("p", { class: "ae-muted small" }, `La han usado, entre otros: ${gr.map(a => a.nombre).join(", ")}. Es contexto, no una atribución.`));
      terminarRespuesta(false);
    } catch (e) { resp.textContent = ""; resp.appendChild(h("div", { class: "ae-banner ae-banner--error", role: "alert" }, h("div", {}, h("strong", {}, "No pude consultar el grafo. "), `${e.message}.`))); terminarRespuesta(true); }
    bajar();
  }
  function resumenTurno() {
    ocultarVacio(); hilo.appendChild(h("div", { class: "ae-msg ae-msg--user" }, "Resume lo que va del turno"));
    const L = lista_incidentes, n = (k) => L.filter(i => i.nivel === k).length, top = L[0], cadenas = L.filter(i => i.tacticas.length >= 3).length;
    const por = tacticas.map(t => ({ t, c: L.filter(i => i.tacticas.includes(t.id)).length })).sort((a, b) => b.c - a.c)[0];
    const m = agregarAegis([h("p", {}, `Hay ${L.length} incidentes abiertos: ${n("critico")} críticos, ${n("alto")} altos, ${n("medio")} medios y ${n("bajo")} bajos.`),
      top ? h("p", {}, `El de mayor riesgo es el ${rd(top.riesgo)}: ${top.titulo}.`) : null, h("p", {}, `${cadenas} tienen una posible cadena (3 etapas o más)${por && por.c ? `; la etapa más activa es ${tacES(por.t.id, por.t.nombre).toLowerCase()}` : ""}.`),
      parecidosAvisos.length ? h("p", {}, `${parecidosAvisos.length} se parecen a un caso ya cerrado.`) : null, h("p", { class: "ae-muted small" }, "Resumen hecho con los incidentes que ves en la lista; no es un veredicto.")]);
    if (top) { const b = h("button", { type: "button", class: "ae-link ae-link--brand" }, `Abrir el ${rd(top.riesgo)}`); b.addEventListener("click", () => { location.hash = `#i/${top.id}`; }); m.appendChild(b); }
  }
  function pintarVacio() {
    const cont = $("chat-vacio"); if (hilo.children.length) { cont.hidden = true; return; }
    cont.hidden = false;
    const L = lista_incidentes, hay = L.length > 0, pasos = [];
    if (hay) {
      const urg = L.filter(i => i.riesgo >= 85 && i.tacticas.length >= 3).sort((a, b) => String(b.hasta).localeCompare(String(a.hasta)))[0];
      if (urg) pasos.push({ tipo: "urgent", kind: "Urgente", q: `Analiza el ${rd(urg.riesgo)}: ${urg.titulo.length > 38 ? urg.titulo.slice(0, 38) + "…" : urg.titulo}`, why: `Del aviso ${hace(urg.hasta)}`, fn: () => analizarIncidente(urg) });
      const pa = parecidosAvisos.slice().sort((a, b) => b.caso.similitud - a.caso.similitud)[0], pi = pa && L.find(x => x.id === pa.incidente_id);
      if (pa && pi) pasos.push({ tipo: "past", kind: "Parecido", q: `Compara el ${rd(pi.riesgo)} con un caso anterior`, why: `Similitud ${Math.round(pa.caso.similitud * 100)} %`, fn: () => ((pa.caso.ejemplos || [])[0] ? abrirCaso(pa.caso.ejemplos[0]) : analizarIncidente(pi)) });
      const cuenta = {}; L.forEach(i => new Set(i.hallazgos.map(x => x.tecnica).filter(Boolean)).forEach(t => { cuenta[t] = (cuenta[t] || 0) + 1; }));
      const tt = Object.entries(cuenta).sort((a, b) => b[1] - a[1])[0];
      if (tt) pasos.push({ tipo: "technique", kind: "Técnica del turno", q: `¿Qué mitiga ${tt[0]}?`, why: `Aparece en ${tt[1]} ${tt[1] === 1 ? "incidente" : "incidentes"}`, fn: () => preguntarTecnica(tt[0]) });
      pasos.push({ tipo: "", kind: "Turno", q: "Resume lo que va del turno", why: `${L.length} abiertos, ${L.filter(i => i.nivel === "critico").length} críticos`, fn: resumenTurno });
    } else CHIPS.forEach(([e, t]) => pasos.push({ tipo: "", kind: "Ejemplo", q: e, why: "Búsqueda de ejemplo", fn: () => { if (shell.dataset.view === "bandeja") setView("conversacion"); consultar(t); } }));
    const ult = leerUltima(), firma = JSON.stringify([hay, pasos.map(p => [p.kind, p.q, p.why]), ult && ult.texto]);
    if (firma === firmaVacio && cont.children.length) return;       // sin cambios: no se vuelve a dibujar (Curru reiniciaría su "al aparecer" con cada actualización)
    firmaVacio = firma; cont.textContent = "";
    curruVacio = h("div", { class: "ae-chat-empty__stage" });                  // su área: ahí camina, nunca sobre el texto
    if (window.AEGISCurru) window.AEGISCurru.render(curruVacio, { state: hay ? "watch" : "rest", px: 5, idle: false });   // sin personalidad todavía: empieza cuando el chat se ve (setView)
    curruVacio.addEventListener("pointerenter", () => window.AEGISCurru && window.AEGISCurru.react(curruVacio, "saludo"));
    cont.appendChild(h("div", { class: "ae-chat-empty" },
      curruVacio, h("div", { class: "ae-chat-empty__hello" }, h("div", {}, h("h2", {}, hay ? "Hola, soy Curru. Vigilo el turno contigo." : "Hola, soy Curru. Todo tranquilo por ahora."), h("p", {}, "Cuéntame qué viste o pregúntame por un incidente. Te digo qué técnicas encajan y por qué."))),
      h("div", {}, h("span", { class: "ae-chat-empty__label" }, hay ? "Para empezar, desde lo que pasa ahora" : "Para empezar"),
        h("div", { class: "ae-starters" }, pasos.map(p => { const b = h("button", { type: "button", class: `ae-starter${p.tipo ? " ae-starter--" + p.tipo : ""}` }, h("span", { class: "ae-starter__kind" }, p.kind), h("span", { class: "ae-starter__q" }, p.q), h("span", { class: "ae-starter__why" }, p.why)); b.addEventListener("click", p.fn); return b; }))),
      h("div", {}, h("span", { class: "ae-chat-empty__label" }, "O describe algo que viste"),
        h("div", { class: "ae-templates" }, ["Vi muchos logins fallidos desde ___", "Un programa de Office lanzó ___", "Un usuario cambió su rol a ___"].map(t => { const b = h("button", { type: "button", class: "ae-template" }, t); b.addEventListener("click", () => { const ta = $("entrada"), i = t.indexOf("___"); ta.value = t; ta.focus(); ta.setSelectionRange(i, i + 3); }); return b; }))),
      ult ? (() => { const a = h("button", { type: "button", class: "ae-link" }, `Retomar: «${ult.texto.length > 46 ? ult.texto.slice(0, 46) + "…" : ult.texto}», ${hace(ult.t)}`); a.addEventListener("click", () => { $("entrada").value = ult.texto; $("entrada").focus(); }); return a; })() : null));
  }
  const nivelCand = (p, max) => (p >= max * 0.93 ? "alta" : p >= max * 0.8 ? "media" : "baja");      // relativo a la mejor candidata: 0,50 contra 0,44 casi no se distinguen
  function bloqueCandidatas(r) {
    const c = r.candidatas, max = Math.max(...c.map(x => x.puntaje), 0.0001); let todas = false, cg = null; const lista = h("div", { class: "cands" }), filas = [];
    const pintar = () => { lista.textContent = ""; filas.length = 0; c.slice(0, todas ? 10 : 3).forEach(x => {
      const barra = h("div", { class: "ae-bar", role: "meter", "aria-valuemin": "0", "aria-valuemax": "1", "aria-valuenow": x.puntaje.toFixed(2), "aria-label": "Puntaje" }, h("span")); barra.firstChild.style.width = Math.round(x.puntaje / max * 100) + "%";
      const b = h("button", { type: "button", class: "ae-cand" }, h("div", { class: "ae-cand__head" }, h("span", { class: "ae-cand__id" }, x.id), h("span", { class: "ae-cand__name" }, x.nombre), h("span", { class: "ae-cand__score", title: `Puntaje ${num(x.puntaje)} (relativo a las demás candidatas)` }, nivelCand(x.puntaje, max))), barra,
        (x.tacticas || []).length ? h("p", { class: "ae-cand__why" }, `Táctica: ${x.tacticas.map(t => tacES(null, t)).join(", ")}`) : null);
      b.addEventListener("click", () => { filas.forEach(f => f.removeAttribute("aria-current")); b.setAttribute("aria-current", "true"); if (cg) cg.resaltar(x.id); });
      filas.push(b); lista.appendChild(b); }); };
    pintar();
    const mas = h("div", { class: "sheet__more" }), bMas = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Ver las 10"), bG = h("button", { type: "button", class: "ae-link" }, "Ver el contexto en el grafo"), grafoDiv = h("div");
    bMas.addEventListener("click", () => { todas = !todas; bMas.textContent = todas ? "Ver solo las 3 primeras" : "Ver las 10"; pintar(); });
    bG.addEventListener("click", () => { if (cg) { grafoDiv.hidden = !grafoDiv.hidden; bG.textContent = grafoDiv.hidden ? "Ver el contexto en el grafo" : "Ocultar el grafo"; return; } cg = cajaGrafo(); grafoDiv.appendChild(cg); cg.pintar(c, r.grafo); bG.textContent = "Ocultar el grafo"; });
    mas.appendChild(bMas); mas.appendChild(bG);
    return h("div", { class: "cands-block" }, h("p", { class: "ae-muted small" }, "Son candidatas ordenadas por parecido, no un veredicto."), lista, mas, grafoDiv);
  }
  const hilo = $("hilo"); let ocupado = false, sesion = null, bannerLlm = false, ultima = null;
  const bajar = () => { const s = $("scroll-chat"); s.scrollTop = s.scrollHeight; };
  /* ---------- análisis del incidente para el analista (por hallazgo, no todo el incidente como un solo texto) ---------- */
  const PRIORIDAD_LVL = { alta: "critical", media: "medium", baja: "low" };
  /* Cadena CORTA (<= 6 pasos): lista numerada. LARGA: una fila de etapas con su conteo y el detalle de cada etapa a un clic; la lista completa, a otro. */
  function pasoLi(p) { return h("li", {}, h("div", {}, h("b", {}, p.titulo, p.veces > 1 ? h("span", { class: "ae-times" }, `×${p.veces}`) : null),
    h("small", {}, `${p.hora} · ${tacES(p.tactica, p.tactica_nombre)}${p.tecnica ? ` · ${p.tecnica}${p.tecnica_nombre ? " " + p.tecnica_nombre : ""}` : " · sin técnica asignada"}`, p.origen === "sugerida" ? h("span", { class: "ae-tag analysis__tag" }, "sugerida") : null))); }
  function bloqueCadena(a) {
    const completa = () => h("ol", { class: "ae-chain" }, a.cadena.map(pasoLi));
    if (a.cadena.length <= 6 || !(a.etapas || []).length) return completa();
    const raiz = h("div", { class: "chain-compact" }), chips = h("div", { class: "stage-chips", role: "group", "aria-label": "Etapas del ataque" }), detalle = h("div", { class: "stage-detail", hidden: true }), todo = h("div", { hidden: true });
    let abierta = -1, botones = [];
    const mostrar = (i) => {
      botones.forEach((b, k) => b.setAttribute("aria-expanded", String(k === i && abierta !== i)));
      if (abierta === i) { abierta = -1; detalle.hidden = true; return; }
      abierta = i; const e = a.etapas[i]; detalle.hidden = false; detalle.textContent = "";
      detalle.appendChild(h("b", {}, `${tacES(e.tactica, e.tactica_nombre)}: ${e.eventos} ${e.eventos === 1 ? "evento" : "eventos"} en ${e.pasos} ${e.pasos === 1 ? "paso" : "pasos"}${e.usuarios ? `, ${e.usuarios} ${e.usuarios === 1 ? "cuenta" : "cuentas"}` : ""}`));
      detalle.appendChild(h("span", { class: "ae-muted" }, e.desde === e.hasta ? e.desde : `${e.desde} a ${e.hasta}`));
      e.tecnicas.forEach(t => detalle.appendChild(h("span", { class: "ae-mono small" }, `${t.id}${t.nombre ? " " + t.nombre : ""} ×${t.n}`)));
      const ver = h("button", { type: "button", class: "ae-link" }, `Ver ${e.pasos === 1 ? "el paso" : `los ${e.pasos} pasos`}`), lista = h("ul", { class: "stage-steps", hidden: true });
      e.lista.forEach(p => lista.appendChild(h("li", {}, h("time", { class: "ae-mono" }, p.hora), h("span", {}, p.titulo, p.veces > 1 ? h("span", { class: "ae-times" }, `×${p.veces}`) : null, p.detalle ? h("span", { class: "step-detail ae-mono" }, p.detalle) : null))));
      if (e.lista_recortada) lista.appendChild(h("li", { class: "ae-muted" }, "…y más pasos de esta etapa"));
      ver.addEventListener("click", () => { lista.hidden = !lista.hidden; ver.textContent = lista.hidden ? `Ver ${e.pasos === 1 ? "el paso" : `los ${e.pasos} pasos`}` : "Ocultar los pasos"; });
      if (e.pasos > 1) detalle.appendChild(ver); detalle.appendChild(lista);
    };
    a.etapas.forEach((e, i) => { const b = h("button", { type: "button", class: "stage-chip", "aria-expanded": "false", title: `${e.pasos} pasos, ${e.eventos} eventos` }, h("span", { class: "stage-chip__n" }, i + 1), tacES(e.tactica, e.tactica_nombre), h("span", { class: "stage-chip__c" }, `×${e.eventos}`)); b.addEventListener("click", () => mostrar(i)); botones.push(b); chips.appendChild(b); });
    const verTodo = h("button", { type: "button", class: "ae-link" }, `Ver los ${a.cadena.length} pasos en orden`);
    verTodo.addEventListener("click", () => { todo.hidden = !todo.hidden; if (!todo.childNodes.length) todo.appendChild(completa()); verTodo.textContent = todo.hidden ? `Ver los ${a.cadena.length} pasos en orden` : "Ocultar la lista"; });
    raiz.append(h("p", { class: "small ae-muted" }, a.resumen_cadena), chips, detalle, verTodo, todo); return raiz;
  }
  function mensajeAnalisis(a) {
    const lista = (items, clase) => h("ul", { class: `analysis__list ${clase || ""}` }, items.map(x => h("li", {}, x)));
    const cadena = bloqueCadena(a);
    const ahora = a.acciones.filter(x => x.urgencia === 1).map(x => x.texto), luego = a.acciones.filter(x => x.urgencia > 1).map(x => x.texto), c = a.contexto || {};
    return h("div", { class: `analysis lvl-${PRIORIDAD_LVL[a.prioridad] || "medium"}` },
      h("p", { class: `analysis__summary lvl-${PRIORIDAD_LVL[a.prioridad] || "medium"}` }, h("b", {}, a.resumen), h("span", { class: "ae-muted small" }, ` Motivo: ${a.razon_prioridad}.`)),
      h("h3", {}, "Cadena"), cadena,
      h("h3", {}, "Qué hacer ahora"), lista(ahora.concat(luego)),
      a.buscar.length ? h("h3", {}, "Qué más buscar") : null, a.buscar.length ? lista(a.buscar) : null,
      (c.grupos || []).length || (c.mitigaciones || []).length ? h("h3", {}, "Contexto") : null,
      (c.grupos || []).length ? h("p", { class: "small" }, `Patrón consistente con ${c.grupos.map(g => `${g.nombre} (${g.id})`).join(", ")}. `, h("span", { class: "ae-muted" }, c.aviso_grupos)) : null,
      (c.mitigaciones || []).length ? h("p", { class: "small" }, `Para prevenir después: ${c.mitigaciones.map(m => `${m.nombre} (${m.id})`).join(", ")}. `, h("span", { class: "ae-muted" }, c.aviso_mitigaciones)) : null,
      h("p", { class: "ae-muted small" }, a.aviso));
  }
  async function analizarIncidente(inc, boton) {
    if (ocupado) return; ocupado = true; if (boton) boton.disabled = true;
    hilo.appendChild(h("div", { class: "ae-msg ae-msg--user" }, `Analiza el incidente: ${inc.titulo}`));
    const resp = empezarRespuesta("Reviso cada hallazgo y armo la cadena");
    try { const a = await api(`/incidentes/${inc.id}/analisis`); resp.textContent = ""; resp.appendChild(mensajeAnalisis(a)); terminarRespuesta(false); }
    catch (e) { resp.textContent = ""; resp.appendChild(h("div", { class: "ae-banner ae-banner--error", role: "alert" }, h("div", {}, h("strong", {}, "No pude analizar el incidente. "), `${e.message}.`))); terminarRespuesta(true); }
    finally { ocupado = false; if (boton) boton.disabled = false; bajar(); }
  }
  /* texto del modelo con **negritas** sin mostrar los asteriscos (solo nodos de texto: nada del servidor entra como HTML) */
  const textoRico = (s) => { const sp = h("span", {}); String(s).split(/\*\*(.+?)\*\*/g).forEach((t, i) => { if (t) sp.appendChild(i % 2 ? h("b", {}, t) : document.createTextNode(t)); }); return sp; };
  const histChat = [];
  /* respuesta del chat libre: párrafos, listas con guiones, cursiva y negrita (solo nodos de texto: nada del servidor entra como HTML) */
  const enLinea = (t) => { const sp = document.createDocumentFragment(); t.split(/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*)/g).forEach(x => { if (!x) return; if (x.startsWith("**")) sp.appendChild(h("b", {}, x.slice(2, -2))); else if (x.length > 2 && x.startsWith("*") && x.endsWith("*")) sp.appendChild(h("i", {}, x.slice(1, -1))); else sp.appendChild(document.createTextNode(x)); }); return sp; };
  function textoChat(s) {
    const cont = h("div", { class: "ae-prosa" });
    const trozos = String(s);
    let ul = null;
    trozos.split(/\n+/).map(l => l.trim()).filter(Boolean).forEach(l => {
      if (/^[-•]\s+/.test(l)) { if (!ul) { ul = h("ul", {}); cont.appendChild(ul); } ul.appendChild(h("li", {}, enLinea(l.replace(/^[-•]\s+/, "")))); }
      else { ul = null; cont.appendChild(h("p", {}, enLinea(l))); }
    });
    return cont;
  }
  /* barra al pie de cada respuesta: copiar el texto y, en el chat libre, regenerarla */
  function barraRespuesta(texto, regenerar) {
    const boton = (trazos, etiqueta, alClick) => { const b = h("button", { type: "button", class: "ae-act", "aria-label": etiqueta }, icono(trazos), h("span", {}, etiqueta)); b.addEventListener("click", () => alClick(b)); return b; };
    const barra = h("div", { class: "ae-acts", role: "group", "aria-label": "Acciones de la respuesta" });
    barra.appendChild(boton(["M9 9h11v11H9z", "M5 15V5h10"], "Copiar", async (b) => {
      try { await navigator.clipboard.writeText(texto); } catch (e) { const t = h("textarea", {}); t.value = texto; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); } catch (e2) { /* sin portapapeles */ } t.remove(); }
      const sp = b.querySelector("span"); sp.textContent = "Copiado"; b.classList.add("is-hecho"); setTimeout(() => { sp.textContent = "Copiar"; b.classList.remove("is-hecho"); }, 1600);
    }));
    if (regenerar) barra.appendChild(boton(["M20 12a8 8 0 1 1-2.5-5.8", "M20 4v5h-5"], "Regenerar", (b) => { b.disabled = true; regenerar(); }));
    return barra;
  }
  async function consultar(texto, forzar) {
    if (ocupado || !texto.trim()) return;
    ocupado = true; $("enviar").disabled = true;
    hilo.appendChild(h("div", { class: "ae-msg ae-msg--user" }, forzar ? `Buscar de todos modos: ${texto}` : texto));
    const enChat = document.getElementById("modo-chat").getAttribute("aria-pressed") === "true";
    guardarUltima(texto); const resp = empezarRespuesta(enChat ? "Pienso la respuesta" : "Busco técnicas y reviso el grafo");
    try {
      if (enChat) {
        const r = await api("/conversar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ consulta: texto, sesion_id: sesion, historial: histChat.slice(-6) }) });
        sesion = r.sesion_id || sesion; histChat.push({ rol: "operador", texto }, { rol: "curru", texto: r.respuesta });
        resp.textContent = ""; resp.appendChild(textoChat(r.respuesta)); resp.appendChild(barraRespuesta(r.respuesta, () => { histChat.splice(-2); consultar(texto); })); terminarRespuesta(false); return;
      }
      const r = await api("/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ consulta: texto, k: 10, sesion_id: sesion, forzar: !!forzar, tecnica_contexto: tecnicaTema || undefined }) });
      sesion = r.sesion_id || sesion; ultima = r; tecnicaTema = r.tecnica || (r.candidatas && r.candidatas[0] ? r.candidatas[0].id : tecnicaTema); resp.textContent = ""; resp.appendChild(textoRico(r.respuesta)); resp.appendChild(barraRespuesta(r.respuesta));
      if (r.puede_forzar) { const b = h("button", { type: "button", class: "ae-link ae-link--brand" }, "Buscar de todos modos"); b.addEventListener("click", () => { b.disabled = true; consultar(texto, true); }); resp.appendChild(b); }
      if (r.confianza === "baja") resp.appendChild(h("span", { class: "ae-msg__meta" }, r.aviso_confianza));
      if (r.modo === "sin-llm") { resp.appendChild(h("span", { class: "ae-msg__meta" }, "Resumen automático · sin modelo de lenguaje")); if (!bannerLlm) { bannerLlm = true; hilo.insertBefore(h("div", { class: "ae-banner ae-banner--warn", role: "status" }, curru("rest", 1, true), h("div", {}, h("strong", {}, "Sin modelo de lenguaje. "), `Te muestro un resumen automático${r.aviso ? ` (${r.aviso.toLowerCase()})` : ""}. Las técnicas y el grafo no cambian.`)), resp.previousSibling); } }
      if (r.candidatas && r.candidatas.length) resp.appendChild(bloqueCandidatas(r));
      terminarRespuesta(r.modo === "sin-llm");
    } catch (e) { resp.textContent = ""; resp.appendChild(h("div", { class: "ae-banner ae-banner--error", role: "alert" }, h("div", {}, h("strong", {}, "No pude consultar. "), `${e.message}. Revisa que el servicio esté arriba y vuelve a pulsar Consultar.`))); terminarRespuesta(true); }
    finally { ocupado = false; crecer(); bajar(); }
  }
  $("form").addEventListener("submit", (ev) => { ev.preventDefault(); const t = $("entrada").value; if (!t.trim()) return; $("entrada").value = ""; cerrarSug(); if (shell.dataset.view === "bandeja") setView("conversacion"); consultar(t); });
  const CHIPS = [["Spray contra varias cuentas", "Muchos intentos fallidos de login desde una misma IP contra varias cuentas distintas"], ["Usuario nuevo tras sudo", "Una cuenta usó sudo y creó un usuario nuevo en el servidor"], ["Macro que lanza PowerShell", "winword.exe lanzó powershell con un comando codificado que descarga y ejecuta un script"]];
  CHIPS.forEach(([e, t]) => { const b = h("button", { type: "button", class: "ae-chip" }, e); b.addEventListener("click", () => { $("entrada").value = t; $("entrada").focus(); }); $("chips").appendChild(b); });
  /* el campo crece con el texto hasta 168 px (por CSSOM, sin estilos en línea) y luego hace scroll */
  const crecer = () => {
    const ta = $("entrada"); ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, 168) + "px";
    $("caja").classList.toggle("is-multiline", ta.scrollHeight > 34);
    $("enviar").disabled = ocupado || !ta.value.trim();
  };
  $("entrada").addEventListener("input", crecer);
  /* despierta el buscador (la GPU se apaga tras 5 min sin uso y tardar en volver ~15 s) en cuanto el analista enfoca el campo; el servidor ignora el aviso si ya esta caliente */
  let calentado = 0; $("entrada").addEventListener("focus", () => { if (Date.now() - calentado < 60000) return; calentado = Date.now(); fetch("/calentar", { method: "POST" }).catch(() => {}); });
  document.addEventListener("click", () => setTimeout(crecer, 0)); /* plantillas, chips y sugerencias rellenan el campo por código */
  crecer();
  $("form").addEventListener("submit", () => setTimeout(crecer, 0));
  $("entrada").addEventListener("keydown", (ev) => {
    if (sugAbierta()) { if (ev.key === "ArrowDown") { ev.preventDefault(); moverSug(1); return; } if (ev.key === "ArrowUp") { ev.preventDefault(); moverSug(-1); return; }
      if ((ev.key === "Tab" || ev.key === "Enter") && sugActiva >= 0) { ev.preventDefault(); elegirSug(sugActiva); return; } if (ev.key === "Escape") { ev.stopPropagation(); cerrarSug(); return; } }
    if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); $("form").requestSubmit(); }
  });

  /* ---------- autocompletado (Trie de aegis.ds en el servidor) ---------- */
  let sugDatos = [], sugActiva = -1, sugTimer = null, sugSeq = 0; const contSug = $("sugerencias");
  const sugAbierta = () => !contSug.hidden;
  function cerrarSug() { contSug.hidden = true; contSug.textContent = ""; sugDatos = []; sugActiva = -1; }
  function moverSug(d) { sugActiva = (sugActiva + d + sugDatos.length) % sugDatos.length; [...contSug.children].forEach((c, i) => c.setAttribute("aria-selected", String(i === sugActiva))); }
  function fragmento() { const ta = $("entrada"), antes = ta.value.slice(0, ta.selectionStart), m = antes.match(/([\p{L}\p{N}._-]{2,})$/u); return m ? { texto: m[1], inicio: antes.length - m[1].length, fin: ta.selectionStart } : null; }
  function elegirSug(i) { const s = sugDatos[i], f = fragmento(), ta = $("entrada"); if (!s || !f) return; ta.value = ta.value.slice(0, f.inicio) + s.texto + ta.value.slice(f.fin); ta.focus(); const p = f.inicio + s.texto.length; ta.setSelectionRange(p, p); cerrarSug(); }
  $("entrada").addEventListener("input", () => {
    clearTimeout(sugTimer); const f = fragmento(); if (!f) { cerrarSug(); return; }
    sugTimer = setTimeout(async () => { const mi = ++sugSeq; try {
      const r = await api(`/autocompletar?q=${encodeURIComponent(f.texto)}&limite=6`); if (mi !== sugSeq) return;
      sugDatos = r.sugerencias; contSug.textContent = ""; sugActiva = -1; if (!sugDatos.length) { contSug.hidden = true; return; }
      sugDatos.forEach((s, i) => { const o = h("div", { role: "option", "aria-selected": "false" }, h("span", {}, s.texto), h("small", {}, `${s.id} ${s.tipo}`)); o.addEventListener("mousedown", (ev) => { ev.preventDefault(); elegirSug(i); }); contSug.appendChild(o); });
      contSug.hidden = false; } catch (e) { cerrarSug(); } }, 180);
  });
  $("entrada").addEventListener("blur", () => setTimeout(cerrarSug, 120));

  /* ---------- Shell: vistas, bordes ajustables, riel (sin librerías) ---------- */
  const shell = $("shell"), AUTO_KEY = "aegis-auto-view", VARS = ["--u-avisos", "--u-lista", "--u-chat"];
  const autoVista = () => { try { return localStorage.getItem(AUTO_KEY) !== "off"; } catch (e) { return true; } };
  function anchosGuardados(v) { try { return JSON.parse(localStorage.getItem(`aegis-widths-${v}`) || "{}"); } catch (e) { return {}; } }
  function guardarAncho(v, k, px) { const a = anchosGuardados(v); a[k] = px; try { localStorage.setItem(`aegis-widths-${v}`, JSON.stringify(a)); } catch (e) { /* sin almacenamiento */ } }
  function aplicarAnchos(v) { VARS.forEach(k => shell.style.removeProperty(k)); const a = anchosGuardados(v); VARS.forEach(k => { if (a[k]) shell.style.setProperty(k, (a[k] + 8) + "px"); }); }
  /* el cuadro de consulta vive en los avisos (Bandeja) o en el chat (las demás vistas); se MUEVE el mismo nodo para no perder el texto escrito */
  function colocarComposer(v) { const destino = $(v === "bandeja" ? "slot-avisos" : "slot-chat"), caja = $("composer-box"); if (caja.parentNode !== destino) destino.appendChild(caja); }
  function setView(v, { desdeUsuario = false } = {}) {
    if (!desdeUsuario && !autoVista()) return;                       // el cambio automático se puede apagar
    if (shell.dataset.view === v) return;
    cerrarRiel(); shell.dataset.view = v; aplicarAnchos(v); colocarComposer(v); titularChat();
    document.querySelectorAll("#selector button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v === v)));
    if (v !== "bandeja" && curruVacio && curruVacio.isConnected && window.AEGISCurru) window.AEGISCurru.render(curruVacio, { state: curruVacio._curruState || "watch", px: 5 });   // el chat vacío aparece: ahora sí cuenta el "al aparecer" de Curru
    document.querySelectorAll(".ae-resizer").forEach(actualizarAria);
  }
  function limitesBorde(rz) {
    const k = rz.dataset.var, ancho = shell.clientWidth, v = shell.dataset.view, min = Number(rz.dataset.min);
    const otros = k === "--u-avisos" ? 480 : k === "--u-lista" ? 56 + (v === "incidente" ? 480 + 320 : 320) : 56 + 240 + 480;
    return [min, Math.max(min, ancho - otros - 48)];
  }
  function anchoActual(rz) {                                       // el objetivo fijado si existe (la medida va rezagada durante los 200 ms de la transición)
    const fijo = parseFloat(shell.style.getPropertyValue(rz.dataset.var)); if (!isNaN(fijo)) return Math.round(fijo - 8);
    const k = rz.dataset.var; const pane = k === "--u-chat" ? shell.querySelector(".ae-pane--chat") : rz.closest(".ae-pane"); return Math.round(pane.getBoundingClientRect().width); }
  function actualizarAria(rz) { const [mn, mx] = limitesBorde(rz); rz.setAttribute("aria-valuemin", mn); rz.setAttribute("aria-valuemax", mx); rz.setAttribute("aria-valuenow", anchoActual(rz)); }
  function fijarAncho(rz, px, guardar) {
    const [mn, mx] = limitesBorde(rz), w = Math.round(Math.min(mx, Math.max(mn, px)));
    shell.style.setProperty(rz.dataset.var, (w + 8) + "px"); rz.setAttribute("aria-valuenow", w); if (guardar) guardarAncho(shell.dataset.view, rz.dataset.var, w);
  }
  function iniciarBordes() {
    document.querySelectorAll(".ae-resizer").forEach(rz => {
      const inv = rz.dataset.inv === "1"; let x0 = 0, w0 = 0;
      actualizarAria(rz);
      rz.addEventListener("pointerdown", (e) => { try { rz.setPointerCapture(e.pointerId); } catch (x) { /* puntero sintético o ya liberado */ } rz.classList.add("is-dragging"); x0 = e.clientX; w0 = anchoActual(rz); e.preventDefault(); });
      rz.addEventListener("pointermove", (e) => { if (!rz.classList.contains("is-dragging")) return; fijarAncho(rz, w0 + (inv ? -1 : 1) * (e.clientX - x0), false); });
      const soltar = (e) => { if (!rz.classList.contains("is-dragging")) return; rz.classList.remove("is-dragging"); try { rz.releasePointerCapture(e.pointerId); } catch (x) { /* ya soltado */ } fijarAncho(rz, anchoActual(rz), true); };
      rz.addEventListener("pointerup", soltar); rz.addEventListener("pointercancel", soltar);
      rz.addEventListener("dblclick", () => { shell.style.removeProperty(rz.dataset.var); const a = anchosGuardados(shell.dataset.view); delete a[rz.dataset.var]; try { localStorage.setItem(`aegis-widths-${shell.dataset.view}`, JSON.stringify(a)); } catch (e) { /* sin almacenamiento */ } actualizarAria(rz); });
      rz.addEventListener("keydown", (e) => {
        const paso = e.shiftKey ? 24 : 8, signo = inv ? -1 : 1;
        if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); fijarAncho(rz, anchoActual(rz) + signo * (e.key === "ArrowRight" ? paso : -paso), true); }
        else if (e.key === "Enter") { e.preventDefault(); const [mn] = limitesBorde(rz); fijarAncho(rz, anchoActual(rz) > mn + 4 ? mn : 340, true); }          // pliega al mínimo o vuelve a un ancho normal
      });
    });
    addEventListener("resize", () => document.querySelectorAll(".ae-resizer").forEach(actualizarAria));
  }
  /* Gesto del borde inferior: con el mouse en la franja de abajo, en el 18 % izquierdo (Bandeja) o derecho (Conversación), una barrita se llena en ~0,9 s y entonces cambia la vista.
     Salir de la franja cancela. Hay que mantenerlo a propósito (no es un clic ni un simple paso del mouse). La barra se llena por CSSOM (progreso, no decoración: sigue con movimiento reducido). */
  const DWELL_MS = 900, DWELL_ALTO = 32, DWELL_ANCHO = 0.18;
  function iniciarBordeInferior() {
    const cajas = { izq: $("dwell-izq"), der: $("dwell-der") }, destino = { izq: "bandeja", der: "conversacion" };
    let zona = null, t0 = 0, raf = 0, bloqueado = false;
    const barra = (z) => cajas[z].querySelector("i");
    function parar() { if (raf) cancelAnimationFrame(raf); raf = 0; ["izq", "der"].forEach(z => { cajas[z].classList.remove("is-on"); barra(z).style.width = "0%"; }); }
    function paso(z) {
      const p = Math.min(1, (performance.now() - t0) / DWELL_MS); barra(z).style.width = Math.round(p * 100) + "%";
      if (p < 1) { raf = requestAnimationFrame(() => paso(z)); return; }
      raf = 0; bloqueado = true; setView(destino[z], { desdeUsuario: true }); parar();
    }
    function zonaDe(e) { if (innerWidth <= 760 || e.clientY < innerHeight - DWELL_ALTO) return null; return e.clientX <= innerWidth * DWELL_ANCHO ? "izq" : e.clientX >= innerWidth * (1 - DWELL_ANCHO) ? "der" : null; }
    document.addEventListener("mousemove", (e) => {
      const z = zonaDe(e); if (z === zona) return;
      parar(); zona = z; if (!z) { bloqueado = false; return; }                       // fuera de la franja: se puede volver a intentar
      if (bloqueado || shell.dataset.view === destino[z]) return;                      // recién cambiado, o ya estás en esa vista
      cajas[z].classList.add("is-on"); t0 = performance.now(); raf = requestAnimationFrame(() => paso(z));
    });
    document.addEventListener("mouseleave", () => { parar(); zona = null; bloqueado = false; });
    document.addEventListener("mouseout", (e) => { if (!e.relatedTarget) { parar(); zona = null; bloqueado = false; } });
  }
  function iniciarShell() {
    document.querySelectorAll("#selector button").forEach(b => b.addEventListener("click", () => setView(b.dataset.v, { desdeUsuario: true })));
    const auto = $("auto-vista"); auto.checked = autoVista(); auto.addEventListener("change", () => { try { localStorage.setItem(AUTO_KEY, auto.checked ? "on" : "off"); } catch (e) { /* sin almacenamiento */ } });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { if (abiertoRiel) { cerrarRiel(); return; } setView("bandeja", { desdeUsuario: true }); return; }          // Esc siempre vuelve a Bandeja
      const campo = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || "");
      if (!campo && shell.dataset.view === "incidente" && (e.key === "ArrowDown" || e.key === "ArrowUp")) {          // flechas: siguiente o anterior incidente
        const vis = lista_incidentes.filter(i => !filtro || i.nivel === filtro), k = vis.findIndex(i => i.id === elegido), n = vis[k + (e.key === "ArrowDown" ? 1 : -1)];
        if (n) { e.preventDefault(); location.hash = `#i/${n.id}`; }
      }
    });
    document.addEventListener("click", (e) => { if (abiertoRiel && !e.target.closest("#rail-pop") && !e.target.closest(".ae-rail")) cerrarRiel(); });
    // clic en un incidente cuya dirección (#i/id) ya es la actual (volviste a Bandeja y lo eliges otra vez): el navegador no avisa de ningún cambio, así que se abre directamente
    document.addEventListener("click", (e) => {
      const a = e.target.closest('a[href^="#i/"]'); if (!a || location.hash !== a.getAttribute("href")) return;
      const inc = lista_incidentes.find(x => x.id === a.getAttribute("href").slice(3)); if (!inc) return; e.preventDefault(); abrirIncidente(inc);
    });
    iniciarBordeInferior();
    colocarComposer(shell.dataset.view); iniciarBordes();
  }
  /* ganchos para la consulta asistida (asistida.js): abrir un incidente, preguntar en el chat y alternar entre escribir y describir con preguntas */
  window.AEGIS_UI = {
    abrirPorId(id) { const inc = lista_incidentes.find(x => String(x.id) === String(id)); if (!inc) return false; setView("incidente", { desdeUsuario: true }); abrirIncidente(inc); return true; },
    preguntar(texto) { window.AEGIS_UI.modoTexto(); if (shell.dataset.view === "bandeja") setView("conversacion", { desdeUsuario: true }); consultar(texto); },
    modoTexto() { const b = document.getElementById("modo-escribir"); if (b) b.click(); },
    nivelCss: (n) => LVL[n] || "low",
  };
  turno(); iniciarShell(); setInterval(turno, 30000); setInterval(pintarResumen, 5000); setInterval(cargar, 30000);
  estadoServicios(); cargar();
})();
