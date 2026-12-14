/* Consulta asistida: cuestionario guiado (tipo → preguntas → resultado) para comportamientos que el analista VIO y que ninguna alerta cubrió.
   Implementa el componente ConsultaAsistida del sistema de diseño (docs/diseno/componentes/ConsultaAsistida.md). Las preguntas y sus opciones llegan del servidor
   (GET /consulta-asistida/formulario): aquí no se codifica ninguna. Todo se inserta con createElement/textContent (lo escrito por el analista y las etiquetas del servidor nunca entran como HTML)
   y sin estilos en línea (la CSP los bloquea). */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const UI = () => window.AEGIS_UI || {};
  const body = $("wz-body"), curru = $("wz-curru"), form = $("wz");
  if (!body || !form) return;

  function h(tag, attrs, kids) {
    const el = document.createElement(tag);
    for (const k in (attrs || {})) { const v = attrs[k]; if (k === "text") el.textContent = v; else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v); }
    (kids || []).forEach((c) => { if (c) el.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return el;
  }
  const NS = "http://www.w3.org/2000/svg";
  function icono(trazos) { const s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.innerHTML = trazos; return s; }   /* trazos: constantes de este archivo, nunca datos */
  const ICONO = {
    ejecucion: '<path d="M4 17l6-6-6-6"/><path d="M12 19h8"/>', acceso: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><path d="M10 17l5-5-5-5"/><path d="M15 12H3"/>',
    persistencia: '<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    privilegios: '<path d="M12 3l7 4v5c0 4.5-3 8-7 9-4-1-7-4.5-7-9V7z"/><path d="M12 15V9"/><path d="M9 12l3-3 3 3"/>',
    archivos: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
    red: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18"/><path d="M12 3a14 14 0 0 0 0 18"/>',
    defensas: '<path d="M12 3l7 4v5c0 4.5-3 8-7 9-4-1-7-4.5-7-9V7z"/><path d="M4 4l16 16"/>', otro: '<circle cx="12" cy="12" r="9"/><path d="M8 12h.01M12 12h.01M16 12h.01"/>',
  };
  const CANDADO = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>';
  const MONO = new Set(["objeto", "linea_comando", "ruta", "ip", "equipo"]);                 /* campos de comandos, rutas y direcciones: tipografía mono */

  /* ---------- estado ---------- */
  let FORM = null, estado = { paso: 0, tipo: null, resp: {} }, ultimoResultado = null, ocupado = false, cuentaAtras = null;
  const C = () => window.AEGISCurru;
  const curruEstado = (e, reaccion) => { if (!C()) return; C().render(curru, { state: e, px: 2, idle: false, decorative: true }); if (reaccion) C().react(curru, reaccion); };

  /* ---------- conexión con el servidor ---------- */
  async function pedir(ruta, cuerpo) {
    let r;
    try { r = await fetch(ruta, cuerpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) } : undefined); }
    catch (e) { return { red: true }; }
    let datos = null; try { datos = await r.json(); } catch (e) { /* sin cuerpo */ }
    if (r.ok) return { datos };
    if (r.status === 429) return { limite: Math.max(5, Math.min(120, parseInt(r.headers.get("Retry-After") || "30", 10) || 30)) };
    if (r.status >= 500) return { red: true };
    return { error: (datos && typeof datos.detail === "string") ? datos.detail : "La consulta no es válida." };
  }
  function normalizar(f) {            /* el contrato del servidor → la forma que dibuja el componente */
    return { alcance: f.alcance || "", privacidad: f.privacidad || "", tipos: (f.tipos || []).map((t) => ({
      id: t.id, titulo: t.titulo, ayuda: t.ayuda || "",
      preguntas: (t.preguntas || []).map((q) => ({ id: q.id, etiqueta: q.etiqueta, ayuda: q.ayuda || "", obligatoria: !!q.obligatoria, max: q.max || 0,
        tipo: q.tipo === "multi" ? "varias" : q.tipo === "texto" ? "texto" : "unica", mono: MONO.has(q.id), opciones: (q.opciones || []).map((o) => [o.id, o.etiqueta]) })) })) };
  }
  async function cargarFormulario() {
    if (FORM) return true;
    const r = await pedir("/consulta-asistida/formulario");
    if (!r.datos) return false;
    FORM = normalizar(r.datos); $("wz-alcance").textContent = FORM.alcance; return true;
  }

  /* ---------- piezas ---------- */
  const tipoActual = () => FORM.tipos.find((t) => t.id === estado.tipo);
  const todasLasPreguntas = () => FORM.tipos.reduce((a, t) => a.concat(t.preguntas), []);
  const respondidas = () => Object.values(estado.resp).filter((v) => (Array.isArray(v) ? v.length : v && String(v).trim())).length;
  function paso(n) {
    estado.paso = n;
    [].forEach.call($("wz-steps").children, (li, i) => { if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current"); li.classList.toggle("is-done", i < n); });
  }
  const enfocarTitulo = () => { const t = body.querySelector(".ae-h2"); if (t) t.focus(); };
  const privacidad = (texto) => h("p", { class: "ae-privacy" }, [icono(CANDADO), h("span", { text: texto || FORM.privacidad })]);
  function banner(tipo, fuerte, resto, accion) {
    const d = h("div", {}, [h("strong", { text: fuerte }), " " + resto]);
    if (accion) d.appendChild(h("div", { class: "ae-banner__actions" }, [accion]));
    return h("div", { class: "ae-banner ae-banner--" + tipo, role: tipo === "error" ? "alert" : "status" }, [d]);
  }

  /* una pregunta, del tipo que diga el servidor */
  let contador, barra, botonEnviar;
  function pregunta(q, invalida) {
    const errId = "wz-err-" + q.id;
    if (q.tipo === "texto") {
      const inp = h("input", { class: "ae-input" + (q.mono ? " ae-input--mono" : ""), id: "wz-q-" + q.id, type: "text", maxlength: q.max || 400, autocomplete: "off", "aria-required": q.obligatoria ? "true" : false });
      inp.value = estado.resp[q.id] || "";
      inp.addEventListener("input", () => { estado.resp[q.id] = inp.value; refrescar(); });
      return h("div", { class: "ae-q" }, [h("label", { class: "ae-q__label", for: "wz-q-" + q.id }, [q.etiqueta, q.obligatoria ? h("span", { class: "ae-tag", text: "Obligatoria" }) : null]), inp, q.ayuda ? h("p", { class: "ae-q__help", text: q.ayuda }) : null]);
    }
    const varias = q.tipo === "varias";
    const fs = h("fieldset", { class: "ae-q" + (invalida ? " is-invalid" : ""), "aria-required": q.obligatoria ? "true" : false, "aria-describedby": invalida ? errId : false },
      [h("legend", {}, [q.etiqueta, q.obligatoria ? h("span", { class: "ae-tag", text: "Obligatoria" }) : null])]);
    if (q.ayuda) fs.appendChild(h("p", { class: "ae-q__help", text: q.ayuda }));
    const opts = h("div", { class: "ae-options" });
    q.opciones.forEach(([valor, etiqueta]) => {
      const cur = estado.resp[q.id], on = varias ? (cur || []).includes(valor) : cur === valor;
      const inp = h("input", { type: varias ? "checkbox" : "radio", name: "wz-" + q.id, value: valor, checked: on });
      inp.addEventListener("change", () => {
        if (varias) { const a = estado.resp[q.id] || []; estado.resp[q.id] = inp.checked ? a.concat(valor) : a.filter((x) => x !== valor); } else estado.resp[q.id] = valor;
        fs.classList.remove("is-invalid"); const e = fs.querySelector(".ae-field-error"); if (e) e.remove(); refrescar();
      });
      opts.appendChild(h("label", { class: "ae-choice" + (varias ? " ae-choice--multi" : "") }, [inp, h("span", { text: etiqueta })]));
    });
    fs.appendChild(opts);
    if (invalida) fs.appendChild(h("p", { class: "ae-field-error", id: errId, text: "Elige una opción para seguir." }));
    return fs;
  }

  /* ---------- paso 1: tipo ---------- */
  function paso1() {
    paso(0); body.replaceChildren(); curruEstado("watch");
    body.appendChild(h("div", {}, [h("h2", { class: "ae-h2", tabindex: "-1", text: "¿Qué tipo de comportamiento viste?" }), h("p", { class: "ae-lead", text: "Elige el que más se parezca. No necesitas saber ATT&CK: yo hago la traducción." })]));
    const fs = h("fieldset", { class: "ae-types" }, [h("legend", { class: "ae-sr", text: "Tipo de comportamiento" })]);
    FORM.tipos.forEach((t) => {
      const inp = h("input", { type: "radio", name: "wz-tipo", value: t.id, checked: estado.tipo === t.id });
      inp.addEventListener("change", () => { estado.tipo = t.id; paso2(); enfocarTitulo(); });
      fs.appendChild(h("label", { class: "ae-type" }, [inp, h("span", { class: "ae-type__icon" }, [icono(ICONO[t.id] || ICONO.otro)]),
        h("span", { class: "ae-type__text" }, [h("span", { class: "ae-type__title", text: t.titulo }), h("span", { class: "ae-type__help", text: t.ayuda })])]));
    });
    body.appendChild(fs); body.appendChild(h("div", { class: "ae-wizard__foot" }, [privacidad()]));
  }

  /* ---------- paso 2: preguntas ---------- */
  function paso2(op) {
    op = op || {}; paso(1); body.replaceChildren(); curruEstado("watch");
    const t = tipoActual(), qs = t.preguntas;
    body.appendChild(h("div", {}, [h("h2", { class: "ae-h2", tabindex: "-1", text: t.titulo }), h("p", { class: "ae-lead", text: "Responde lo que sepas. Con una sola respuesta ya puedo buscar; con más, afino." })]));
    if (op.banner) body.appendChild(op.banner);
    const lista = h("div", { class: "ae-qlist" });
    qs.forEach((q) => lista.appendChild(pregunta(q, op.invalida && q.obligatoria && !estado.resp[q.id])));
    body.appendChild(lista);
    barra = h("div", { class: "ae-answered__bar", "aria-hidden": "true" }); qs.forEach(() => barra.appendChild(h("i")));
    contador = h("span"); body.appendChild(h("div", { class: "ae-answered" }, [barra, contador]));
    const atras = h("button", { type: "button", class: "ae-link", text: "Atrás" }); atras.addEventListener("click", () => { paso1(); enfocarTitulo(); });
    botonEnviar = h("button", { type: "submit", class: "ae-btn", text: "Consultar" });
    body.appendChild(h("div", { class: "ae-wizard__foot" }, [privacidad(), h("div", { class: "ae-wizard__actions" }, [atras, botonEnviar])]));
    body.dataset.total = String(qs.length); refrescar();
    if (op.limite) arrancarCuenta(op.limite);
  }
  function refrescar() {
    if (!contador) return;
    const n = respondidas(), total = +body.dataset.total || 1;
    [].forEach.call(barra.children, (i, k) => i.classList.toggle("is-on", k < n));
    contador.textContent = `Respondiste ${n} de ${total} · más respuestas, más precisión`;
    if (!botonEnviar.dataset.espera) botonEnviar.disabled = n === 0 || ocupado;
  }
  function arrancarCuenta(seg) {
    clearTimeout(cuentaAtras); botonEnviar.dataset.espera = "1"; botonEnviar.disabled = true;
    (function tic() {
      if (!botonEnviar.isConnected) return;
      botonEnviar.textContent = `Consultar (${seg} s)`; const c = body.querySelector(".ae-countdown"); if (c) c.textContent = seg + " s";
      if (seg-- <= 0) { delete botonEnviar.dataset.espera; botonEnviar.textContent = "Consultar"; refrescar(); return; }
      cuentaAtras = setTimeout(tic, 1000);
    })();
  }

  /* ---------- enviar ---------- */
  function respuestasLimpias() {
    const o = {};
    for (const [k, v] of Object.entries(estado.resp)) { if (Array.isArray(v) ? v.length : v && String(v).trim()) o[k] = Array.isArray(v) ? v : String(v).trim(); }
    return o;
  }
  function cargando() {
    paso(2); body.replaceChildren(); curruEstado("think");
    body.appendChild(h("div", { "aria-live": "polite" }, [h("h2", { class: "ae-h2", tabindex: "-1", text: "Buscando técnicas…" }), h("p", { class: "ae-lead", text: "Comparo tus respuestas con ATT&CK. Tarda unos segundos." })]));
    const l = h("div", { "aria-busy": "true", class: "ae-hits" });
    for (let i = 0; i < 3; i++) l.appendChild(h("div", { class: "ae-hit" }, [h("span", { class: "ae-skel" }), h("span", { class: "ae-skel" })]));
    body.appendChild(l);
  }
  async function enviar() {
    if (ocupado || !estado.tipo) return;
    ocupado = true; cargando();
    const r = await pedir("/consulta-asistida", { tipo: estado.tipo, respuestas: respuestasLimpias() });
    ocupado = false;
    if (r.datos) return resultado(r.datos);
    if (r.limite) { const b = banner("warn", "Hiciste muchas consultas seguidas.", ""); b.firstChild.appendChild(document.createTextNode("Espera ")); b.firstChild.appendChild(h("span", { class: "ae-countdown", text: r.limite + " s" })); b.firstChild.appendChild(document.createTextNode(" y vuelve a intentarlo; tus respuestas siguen aquí.")); return paso2({ banner: b, limite: r.limite }); }
    if (r.error) { paso2({ banner: banner("error", "No pude usar tus respuestas.", r.error) }); const p = body.querySelector(".ae-q input"); if (p) p.focus(); return; }
    const reintentar = h("button", { type: "button", class: "ae-link ae-link--brand", text: "Reintentar" }); reintentar.addEventListener("click", () => { enviar(); });
    paso2({ banner: banner("error", "Sin conexión con Curru.", "Tus respuestas siguen aquí. Revisa la red o que la API esté arriba, y vuelve a intentarlo.", reintentar) });
  }
  form.addEventListener("submit", (e) => { e.preventDefault(); if (!FORM || !estado.tipo) return; const t = tipoActual(); if (t.preguntas.some((q) => q.obligatoria && !estado.resp[q.id])) { paso2({ invalida: true, banner: banner("error", "Falta una respuesta obligatoria.", "Respóndela y vuelve a consultar.") }); const p = body.querySelector(".ae-q.is-invalid input"); if (p) p.focus(); return; } enviar(); });

  /* ---------- paso 3: resultado ---------- */
  function vacio() {
    const mas = h("button", { type: "button", class: "ae-btn", text: "Responder más preguntas" }); mas.addEventListener("click", () => { paso2(); enfocarTitulo(); });
    const tipo = h("button", { type: "button", class: "ae-link", text: "Cambiar el tipo" }); tipo.addEventListener("click", () => { paso1(); enfocarTitulo(); });
    body.appendChild(h("div", { class: "ae-empty" }, [h("h2", { class: "ae-h2", tabindex: "-1", text: "No encontré técnicas que encajen" }), h("span", { class: "ae-muted", text: "Prueba a responder más preguntas: con dos o tres respuestas más suelo encontrar algo." }), h("div", { class: "ae-hit__actions" }, [mas, tipo])]));
    enfocarTitulo();
  }
  function tarjeta(c) {
    const por = h("ul", { class: "ae-why", "aria-label": "Por qué salió" }); (c.por_que || []).forEach((w) => por.appendChild(h("li", { text: w })));
    const tac = h("div", { class: "ae-tactics" }); (c.tacticas || []).forEach((t) => tac.appendChild(h("span", { class: "ae-tag", lang: "en", text: t })));
    const grafo = h("button", { type: "button", class: "ae-link ae-link--brand", text: "Ver en el grafo" }), mitiga = h("button", { type: "button", class: "ae-link", text: "Cómo se mitiga" });
    grafo.addEventListener("click", () => UI().preguntar && UI().preguntar(c.id)); mitiga.addEventListener("click", () => UI().preguntar && UI().preguntar(`¿Qué mitiga ${c.id}?`));
    const conf = ["alta", "media", "baja"].includes(c.confianza) ? c.confianza : "media";
    return h("li", { class: "ae-hit" }, [
      h("div", { class: "ae-hit__head" }, [h("span", { class: "ae-hit__id", text: c.id }), h("span", { class: "ae-hit__name", lang: "en", text: c.nombre }),
        h("span", { class: "ae-conf ae-conf--" + conf }, [h("span", { class: "ae-conf__bar", "aria-hidden": "true" }, [h("i"), h("i"), h("i")]), "Confianza " + conf])]),
      tac, por, h("div", { class: "ae-hit__actions" }, [grafo, mitiga])]);
  }
  function resultado(r) {
    ultimoResultado = r; paso(2); body.replaceChildren();
    if (r.aviso_alcance) $("wz-alcance").textContent = r.aviso_alcance;
    const cand = r.candidatas || [];
    if (!cand.length) { curruEstado("watch"); return vacio(); }
    curruEstado("watch", "feliz");
    const titulo = h("h2", { class: "ae-h2", tabindex: "-1", id: "wz-resultado", text: `Encontré ${cand.length} ${cand.length === 1 ? "técnica que encaja" : "técnicas que encajan"}` });
    body.appendChild(h("div", { "aria-live": "polite" }, [titulo, h("p", { class: "ae-lead", text: "De la más probable a la menos. Los nombres vienen de MITRE ATT&CK, en inglés." })]));
    const cambiar = h("button", { type: "button", class: "ae-link", text: "Cambiar respuestas" }); cambiar.addEventListener("click", () => { paso2(); enfocarTitulo(); });
    const resp = h("div", { class: "ae-answers" }, [h("span", { class: "ae-h3", text: "Por tus respuestas:" })]);
    (r.por_tus_respuestas || []).forEach((a) => resp.appendChild(h("span", { class: "ae-answer", text: a }))); resp.appendChild(cambiar); body.appendChild(resp);
    const ol = h("ol", { class: "ae-hits" }); cand.slice(0, 3).forEach((c) => ol.appendChild(tarjeta(c))); body.appendChild(ol);
    if (cand.length > 3) {
      const resto = cand.slice(3), verMas = h("button", { type: "button", class: "ae-link", text: `Ver las ${cand.length} técnicas` }); let abierto = false;
      verMas.addEventListener("click", () => { abierto = !abierto; if (abierto) resto.forEach((c) => ol.appendChild(tarjeta(c))); else while (ol.children.length > 3) ol.lastChild.remove(); verMas.textContent = abierto ? "Ver solo las 3 primeras" : `Ver las ${cand.length} técnicas`; });
      body.appendChild(verMas);
    }
    const rel = r.incidentes_relacionados || [];
    if (rel.length) {
      const ul = h("ul", { class: "ae-related" });
      rel.forEach((i) => {
        const a = h("a", { href: "#", class: "lvl-" + (UI().nivelCss ? UI().nivelCss(i.nivel) : "low") }, [h("span", { class: "ae-related__risk", text: String(Math.round(i.riesgo)) }),
          h("span", { class: "ae-related__text" }, [h("span", { class: "ae-related__title", text: i.titulo }), h("span", { class: "ae-related__why", text: i.motivo || "Ya hay un incidente con la misma cuenta, IP o equipo" })]), h("span", { class: "ae-related__go", text: "Abrir" })]);
        a.addEventListener("click", (e) => { e.preventDefault(); if (UI().abrirPorId) UI().abrirPorId(i.id); });
        ul.appendChild(h("li", {}, [a]));
      });
      body.appendChild(h("section", { class: "ae-qlist" }, [h("h3", { class: "ae-h3", text: "Ya hay algo abierto con esto" }), ul]));
    }
    const sig = r.preguntas_siguientes || [];
    if (sig.length) {
      const todas = todasLasPreguntas(), f = h("section", { class: "ae-followup" }, [h("div", {}, [h("h3", { class: "ae-h3", text: sig.length === 1 ? "Para afinar, una pregunta más" : "Para afinar, dos preguntas más" }), h("p", { class: "ae-q__help", text: "Si las respondes, vuelvo a buscar con más precisión." })])]);
      sig.slice(0, 2).forEach((p) => f.appendChild(pregunta(tipoActual().preguntas.find((x) => x.id === p.id) || todas.find((x) => x.id === p.id) || { id: p.id, etiqueta: p.etiqueta, tipo: "texto", opciones: [] })));
      const otra = h("button", { type: "submit", class: "ae-btn", text: "Volver a consultar" }), reiniciar = h("button", { type: "button", class: "ae-link", text: "Empezar de nuevo" });
      reiniciar.addEventListener("click", () => { estado = { paso: 0, tipo: null, resp: {} }; paso1(); enfocarTitulo(); });
      const al_chat = h("button", { type: "button", class: "ae-link", text: "Preguntar a Curru sobre esto" });
      al_chat.addEventListener("click", () => UI().preguntar && UI().preguntar(`Cuéntame más sobre ${cand[0].id} ${cand[0].nombre}: por qué encaja con lo que vi`));
      f.appendChild(h("div", { class: "ae-hit__actions" }, [otra, reiniciar, al_chat])); body.appendChild(f);
    } else {
      const reiniciar = h("button", { type: "button", class: "ae-link", text: "Empezar de nuevo" }), al_chat = h("button", { type: "button", class: "ae-link", text: "Preguntar a Curru sobre esto" });
      reiniciar.addEventListener("click", () => { estado = { paso: 0, tipo: null, resp: {} }; paso1(); enfocarTitulo(); });
      al_chat.addEventListener("click", () => UI().preguntar && UI().preguntar(`Cuéntame más sobre ${cand[0].id} ${cand[0].nombre}: por qué encaja con lo que vi`));
      body.appendChild(h("div", { class: "ae-hit__actions" }, [reiniciar, al_chat]));
    }
    titulo.focus();
  }

  /* ---------- interruptor «Escribir · Describir con preguntas» ---------- */
  const bEscribir = $("modo-escribir"), bPreguntas = $("modo-preguntas"), bChat = $("modo-chat");
  function modo(preguntas, chat = false) {
    bChat.setAttribute("aria-pressed", String(chat && !preguntas));
    bEscribir.setAttribute("aria-pressed", String(!preguntas && !chat)); bPreguntas.setAttribute("aria-pressed", String(preguntas));
    $("modo-texto").hidden = preguntas; form.hidden = !preguntas;
    const caja = $("composer-box"); if (caja) caja.hidden = preguntas;                       /* el cuadro de texto se va mientras se usa el cuestionario */
  }
  bChat.addEventListener("click", () => modo(false, true));
  bEscribir.addEventListener("click", () => modo(false));
  bPreguntas.addEventListener("click", async () => {
    modo(true);
    if (!FORM) {
      body.replaceChildren(h("p", { class: "ae-muted", text: "Cargando las preguntas…" }));
      if (!(await cargarFormulario())) {
        const reintentar = h("button", { type: "button", class: "ae-link ae-link--brand", text: "Reintentar" }); reintentar.addEventListener("click", () => bPreguntas.click());
        body.replaceChildren(banner("error", "No pude cargar las preguntas.", "Revisa que la API esté arriba y vuelve a intentarlo.", reintentar)); return;
      }
    }
    if (!estado.tipo) paso1(); else if (ultimoResultado && estado.paso === 2) resultado(ultimoResultado); else paso2();
    fetch("/calentar", { method: "POST" }).catch(() => {});                                   /* despierta el buscador mientras el analista responde */
  });
})();
