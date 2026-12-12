# Encargo de diseño: AEGIS

## Qué es
AEGIS es una consola web para **analistas de un SOC** (centro de operaciones de seguridad). Recibe los hallazgos de Wazuh 5.0, los agrupa en **incidentes** y ayuda a entenderlos: qué técnica de MITRE ATT&CK encaja, quién la usa, cómo se mitiga y cuánto riesgo se acumula. El analista también puede **escribir en lenguaje natural lo que vio** y recibir las técnicas más probables.
Es un proyecto universitario (Bases de datos y Estructuras de datos, UNAL) que debe verse como un producto serio. Usuarios: analistas de nivel 1 y 2 que revisan decenas de incidentes por turno, muchas veces de noche y con cansancio.

## Estructura de la pantalla (ya decidida)
- **El chat es la pantalla principal.** A la derecha, **la bandeja de incidentes como panel vertical** (unos 380 px).
- Arriba: marca AEGIS, estado de servicios (Qdrant, Redis, MongoDB, Neo4j) y botón de tema claro/oscuro.
- **Una sola acción principal por pantalla:** «Consultar». Lo demás son acciones secundarias de texto.
- **Detalle bajo demanda:** la respuesta muestra 3 técnicas candidatas; «Ver las 10» y «Ver el contexto en el grafo» se despliegan.

## Pantallas y estados que hay que diseñar (claro y oscuro)
1. **Inicio vacío**: pregunta «¿Qué viste?», cuadro de texto, 3 ejemplos y un resumen de lo que pasa ahora (incidentes abiertos por nivel, el más urgente y una gráfica de incidentes por etapa del ataque).
2. **Respuesta del chat**: texto + 3 técnicas candidatas con barra de puntaje + grafo desplegable.
3. **Incidente abierto** (al elegirlo en el panel): riesgo (0 a 100), nivel, título, cadena de etapas numerada, línea de tiempo con eventos repetidos colapsados («×5, 5 cuentas»), «Preguntar a AEGIS sobre este incidente», y cómo se calculó el riesgo.
4. **Estados**: cargando, error, sin modelo de lenguaje (resumen automático, se avisa en naranja), bandeja vacía, móvil.

## Elementos con significado (no son decoración)
- **Tira de las 15 tácticas de ATT&CK** en cada incidente (segmentos encendidos = etapas donde hubo actividad). Es el elemento distintivo.
- **Niveles de riesgo**: crítico (≥85), alto (≥60), medio (≥30), bajo. Siempre color **y** palabra, nunca solo color.
- **Grafo**: nodos con forma y color por tipo: técnica (círculo, azul), grupo (rombo, naranja), software (cuadrado, aguamarina), mitigación (triángulo, gris). Etiquetas solo en lo importante; el resto en tooltip. Arista punteada = mitigación.
- Datos marcados «demo» llevan una etiqueta discreta.

## Qué no me gusta (importante)
- **El morado/violeta. Prohibido** (ni acentos ni nodos).
- Pantallas vacías con un bloque blanco enorme y nada que decir; pero tampoco un muro de paneles como el dashboard de Wazuh. Referencia positiva: **la claridad de Wazuh, pero con menos cosas y más aire con intención**. Ni lleno ni vacío.
- Estética de plantilla de IA: degradados decorativos, tarjetas idénticas con la misma sombra, etiquetas en MAYÚSCULAS sobre cada título, flechas «→» en los botones, emojis, una palabra acentuada en los titulares.
- Quiero personalidad propia, moderna y bonita.

## Principios que debe seguir
Un solo botón principal; jerarquía por contraste y texto apagado (no por bordes gruesos); detalle progresivo con camino visible al detalle; poco color y con significado (el color es de severidad y de tipo de nodo); escala de espacio 4/8 px; pocos tamaños de texto; texto de apoyo en gris, nunca en peso ligero.

## Datos de ejemplo reales (escenario del laboratorio)
Incidente de riesgo 95 (crítico): spray de contraseñas desde `203.0.113.77` contra 5 usuarios (T1110, Credential Access), luego `jlopez` cambia su rol a administrador (T1098, Privilege Escalation) y exporta 10 000 filas (T1213, Collection). Hay un señuelo: `ana.ruiz`, un solo cambio de rol desde otra IP (riesgo 73, alto). Otros: SSH → login → sudo → usuario nuevo (100, crítico, demo); PowerShell codificado desde Word → tarea programada (83, alto, demo); enumeración repetida de una cuenta de servicio (19, bajo, demo).

## Restricciones técnicas
- Se implementa en **HTML, CSS y JS puros** (sin React, sin CDN, sin librerías), servido por la propia API con una CSP estricta (`style-src 'self'`: sin estilos en línea). Debe poder construirse con CSS normal y variables.
- Tipografía **Geist** y **Geist Mono** (autoalojadas, licencia OFL); si propones otra, debe ser libre y descargable.
- Español, tuteo, frases cortas, verbos claros («Consultar», «Actualizar»), errores que digan qué pasó y cómo arreglarlo, sin disculpas.
- Accesible: foco visible, contraste suficiente, `prefers-reduced-motion`, responsive hasta 400 px.

## Qué espero de vuelta
Las pantallas de arriba en claro y oscuro, la paleta (con valores), la escala tipográfica y de espacio, y los componentes clave: fila de incidente, ficha de incidente, candidata, mensaje del chat, estado de servicios y leyenda del grafo.

Capturas actuales (para ver qué mejorar): `docs/capturas/`.
