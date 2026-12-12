# Shell

La estructura de la pantalla: cuatro áreas (avisos, lista, principal y chat) cuyos anchos cambian según la vista, sin quitarle el control al analista.

## Vistas
| Vista | Avisos | Lista | Principal | Chat | Cuándo |
|---|---|---|---|---|---|
| `bandeja` | 300 px, completos | amplia, el resto | — | solo el cuadro de consulta, dentro de avisos | al empezar; Esc |
| `incidente` | riel de 56 px | compacta, 280 px | ficha, el resto | 340 px, con el incidente como contexto | clic o Enter en una fila |
| `conversacion` | riel de 56 px | compacta, 280 px | — | el resto, lectura de 760 px como máximo | al enviar una consulta |

`<div class="ae-shell" data-view="bandeja">` con cuatro `.ae-pane`: `--avisos`, `--lista`, `--principal`, `--chat`.

## Que no sea invasivo (reglas)
1. **Solo cambia por una acción clara**: abrir un incidente o enviar una consulta. Escribir, enfocar el cuadro o pasar el mouse no cambia nada.
2. **Nunca cambia por datos que llegan.** Un aviso nuevo o urgente solo sube el contador del riel y se anuncia por `aria-live`. La pantalla no se mueve sola.
3. **No se pierde nada al cambiar**: la selección, el scroll de la lista y el hilo del chat se conservan.
4. **Transición de 200 ms o menos**; con `prefers-reduced-motion`, instantánea.
5. **Se puede apagar.** Ajuste «Cambiar de vista automáticamente», activo por defecto, guardado en `localStorage`. Apagado, solo el selector cambia la vista.
6. **Esc siempre vuelve a Bandeja.** El selector (`.ae-viewswitch`) permite ir a cualquier vista en cualquier momento.

## Bordes ajustables (`.ae-resizer`)
- Un `<button>` con `role="separator"`, `aria-orientation="vertical"`, `aria-valuenow`/`min`/`max` y `aria-label` («Ancho de la lista»), dentro del borde derecho de cada panel.
- En reposo es invisible; al pasar el mouse por el panel aparece en gris, y en jade al pasar sobre el borde, con foco o arrastrando.
- Arrastrar o usar las flechas (8 px; Mayús, 24 px). Enter pliega o despliega el panel. Doble clic restablece el ancho.
- El ancho se aplica con `shell.style.setProperty('--u-lista', '320px')` y se guarda **por vista** en `localStorage`.
- Mínimos: avisos 260, lista 240, principal 480, chat 320. Arrastrar nunca cierra un panel.

## Riel (`.ae-rail`)
Un botón por tipo de aviso con contador; los urgentes en `sev-critical`. Al pulsarlo se abre una lista flotante de avisos sobre la lista. La vista no cambia.

## Anchos menores
- **< 1100 px**: en `incidente` se ve solo la ficha, con «Volver a la lista»; en `conversacion`, solo el chat.
- **≤ 760 px**: una columna; el selector de vista sigue arriba.
