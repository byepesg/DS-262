# Implementación

Notas para quien construye la interfaz (persona o Claude Code) en el repositorio de AEGIS.

## Restricciones

- **HTML, CSS y JS puros.** Sin React, sin CDN, sin librerías. La API sirve los estáticos.
- **CSP estricta: `style-src 'self'`.** Nada de atributos `style="…"` ni `<style>` en línea. Todo en hojas `.css` servidas por la API.
- **Valores dinámicos** (ancho de la barra de puntaje, por ejemplo): asígnalos con el CSSOM desde un `.js` propio, `el.style.width = '91%'` o `el.style.setProperty('--w', '91%')`. La CSP no bloquea el CSSOM; sí bloquea `setAttribute('style', …)` y los atributos en el HTML.
- **Fuentes**: Geist y Geist Mono (OFL), autoalojadas en woff2 con `@font-face` en tu CSS y `font-display: swap`.

## Archivos que copias de este sistema

1. **`tokens.css`**: variables de color por tema (`:root, [data-theme="dark"]` y `[data-theme="light"]`), espacio, radios, tamaños y familias (`--font-sans`, `--font-mono`). Lo genera la página a partir de `tokens.json`; descárgalo desde Archivos.
2. **`components/bundle.css`**: todos los componentes con prefijo `.ae-`. Ponle `class="ae-root"` al `<body>`.

Orden de carga: `fonts.css` → `tokens.css` → `bundle.css` → `app.css` (tu distribución).

## Tema claro y oscuro

- `<html data-theme="dark">` por defecto.
- Al cargar, lee `localStorage.getItem('aegis-theme')` y, si no hay nada, usa `matchMedia('(prefers-color-scheme: light)')`.
- El botón de tema cambia el atributo y guarda la elección. Su `aria-label` dice a qué tema cambia: «Cambiar a tema claro».
- Para evitar el destello, el script que fija el tema va en un archivo `.js` pequeño, cargado en `<head>` sin `defer`. Así cumple la CSP.

## Niveles de riesgo

```js
const nivel = r => r >= 85 ? 'critical' : r >= 60 ? 'high' : r >= 30 ? 'medium' : 'low';
const palabra = { critical: 'Crítico', high: 'Alto', medium: 'Medio', low: 'Bajo' };
```

Pon `class="lvl-<nivel>"` en el contenedor (fila, ficha o aviso). Así `--lvl` y `--lvl-soft` colorean el número, el punto, la palabra y la tira.

## Tira de tácticas

Quince `<i>` dentro de `.ae-strip`, en el orden de las tácticas de ATT&CK; `class="is-on"` en las etapas con actividad. Ponle al contenedor un `aria-label`: «Etapas con actividad: 3 de 15: escalada de privilegios, acceso a credenciales, recolección». Cada `<i>` lleva `title` con el nombre de la táctica.

## Accesibilidad

- Foco visible en todo lo interactivo (ya está en `bundle.css`, con `:focus-visible`).
- Botones y enlaces reales (`<button>`, `<a href>`); nada de `div` con `onclick`.
- Botones de solo icono con `aria-label`.
- Los avisos nuevos se anuncian en una región `aria-live="polite"`; los urgentes, en `aria-live="assertive"`.
- `prefers-reduced-motion` desactiva animaciones (incluido en `bundle.css`).
- El contraste de cada token de texto está verificado en los dos temas (≥ 4.5:1).

## Estructura HTML sugerida

```html
<body class="ae-root">
  <header class="topbar">…marca, turno, <ul class="ae-services">…</ul>, botón de tema…</header>
  <div class="layout">
    <aside class="assistant" aria-label="Avisos de AEGIS">
      <div class="notices" aria-live="polite">…<article class="ae-notice">…</article>…</div>
      <form class="ae-composer">…</form>
    </aside>
    <main class="incidents">…contadores, actividad por etapa, <a class="ae-row lvl-critical">…</a>…</main>
    <section class="ae-sheet lvl-critical" aria-label="Incidente 95" hidden>…</section>
  </div>
</body>
```

`.topbar`, `.layout`, `.assistant`, `.incidents` y `.notices` son de distribución: van en tu `app.css`. Usa los tamaños `--panel-assistant`, `--panel-incident` y `--topbar` de los tokens.

## Vistas y bordes ajustables

Ver el componente **Shell**. Resumen de implementación, sin librerías:

```js
const shell = document.querySelector('.ae-shell');
const auto = () => localStorage.getItem('aegis-auto-view') !== 'off';

function setView(v, {fromUser = false} = {}) {
  if (!fromUser && !auto()) return;          // el cambio automático se puede apagar
  shell.dataset.view = v;                    // la transición la hace el CSS
  restoreWidths(v);                          // anchos guardados de esa vista
  syncSwitch(v);                             // aria-pressed del selector
}
// Disparadores: solo acciones claras
rowEl.addEventListener('click', () => setView('incidente'));
composer.addEventListener('submit', () => setView('conversacion'));
document.addEventListener('keydown', e => { if (e.key === 'Escape') setView('bandeja', {fromUser: true}); });
switchBtn.addEventListener('click', () => setView(btn.dataset.v, {fromUser: true}));
// Los avisos nuevos NO llaman a setView: solo actualizan el contador del riel.
```

**Arrastre:** `pointerdown` en `.ae-resizer` con `setPointerCapture`; en `pointermove`, calcula el ancho, lo ajusta a los mínimos (avisos 260, lista 240, principal 480, chat 320) y aplica `shell.style.setProperty('--u-lista', w + 'px')`. Al soltar, guarda en `localStorage` con la clave `aegis-widths-<vista>`. Flechas: ±8 px (Mayús ±24). Doble clic: `removeProperty` para restablecer el ancho.

La transición de `grid-template-columns` es suave entre anchos en px; entre `1fr` y px el navegador puede saltar sin animar. Es aceptable, y con `prefers-reduced-motion` no hay animación.
