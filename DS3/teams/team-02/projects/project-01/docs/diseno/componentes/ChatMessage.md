# ChatMessage

Mensajes del hilo con AEGIS y el cuadro de consulta (`.ae-composer`). Curru acompaña siempre la última respuesta.

## Partes
- `.ae-msg--user`: lo que escribió el analista, alineado a la derecha sobre `surface-2`.
- `.ae-msg-row`: fila de una respuesta de AEGIS. Tiene una columna de 48 px para Curru y otra con `.ae-msg--aegis`, la respuesta sin burbuja, en texto corrido. Todas las respuestas llevan la columna, aunque esté vacía, para que el texto quede alineado.
- `.ae-msg__curru`: el lugar de Curru (48 × 40 px, `px: 2`). **Solo la última respuesta** lo tiene ocupado.
- `.ae-msg__meta`: notas como «Resumen automático · sin modelo de lenguaje».
- `.ae-composer`: el cuadro de consulta (ver abajo).

## Cuadro de consulta
**Un solo marco** con el campo y un botón compacto. Las pistas de teclado van **debajo, fuera del marco**, alineadas con el texto. El `textarea` no lleva borde, fondo ni foco propio; el foco se ve en el contenedor, con borde `brand-ink` y un anillo suave de 3 px `brand-soft`.

```html
<form class="ae-ask">
  <div class="ae-composer">
    <label for="q" class="ae-sr">Consulta</label>
    <textarea id="q" rows="1" placeholder="¿Viste algo más? Descríbelo…"></textarea>
    <button class="ae-btn ae-btn--sm" disabled>Consultar</button>
  </div>
  <div class="ae-composer__hint">
    <span><kbd class="ae-kbd">Enter</kbd>consultar</span>
    <span><kbd class="ae-kbd">Shift</kbd><kbd class="ae-kbd">Enter</kbd>nueva línea</span>
  </div>
</form>
```
- **El campo y el botón miden lo mismo** (32 px): con una línea quedan centrados. Con varias líneas, añade `.is-multiline` al `.ae-composer` y el botón baja con la última línea.
- **El botón es compacto** (`.ae-btn--sm`, 13 px de texto) y sigue siendo el único botón relleno de la pantalla. Está deshabilitado mientras el campo está vacío.
- **El campo** usa texto de 15 px y crece con el texto hasta 168 px; luego hace scroll. En el evento `input`: `ta.style.height = 'auto'; ta.style.height = ta.scrollHeight + 'px'; box.classList.toggle('is-multiline', ta.scrollHeight > 34)`.
- **Teclas:** Enter envía y Shift + Enter hace una nueva línea. Al enviar, vacía el campo y quita `.is-multiline`.
- **La pista de teclas** se muestra en el chat vacío y se quita cuando ya hay conversación.
- Si tu CSS global pone `outline` en todos los `:focus-visible`, `bundle.css` lo anula solo para este campo.

## Reglas
- El chat es secundario en Bandeja; en la vista Conversación tiene el centro, en una columna de lectura de 760 px como máximo.
- Respuestas cortas; lo rico (candidatas) va en `.ae-cand`.
