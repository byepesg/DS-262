/* Grafo de contexto: tecnicas candidatas, actores (grupos y software) que las usan y mitigaciones.
   SVG + simulacion de fuerzas propia, sin librerias. El color identifica el tipo y la FORMA tambien (circulo, rombo, cuadrado, triangulo),
   asi que nada depende solo del color. Todo el texto entra con textContent (nunca innerHTML). */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const TIPOS = { tecnica: "Técnica", grupo: "Grupo", software: "Software", mitigacion: "Mitigación" };
  const el = (n, a = {}) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); return e; };
  const corto = (s, n = 26) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

  function forma(tipo, r) {
    if (tipo === "tecnica") return el("circle", { class: "forma", r });
    if (tipo === "grupo") return el("path", { class: "forma", d: `M0 ${-r * 1.25} L${r * 1.25} 0 L0 ${r * 1.25} L${-r * 1.25} 0 Z` });
    if (tipo === "software") return el("rect", { class: "forma", x: -r, y: -r, width: r * 2, height: r * 2, rx: 2 });
    return el("path", { class: "forma", d: `M0 ${-r * 1.2} L${r * 1.2} ${r} L${-r * 1.2} ${r} Z` });
  }

  function datos(cands, g) {
    const nodos = [], aristas = [], ids = new Set();
    const maxP = Math.max(...cands.map(c => c.puntaje || 0), 0.0001);
    cands.slice(0, 5).forEach(c => { ids.add(c.id); nodos.push({ id: c.id, nombre: c.nombre, tipo: "tecnica", puntaje: c.puntaje, etiqueta: nodos.length < 3, r: c.puntaje ? 9 + 6 * (c.puntaje / maxP) : 12 }); });
    if (g) {
      (g.actores || []).slice(0, 8).forEach((a, i) => {
        nodos.push({ id: a.id, nombre: a.nombre, tipo: a.tipo === "software" ? "software" : "grupo", n: a.n, etiqueta: i < 3, r: 8 });
        (a.tecnicas || []).forEach(t => { if (ids.has(t)) aristas.push({ a: a.id, b: t, rel: "USES" }); });
      });
      const foco = ids.has(g.tecnica_principal) ? g.tecnica_principal : [...ids][0];
      (g.mitigaciones || []).slice(0, 4).forEach((m, i) => { nodos.push({ id: m.id, nombre: m.nombre, tipo: "mitigacion", etiqueta: i < 1, r: 8 }); aristas.push({ a: m.id, b: foco, rel: "MITIGATED_BY" }); });
    }
    return { nodos, aristas, alcance: g ? g.alcance_2_saltos : null };
  }

  function disponer(nodos, aristas, w, h) {
    const idx = new Map(nodos.map(n => [n.id, n]));
    const cx = w / 2, cy = h / 2, R = Math.min(w * 0.75, h * 1.35);
    const tec = nodos.filter(n => n.tipo === "tecnica"), otros = nodos.filter(n => n.tipo !== "tecnica");
    tec.forEach((n, i) => { const a = (i / Math.max(tec.length, 1)) * 2 * Math.PI; n.x = cx + Math.cos(a) * R * 0.2; n.y = cy + Math.sin(a) * R * 0.2; n.vx = n.vy = 0; });
    otros.forEach((n, i) => { const a = (i / Math.max(otros.length, 1)) * 2 * Math.PI + 0.4; n.x = cx + Math.cos(a) * R * 0.42; n.y = cy + Math.sin(a) * R * 0.42; n.vx = n.vy = 0; });
    const m = 46;
    for (let t = 0; t < 420; t++) {
      const enfriar = 1 - t / 420;
      for (let i = 0; i < nodos.length; i++) for (let j = i + 1; j < nodos.length; j++) {
        const a = nodos[i], b = nodos[j]; let dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy || 0.01; const d = Math.sqrt(d2);
        const f = (a.tipo === "tecnica" && b.tipo === "tecnica" ? 16000 : 7000) / d2; dx /= d; dy /= d; a.vx -= dx * f; a.vy -= dy * f; b.vx += dx * f; b.vy += dy * f;
      }
      aristas.forEach(e => {
        const a = idx.get(e.a), b = idx.get(e.b); if (!a || !b) return;
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 0.01, f = (d - 150) * 0.02;
        a.vx += (dx / d) * f; a.vy += (dy / d) * f; b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
      });
      nodos.forEach(n => {
        n.vx += (cx - n.x) * 0.0035; n.vy += (cy - n.y) * 0.0035;
        n.x = Math.min(w - m, Math.max(m, n.x + n.vx * 0.5 * enfriar)); n.y = Math.min(h - m, Math.max(m, n.y + n.vy * 0.5 * enfriar)); n.vx *= 0.6; n.vy *= 0.6;
      });
    }
    // estira el resultado para ocupar todo el lienzo (mas aire entre nodos, menos etiquetas encimadas)
    const xs = nodos.map(n => n.x), ys = nodos.map(n => n.y), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    nodos.forEach(n => { n.x = x1 > x0 ? m + ((n.x - x0) / (x1 - x0)) * (w - 2 * m) : cx; n.y = y1 > y0 ? m + ((n.y - y0) / (y1 - y0)) * (h - 2 * m - 12) : cy; });
  }

  function dibujar(cont, d, alElegir) {
    cont.textContent = "";
    const r = cont.getBoundingClientRect(), w = Math.max(r.width, 320), h = Math.max(r.height, 300);
    disponer(d.nodos, d.aristas, w, h);
    const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Grafo de técnicas, actores y mitigaciones" });
    const idx = new Map(d.nodos.map(n => [n.id, n]));
    const lineas = d.aristas.map(e => { const l = el("line", { class: "arista" + (e.rel === "MITIGATED_BY" ? " mitiga" : "") }); svg.appendChild(l); return [l, e]; });
    const grupos = new Map();
    const pintarAristas = () => lineas.forEach(([l, e]) => { const a = idx.get(e.a), b = idx.get(e.b); l.setAttribute("x1", a.x); l.setAttribute("y1", a.y); l.setAttribute("x2", b.x); l.setAttribute("y2", b.y); });
    d.nodos.forEach(n => {
      const g = el("g", { class: `nodo t-${n.tipo}`, tabindex: "0", role: "button", "aria-label": `${TIPOS[n.tipo]} ${n.id} ${n.nombre}`, transform: `translate(${n.x} ${n.y})` });
      g.appendChild(forma(n.tipo, n.r));
      if (n.etiqueta !== false) { const t = el("text", { x: 0, y: n.r + 14, "text-anchor": "middle" }); t.textContent = corto(n.nombre); g.appendChild(t); }      // solo lo importante lleva etiqueta; el resto, en el tooltip
      const tt = el("title"); tt.textContent = `${n.id} ${n.nombre}`; g.appendChild(tt);
      let mov = false;
      g.addEventListener("pointerdown", ev => {
        mov = false; g.setPointerCapture(ev.pointerId);
        const mover = e2 => {
          const b = svg.getBoundingClientRect(), k = w / b.width; mov = true;
          n.x = Math.min(w - 20, Math.max(20, (e2.clientX - b.left) * k)); n.y = Math.min(h - 20, Math.max(20, (e2.clientY - b.top) * k));
          g.setAttribute("transform", `translate(${n.x} ${n.y})`); pintarAristas();
        };
        const fin = () => { g.removeEventListener("pointermove", mover); g.removeEventListener("pointerup", fin); if (!mov) alElegir(n); };
        g.addEventListener("pointermove", mover); g.addEventListener("pointerup", fin);
      });
      g.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); alElegir(n); } });
      svg.appendChild(g); grupos.set(n.id, g);
    });
    pintarAristas(); cont.appendChild(svg);
    return {
      resaltar(id) {
        const vecinos = new Set([id]); d.aristas.forEach(e => { if (e.a === id) vecinos.add(e.b); if (e.b === id) vecinos.add(e.a); });
        grupos.forEach((g, k) => { g.classList.toggle("activo", k === id); g.classList.toggle("tenue", id != null && !vecinos.has(k)); });
      },
    };
  }

  function leyenda(ul) {
    ul.textContent = "";
    Object.keys(TIPOS).forEach(t => {
      const li = document.createElement("li"), s = el("svg", { viewBox: "-9 -9 18 18", class: `t-${t}`, "aria-hidden": "true" }); s.appendChild(forma(t, 6));
      li.appendChild(s); li.appendChild(document.createTextNode(TIPOS[t])); ul.appendChild(li);
    });
    const l = document.createElement("li"); l.textContent = "Línea punteada: mitigación de la técnica"; ul.appendChild(l);
  }

  const URL_MITRE = (n) => {
    if (n.tipo === "tecnica") return `https://attack.mitre.org/techniques/${n.id.replace(".", "/")}/`;
    return `https://attack.mitre.org/${n.tipo === "grupo" ? "groups" : n.tipo === "software" ? "software" : "mitigations"}/${n.id}/`;
  };
  window.Grafo = { datos, dibujar, leyenda, TIPOS, URL_MITRE };
})();
