# Memoria de incidentes: diseño, eficiencia y precisión

Qué hace: al cerrar un incidente (falso positivo, confirmado o mitigado) AEGIS guarda su estructura; cuando llega otro incidente parecido, avisa al operador («Parecido a un caso anterior») y le deja abrir el caso pasado. **Solo sugiere**: nunca decide ni responde por el operador.

## Diseño
- **Vectorización sin modelo ni entrenamiento.** Un incidente es una lista de rasgos: técnicas (y su técnica padre, a media fuerza), tácticas, transiciones ordenadas entre tácticas, tipo de acciones y nivel. Pesos por familia de rasgo (`similares.PESO`) y por rareza (IDF).
- **Qdrant, colección `aegis_incidentes`**, separada de `aegis_tecnicas` (catálogo público de MITRE). Vectores dispersos en disco, modificador IDF. **Un punto por estructura única** con contadores por desenlace («visto 4 213 veces: 98 % falso positivo»).
- **Búsqueda en dos etapas.** (1) Qdrant trae 30 candidatos con su índice invertido (los vectores se normalizan: sin eso, el producto punto favorece a los incidentes largos y la primera etapa perdía el mejor resultado exacto en 12 a 23 % de las consultas). (2) Reordenamiento exacto con el coseno de `aegis.ds` y el IDF global (`rasgos_df` en Mongo, copia local con caducidad de 30 s).
- **Respaldo.** Si Qdrant no responde, la API busca por fuerza bruta sobre los casos cerrados de Mongo. Mongo guarda además el registro de cada cierre (auditoría) y una foto compacta del incidente para poder abrirlo después.
- **Accesos separados** (Qdrant `jwt_rbac`): la clave maestra es solo administración; la API usa un token de solo lectura para `aegis_tecnicas` y otro de lectura y escritura para `aegis_incidentes`. Verificado: 403 al escribir o leer la otra colección, 401 con un token falso. Qdrant no tiene bitácora propia: la contabilidad (quién hizo qué) se registra en la API (`audit_logs`); falta el login con roles para saber QUIÉN.
- **Umbral del aviso calibrado sin etiquetas** (`scripts/calibrar_umbral.py`): cuantil 99,9 % de la similitud del mejor vecino de consultas NULAS (mismo tamaño que un incidente guardado, técnicas al azar), nunca menor que 0,70; por defecto 0,85 hasta calibrar. Crece solo al crecer la memoria.

## Eficiencia (`scripts/prueba_carga_memoria.py`, datos sintéticos, peor caso: cada incidente es un punto distinto)
Familias de ataque = perfiles REALES de técnicas de 125 grupos de MITRE. Dos modos: **escenarios** (repeticiones ruidosas de plantillas fijas, lo que ve un SOC) y **familias** (subconjuntos al azar del perfil; difícil: dos incidentes de la misma familia se parecen poco).

| Puntos | Latencia mediana (escenarios / familias) | p99 | Disco | Ingesta |
|---|---|---|---|---|
| 10 000 | 5,2 / 6,6 ms | 6,5 / 9,8 | 41 MB | 4 078 pts/s |
| 100 000 | 6,5 / 7,9 ms | 22 / 25 | 151 MB | 3 349 pts/s |
| 1 000 000 | 26,6 / 27,8 ms | 58 / 58 | 956 MB | 2 303 pts/s |

**Frío y caliente.** Esas latencias son de consultas hechas por primera vez sobre una colección recién indexada (páginas del disco aún no en caché). Repitiendo las mismas consultas, a 1 M de puntos la mediana baja a **11,7 ms** (p95 20,9). Un SOC repite estructuras, así que lo normal está entre las dos cifras.

RAM de Qdrant: ~690 MB al cargar el millón (límite del contenedor: 1 GB), 150 MB en reposo. De los 26 ms a 1 M, 24 son de Qdrant; Mongo y el reordenamiento suman ~3 ms (con el df local, Mongo baja a 0).

## Precisión
- **Primera etapa** (¿el mejor resultado exacto está entre los 30 candidatos?): 99,0 a 100 % con vectores normalizados (77 a 88 % sin normalizar).
- **Vecino #1 correcto** (misma plantilla / misma familia), a 10 k, 100 k y 1 M puntos: escenarios 94,3 / 96,3 / 97,3 % (top-5: 97,7 / 99,7 / 99,3 %); familias 58,7 / 61,7 / 63,3 % (top-5: 79 / 82 / 84 %).
- **Falsas alarmas.** Detección = consultas de algo ya visto que superan el umbral; falsa alarma = consultas de familias NUNCA vistas que lo superan.
  - Umbral fijo 0,75 en escenarios: detección 85 / 94 / 97 %, falsa alarma 0 / 5 / **15 %** (a 10 k, 100 k, 1 M): con más puntos siempre hay un vecino cercano, así que un umbral fijo deja de servir.
  - Umbral 0,85: detección 62 / 84 / 90 %, falsa alarma 0 / 1 / 3 %.
  - Umbral calibrado con nulos (cuantil 99,9 %), escenarios: τ = 0,670 con 10 k (detección 91,6 %, falsa alarma 7,6 %) y 0,773 con 100 k (91,0 % y 2,8 %). Se mueve solo con el tamaño. En familias (separación débil, AUC visto/nunca visto 0,68 a 0,70) queda en 0,78 a 0,79 con detección 7 a 20 % y falsa alarma 0 a 5 %: conservador.

## Afinado (`scripts/afinar_memoria.py`; ajuste con un conjunto de consultas y reporte con otro)
- **Pesos por familia de rasgo**: todas las variantes quedan dentro del ruido (±1,5 puntos de acierto con n=500). Subir el peso del orden entre tácticas empeora claramente (escenarios 94,8 → 88,8 %; familias 60,6 → 44,8 %). Quitar el orden da +1 a +2 puntos, pero **este generador no puede juzgar el orden** (lo deriva de las técnicas con un 20 % de ruido al azar), así que se mantienen los pesos base. Hacen falta incidentes reales para evaluarlo.
- **Velocidad: poda de rasgos comunes en la consulta a Qdrant** (se omiten los rasgos presentes en más de p de las estructuras; el reordenamiento los sigue usando). A 100 k puntos casi no ahorra (4,3 → 3,9 ms). **A 1 M de puntos (escenarios, consultas repetidas):**

| Candidatos | Poda | p50 | p95 | Acierto vecino #1 |
|---|---|---|---|---|
| 30 | ninguna | 11,7 ms | 20,9 | 97,0 % |
| 30 | 0,5 | 10,3 | 16,2 | 97,0 % |
| 30 | 0,2 | 10,7 | 12,9 | 96,7 % |
| 30 | 0,1 | 8,2 | 11,7 | 95,7 % |
| 30 | 0,05 | 6,9 | 9,8 | 90,7 % |
| 15 | 0,1 | 6,7 | 9,5 | 96,0 % |

  **Por defecto poda 0,5 y 30 candidatos** (`AEGIS_PODA`, `AEGIS_CANDIDATOS`): p95 −22 % sin perder acierto. Podar más (0,1) ahorra ~30 % de la mediana pero cuesta 1,3 puntos de acierto; con 0,05 el acierto cae a 90,7 %. La métrica «acuerdo con la búsqueda completa» miente con la poda porque hay empates entre estructuras casi idénticas; lo que cuenta es el acierto.

## Riesgo y prioridad (`scripts/afinar_riesgo.py`)
Ninguna variante del factor de etapas (+8 por etapa, +12 si llega a exfiltración o impacto, ponderar por gravedad, solo el bono final) le gana a la **severidad máxima sola** (AUC 0,993 / 0,989; precisión@k 81 / 76 % en semillas 1 / 2025); todas quedan en 0,957 a 0,985 y 29 a 56 %. Por eso el número de riesgo no se tocó. La subida de **prioridad** en el análisis (la cadena llega a exfiltración o impacto después de acceso, credenciales o privilegios, con 3+ etapas) es una regla aparte, siempre con su motivo a la vista; medida en datos sintéticos acierta 25 a 50 % sobre muy pocos casos (1 a 2 ataques llegan a esa etapa): **sin validar**.

## Límites que hay que decir en el informe
1. Todo es sintético con mis supuestos: prueba la mecánica y la escala, no el mundo real. Las plantillas de escenario son optimistas.
2. La memoria arranca vacía: hasta que se cierren incidentes (o se siembre con perfiles públicos de MITRE, pendiente) no hay nada que encontrar.
3. El umbral calibrado necesita memoria con volumen; con menos de 20 casos se usa 0,85.
4. Actualizar un contador es leer-y-escribir (no atómico): válido con pocos cierres por segundo.
5. Medido con un solo nodo de Qdrant de 1 GB de RAM; no se probó más de 1 millón de puntos.
