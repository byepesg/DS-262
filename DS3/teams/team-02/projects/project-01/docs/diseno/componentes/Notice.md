# Notice

Aviso proactivo de AEGIS: una fila compacta de 44 px que se despliega al pasar el mouse para mostrar la descripción y las acciones.

## Por qué compacta
Con tarjetas abiertas solo cabían dos o tres avisos en la columna. Plegadas caben unos diez, y el detalle sigue a un gesto.

## Anatomía de la fila (siempre visible)
1. `.ae-notice__icon` (24 px): tipo de aviso.
2. `.ae-urgent`: la palabra «Urgente», solo si la confianza es ≥ 0,85.
3. `.ae-notice__label`: **título corto** + `.ae-notice__who` con la entidad principal (IP o usuario). La entidad es obligatoria: dos «Posible cadena» seguidas tienen que distinguirse sin abrirlas. Se corta con puntos suspensivos.
4. `.ae-notice__meta`: riesgo del incidente (en mono, del color del nivel vía `lvl-*` en el `<li>`) y hace cuánto.

## Detalle (plegado)
`.ae-notice__more` contiene el texto, las acciones (una `ae-link--brand` + «Descartar») y la confianza. Se abre:
- con **hover**, solo en dispositivos con puntero (`@media (hover:hover)`), tras 120 ms para que no parpadee al barrer la lista con el mouse;
- con **foco** (`:focus-within`), para quien usa el teclado;
- con **clic o toque** en la fila: el JS alterna `.is-open` y `aria-expanded` en el botón. Así funciona en móvil.

La animación usa `grid-template-rows: 0fr → 1fr`; `prefers-reduced-motion` la apaga.

## HTML
```html
<ul class="ae-notices" aria-live="polite">
  <li class="ae-notice ae-notice--chain ae-notice--urgent lvl-critical">
    <button type="button" class="ae-notice__row" aria-expanded="false" aria-controls="n1">
      <span class="ae-notice__icon"><svg aria-hidden="true">…</svg></span>
      <span class="ae-urgent">Urgente</span>
      <span class="ae-notice__label"><span class="ae-notice__title">Posible cadena</span> <span class="ae-notice__who">· 10.20.0.106 · ana.diaz</span></span>
      <span class="ae-notice__meta"><span class="ae-notice__risk">100</span><span>2 min</span></span>
    </button>
    <div class="ae-notice__more" id="n1"><div><div class="ae-notice__inner">
      <p class="ae-notice__text">Veo 9 etapas distintas…</p>
      <div class="ae-notice__actions"><a class="ae-link ae-link--brand" href="#/incidentes/100">Abrir el 100</a><button type="button" class="ae-link">Descartar</button><span class="ae-notice__conf">confianza 0,94</span></div>
    </div></div></div>
  </li>
</ul>
<button type="button" class="ae-notices__more">Ver 4 avisos más</button>
```

## Tipos
- `.ae-notice--chain`: posible cadena en curso.
- `.ae-notice--past`: parecido a un incidente pasado (similitud vectorial). El título nombra el incidente: «Parecido a INC-0388».
- sin modificador: decisión de AEGIS que conviene explicar («Separé un cambio de rol»).

## Reglas
- Urgentes fijados arriba; el resto por hora, el más reciente primero. Se anuncian con `aria-live="assertive"` los urgentes y `polite` el resto.
- Títulos de 2 a 4 palabras; el texto largo va al detalle.
- Muestra unos 8 avisos y agrupa el resto en «Ver N avisos más».
- Nunca un borde lateral de color.
