# Curru

Curru es el búho de AEGIS, hecho por estudiantes de la UNAL: una mascota en pixel art de 16 × 16 que muestra lo que está haciendo el asistente.

## Estados
| Estado | Cómo se ve | Cuándo |
|---|---|---|
| `watch` | parpadea; de vez en cuando hace una personalidad (abajo) | chat vacío; AEGIS listo |
| `think` | mira arriba, ladea la cabeza, tres puntos que se encienden | junto a la respuesta que AEGIS está escribiendo |
| `alert` | se infla, pupilas rojas y «!» | botón urgente del riel |
| `rest` | ojos cerrados, respira despacio, «z z» | sin modelo de lenguaje; bandeja vacía |

## Personalidades en reposo (de vez en cuando)
Al azar, una a la vez:
- **Paseo** (35 %): camina hacia un punto de su área contoneándose, mirando hacia donde va, y a veces se detiene a mirar alrededor. Solo si el área tiene sitio.
- **Curioso** (30 %): ladea la cabeza, mira a los lados y mueve las orejas.
- **Vigía** (20 %): se mece una vez y barre con la mirada.
- **Juguetón** (15 %): dos saltitos con aleteo.

**Cuándo:** una al aparecer (tras 1,2 s) y después una cada **1 a 2,5 minutos**, solo si la pestaña está visible y no tocaste teclado, mouse ni scroll en los últimos 15 s. Si estás ocupado, lo intenta 30 s después. Como máximo hace 8 cada vez que aparece.

## Reacciones (al momento)
`AEGISCurru.react(el, nombre)`:
- **`saludo`**: se agacha, salta, aterriza, saluda dos veces con el ala y se pone contento (ojos ^ ^). 2,4 s. Al pasarle el mouse por encima; como máximo una vez cada 8 s.
- **`feliz`**: ojitos ^ ^ y saltito. 1,9 s. Cuando una respuesta queda lista, sobre el Curru que acompaña la última respuesta (ver **ChatMessage**).
- **`susto`**: se sobresalta y se esponja con las orejas paradas, pupilas rojas y «!», da dos vueltas aleteando, se sacude y se calma. 2,8 s. Cuando llega un aviso urgente; como máximo una vez cada 20 s, aunque lleguen varios (`esponjado` sigue funcionando como alias).

Si una reacción llega mientras camina, se detiene donde va y reacciona ahí.

## Easter egg: enojo
Si tocas o haces clic en Curru **6 veces en 3 segundos**, se enoja: se pone rojo, frunce el ceño, echa humo por las orejas, patalea y aletea durante 3,4 s, y luego se calma y vuelve a su color. No hay que conectar nada, porque `curru.js` cuenta los toques solo. Como máximo se enoja una vez cada 12 s. Se puede desactivar con `easterEgg: false` y lanzar a mano con `react(el, 'enojo')`. El rojo es un guiño, no un aviso: nunca se usa para indicar severidad.

## Vuelo
`AEGISCurru.fly(desde, hasta, opciones)`: Curru vuela de verdad de un contenedor a otro, por ejemplo de una respuesta a la siguiente o del chat vacío a la primera respuesta. Extiende las alas y aletea en dos cuadros de pixel art (arriba y abajo, unas 4 veces por segundo). Despega, sube en arco planeando un poco, mirando hacia donde va, y aterriza con un aplaste. Dura de 1 a 2 s según la distancia, y el punto alto del arco se ajusta con `FLY_LIFT`. Usa la Web Animations API, así que es compatible con la CSP. Con «reducir movimiento» aparece directamente en el destino.

## Principios de movimiento
Seguimos los principios clásicos de animación de personajes, en dosis pequeñas:
- **Anticipación:** se agacha antes de saltar.
- **Aplastar y estirar** sin cambiar de volumen: se estira en el aire y se aplasta al caer.
- **Inercia:** se sacude y se asienta después del susto.
- **Acción secundaria:** las alas y las orejas acompañan.
- **Exageración contenida:** los movimientos son de pocos píxeles y van siempre dentro de su área, nunca sobre el contenido.

## Uso
```html
<script src="/static/curru.js"></script>
<div id="curru" class="ae-chat-empty__stage"></div>   <!-- el ancho del contenedor es el área donde camina -->
<script src="/static/app.js"></script>
```
```js
const el = document.getElementById('curru');
AEGISCurru.render(el, { state: 'watch', px: 5 });
el.addEventListener('pointerenter', () => AEGISCurru.react(el, 'saludo'));
// al terminar una respuesta:  AEGISCurru.react(el, 'feliz')
// aviso urgente:              AEGISCurru.react(el, 'susto')
// mientras busca:             AEGISCurru.render(el, { state: 'think', px: 2 })
```
- `px`: el dibujo mide 24 × 20 unidades. px 1 = 24 px (riel), 2 = 48 px, 5 = 120 × 100 px (chat vacío).
- `idle: false` para que se quede quieto, solo parpadeando. `decorative: true` si hay texto al lado que dice lo mismo.
- La posición al caminar se fija con el CSSOM (`svg.style.transform`), así que funciona con `style-src 'self'`.
- Con `prefers-reduced-motion`: no camina, no reacciona y no se anima. Solo se ve el dibujo.
- Todo se ajusta con las constantes al inicio de `curru.js`: `MOODS`, `OPEN_DELAY`, `IDLE_MIN`/`IDLE_MAX`, `QUIET_AFTER_INPUT`, `MAX_PER_VIEW`, `WALK_SPEED`, `COOLDOWN`.

## Reglas
- Curru **no decora**: cada estado significa algo. No lo pongas en la barra superior ni en las fichas.
- Nunca tapa contenido ni habla por su cuenta; los textos son de AEGIS.
- Una sola personalidad o reacción a la vez, siempre dentro de su área.
- No lo deformes ni le cambies los colores; en claro usa la variante oscurecida (ya en `bundle.css`).
