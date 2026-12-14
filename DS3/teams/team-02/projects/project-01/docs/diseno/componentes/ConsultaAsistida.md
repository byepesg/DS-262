# ConsultaAsistida

Cuestionario guiado para comportamientos que el analista **vio y que ninguna alerta cubrió**. Lleva a las técnicas de MITRE ATT&CK más probables sin que el analista tenga que saber ATT&CK.

No es para incidentes con alerta: esos se abren desde la bandeja. Por eso el aviso de alcance (`aviso_alcance`, texto del servidor) **siempre está visible** arriba.

## Dónde vive
En la vista **Conversación**, como alternativa al cuadro de texto. Arriba del chat va un interruptor `.ae-viewswitch` con «Escribir» y «Describir con preguntas»; con el segundo, el área del chat muestra `form.ae-wizard`. Curru acompaña en `.ae-wizard__curru` (`px: 2`): `watch` mientras responde, `think` mientras busca, `feliz` al mostrar el resultado.

## Flujo
1. **Tipo** (`.ae-types`): 8 tarjetas de radio (`label.ae-type` con `input[type=radio]`): ejecución, acceso, persistencia, privilegios, archivos, red, defensas y otro, cada una con título y una línea de ayuda. Elegir una pasa al paso 2, sin botón.
2. **Preguntas** (`.ae-qlist`): las preguntas del tipo elegido, **tal como las manda el servidor**; el front no las codifica.
   - Opción única: `fieldset.ae-q` + `legend` + `label.ae-choice > input[type=radio] + span`.
   - Varias opciones: igual, con `.ae-choice--multi` e `input[type=checkbox]`; el `fieldset` agrupa las casillas.
   - Texto corto: `div.ae-q` + `label.ae-q__label[for]` + `input.ae-input` (`.ae-input--mono` si es un comando o ruta).
   - Obligatoria: `<span class="ae-tag">Obligatoria</span>` en la etiqueta y `aria-required` en el grupo o campo. El resto son opcionales: **basta con UNA respuesta** para poder consultar.
   - `.ae-answered`: «Respondiste N de M · más respuestas, más precisión», con una barrita (`i.is-on` por respuesta).
   - Pie (`.ae-wizard__foot`): el aviso de privacidad (`aviso_privacidad`), «Atrás» y **«Consultar»**, el único botón relleno.
3. **Resultado:**
   - Título enfocable (`h2.ae-h2[tabindex=-1]`): «Encontré N técnicas que encajan». Al terminar, **mueve el foco aquí**.
   - `.ae-answers`: `por_tus_respuestas` como pastillas, con «Cambiar respuestas», que vuelve al paso 2 con todo marcado.
   - `ol.ae-hits` con un `li.ae-hit` por candidata: id (mono), **nombre en inglés con `lang="en"`**, `.ae-conf--alta|media|baja` (la palabra y 3 segmentos, **nunca decimales**), tácticas como `.ae-tag[lang=en]` y `ul.ae-why` con cada `por_que`. Se muestran 3 y «Ver las N técnicas» despliega el resto.
   - **Ya hay algo abierto con esto:** `ul.ae-related` con cada incidente relacionado. Es un enlace con `lvl-<nivel>`, el riesgo, el título, el motivo («Ya hay un incidente con esa cuenta / IP / equipo») y «Abrir el N». Abrirlo cambia a la vista Incidente.
   - **Para afinar** (`.ae-followup`, solo si hay `preguntas_siguientes`, de 0 a 2): se pintan con el mismo componente de pregunta, más «Volver a consultar» (botón relleno), «Empezar de nuevo» y «Preguntar a AEGIS sobre esto», que pasa el resultado al chat.

## Datos
**GET `/consulta-asistida/formulario`**, forma esperada (si el servidor usa otros nombres, cambia solo el mapeo):
```json
{ "aviso_alcance": "…", "aviso_privacidad": "…",
  "tipos": [ { "id": "ejecucion", "titulo": "Ejecución", "ayuda": "Un programa, script o comando que se ejecutó",
    "preguntas": [ { "id": "so", "etiqueta": "¿En qué sistema lo viste?", "tipo": "unica|varias|texto",
                     "obligatoria": true, "ayuda": "…", "placeholder": "…",
                     "opciones": [ { "valor": "windows", "etiqueta": "Windows" } ] } ] } ] }
```
Los íconos de las 8 tarjetas sí van en el front (por `id` de tipo); si llega un tipo desconocido, usa el ícono de «otro».

**POST `/consulta-asistida`** con `{ tipo, respuestas: { [id]: valor | [valores] | texto } }`. Respuesta:
| Campo | Dónde se ve |
|---|---|
| `candidatas[{id,nombre,confianza,tacticas,por_que[]}]` | `ol.ae-hits` (`confianza` → `alta`/`media`/`baja`; si llega número, el servidor debe traducirlo, el front no muestra decimales) |
| `por_tus_respuestas[]` | `.ae-answers` |
| `preguntas_siguientes[{id,etiqueta}]` | `.ae-followup`: busca el `id` en el formulario para pintar su tipo; si no está, usa una pregunta de texto con esa `etiqueta` |
| `incidentes_relacionados[{id,titulo,riesgo,nivel}]` | `ul.ae-related` |
| `aviso_alcance`, `aviso_privacidad` | `.ae-scope` y `.ae-privacy` (reemplazan los del formulario si cambian) |

Inserta todo con `textContent` o `createElement`, nunca concatenando HTML: las etiquetas vienen del servidor y lo escrito, del analista.

## Estados
| Estado | Qué se ve |
|---|---|
| Cargando | Curru en `think` + «Buscando técnicas…» + 3 `.ae-hit` con `.ae-skel`; `aria-busy` en la lista y «Consultar» deshabilitado |
| Sin resultados (`candidatas` vacío) | `.ae-empty` con Curru: «No encontré técnicas que encajen; prueba a responder más preguntas», y los botones «Responder más preguntas» (vuelve al paso 2) y «Cambiar el tipo» |
| Error de validación (400, o falta una obligatoria) | `.ae-banner--error` arriba («Falta una respuesta obligatoria…») + `.is-invalid` en la pregunta + `p.ae-field-error` enlazado con `aria-describedby`; el foco va a la primera pregunta con error |
| Demasiadas consultas (429) | `.ae-banner--warn`: «Hiciste muchas consultas seguidas. Espera N s…», y «Consultar (N s)» deshabilitado con cuenta regresiva (usa `Retry-After` si llega). Las respuestas se conservan |
| Sin conexión (red caída o 5xx) | `.ae-banner--error`: «Sin conexión con AEGIS. Tus respuestas siguen aquí…» + «Reintentar» |

Errores en tuteo, diciendo qué pasó y qué hacer, sin disculpas.

## Accesibilidad
- Cada pregunta tiene su etiqueta: `legend` en los grupos y `label[for]` en el texto. Las de varias opciones son un `fieldset` de casillas.
- Todo funciona con teclado: Tab entre grupos, flechas dentro de un grupo de radios y Espacio en las casillas. Las tarjetas de tipo son radios reales.
- Al cambiar de paso, el foco va al `h2` del paso nuevo; al terminar, al `h2` del resultado. El resultado se anuncia con `aria-live="polite"` («Encontré 3 técnicas»).
- `.ae-steps` marca el paso actual con `aria-current="step"`.
- Los nombres en inglés llevan `lang="en"` para que el lector los pronuncie bien.
- Con `prefers-reduced-motion`, Curru queda quieto y no hay transiciones.

## Móvil (≤ 560 px)
- Tarjetas de tipo en 2 columnas, solo con el título.
- El pie con «Atrás» y «Consultar» queda fijo abajo (`position: sticky`).
- `.ae-steps` muestra solo el nombre del paso actual.
- El aviso de alcance se ve en el paso 1; en los siguientes queda arriba del todo, al desplazarse.

## Diseño
Pantallas en el lienzo «AEGIS · Consola SOC»: pasos 1, 2 y 3 (oscuro), resultado en claro, estados y móvil.
