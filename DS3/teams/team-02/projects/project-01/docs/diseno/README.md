# AEGIS

Consola web para analistas de un SOC (centro de operaciones de seguridad). Recibe los hallazgos de Wazuh 5.0, los agrupa en incidentes y ayuda a entenderlos: qué técnica de MITRE ATT&CK encaja, quién la usa, cómo se mitiga y cuánto riesgo se acumula. Proyecto de Bases de datos y Estructuras de datos (UNAL) que debe verse como un producto serio.

> **Estado: en progreso.** Paleta, tipografía, espacio y componentes están decididos. La distribución de la ficha del incidente y la lista de notificaciones siguen en diseño (ver «Pantallas»). Lo marcado como *pendiente* puede cambiar.

**Para quien implementa (persona o Claude):** lee este README, luego `implementacion.md`. Copia `tokens.css` (lo genera esta página) y `components/bundle.css` tal cual: son CSS puro, sin estilos en línea, y funcionan con la CSP `style-src 'self'`. Cada componente tiene su `README.md` con el HTML esperado.

## La idea en una frase

**Las alertas mandan; AEGIS asiste.** Lo primero que ve el analista es qué está pasando y qué es urgente. El chat es secundario: AEGIS avisa por su cuenta cuando ve una posible cadena de ataque o un parecido con un incidente pasado, y responde cuando le preguntan.

## Para quién

Analistas de nivel 1 y 2 que revisan decenas de incidentes por turno, muchas veces de noche y con cansancio. Todo se decide pensando en eso: poco color, contraste alto, nada que haya que adivinar.

## Principios

1. **Un solo botón principal por pantalla: «Consultar».** Relleno jade (`brand`). Todo lo demás son acciones de texto (`.ae-link`).
2. **Jerarquía por contraste y texto apagado**, no por bordes gruesos. Bordes de 1 px en `line`; texto de apoyo en `ink-muted`, nunca en peso ligero.
3. **Detalle progresivo con camino visible.** La fila muestra lo esencial; la ficha, lo demás; «Ver las 10» y «Ver el contexto en el grafo» se despliegan.
4. **El color tiene significado.** Solo hay dos usos: severidad (`sev-*`) y tipo de nodo del grafo (`node-*`). El jade es la marca y la acción principal, nada más.
5. **Severidad = color + palabra**, siempre. Nunca un punto rojo solo.
6. **Ni lleno ni vacío.** La claridad de Wazuh con menos cosas y más aire con intención. Escala de espacio 4/8 px.
7. **Pocos tamaños de texto**: 28, 20, 16, 15, 14, 13 y 12 px, más el número de riesgo en mono.

## Color

Paleta **Jade**: menta jade sobre carbón verdoso. Oscuro es el tema por defecto (turno de noche); el claro usa la misma paleta con el jade oscurecido donde es texto.

| Rol | Tokens | Regla |
|---|---|---|
| Fondos | `bg`, `surface`, `surface-2` | En oscuro la elevación se marca aclarando la superficie, no con sombra. |
| Texto | `ink`, `ink-muted` | Ambos pasan 4.5:1 sobre `bg` y `surface` en los dos temas. |
| Marca | `brand`, `on-brand`, `brand-ink`, `brand-soft`, `focus` | `brand` solo como relleno (botón, foco). Para texto jade usa `brand-ink`. |
| Severidad | `sev-critical`, `sev-high`, `sev-medium`, `sev-low` y sus `-soft` | Crítico ≥ 85 · Alto ≥ 60 · Medio ≥ 30 · Bajo < 30. |
| Grafo | `node-technique`, `node-group`, `node-software`, `node-mitigation` | Técnica círculo azul · grupo rombo naranja · software cuadrado cian · mitigación triángulo gris, arista punteada. |

**Prohibido:** morado o violeta (ni acentos ni nodos), degradados decorativos, sombras en tarjetas, bordes laterales de color en tarjetas.

## Tipografía

Geist para todo y Geist Mono para datos (riesgo, IP, usuarios, ID de técnica, horas, puntajes). Licencia OFL: **autoalójalas** en la API (`/static/fonts/`), sin CDN. Los estilos están en Tokens → Tipografía.

- Un titular por pantalla (`display`).
- Etiquetas en minúscula normal, **nunca en MAYÚSCULAS** sobre los títulos.
- Números de riesgo y datos técnicos siempre en mono, para que alineen.

## Forma

Esquinas suaves: `radius-md` (10 px) en botones y campos, `radius-lg` (14 px) en paneles y avisos. Iconos de trazo de 1.8 px, 16 px, `stroke: currentColor`. Sin emojis.

## La marca

Wordmark «AEGIS» en Geist 600, espaciado 0.06em, junto a una marca de cinco barras jade de alturas distintas: un guiño a la tira de tácticas. No hay logo en archivo; la marca se dibuja con CSS.

## Mascota

**Curru**, el búho de AEGIS, hecho por estudiantes de la UNAL. Pixel art de 16 × 16 en jade. Cada estado significa algo, así que no se usa como decoración (componente **Curru**).

## Voz

Español, tuteo, frases cortas, verbos claros.

- Botones: «Consultar», «Actualizar», «Abrir el 95», «Descartar», «Comparar».
- Sin flechas «→» en botones y sin signos de admiración.
- Los errores dicen qué pasó y cómo arreglarlo, sin disculpas: «No pude conectar con Qdrant. Revisa que el contenedor esté arriba y pulsa Actualizar.»
- AEGIS habla en primera persona y explica sus decisiones: «Lo dejé aparte, en el 73, para que no infle el riesgo del 95.»
- Los datos de demostración llevan la etiqueta discreta `demo`.

## Lo que no queremos

Estética de plantilla de IA: degradados, tarjetas idénticas con la misma sombra, etiquetas en MAYÚSCULAS sobre cada título, flechas en botones, emojis, una palabra acentuada en color dentro de un titular. Tampoco un muro de paneles como el dashboard de Wazuh, ni un bloque blanco enorme sin nada que decir.
