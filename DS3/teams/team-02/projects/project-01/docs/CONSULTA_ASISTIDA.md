# Consulta asistida (contrato para Design)

La lógica está hecha y probada ([`app/asistida.py`](../app/asistida.py), endpoints en `app/api.py`). **Falta el diseño de la pantalla**: este documento dice qué hace, qué datos entran y salen, y qué estados hay que dibujar. Design no necesita saber nada de ATT&CK ni de cómo busca.

## Para qué sirve (y para qué NO)
**Solo para comportamientos que la persona vio y que ninguna alerta de Wazuh cubrió** (un proceso raro, un login sospechoso, algo que apareció sin explicación). Con un cuestionario guiado se obtiene la técnica de MITRE ATT&CK con más precisión que escribiendo un relato libre.

**No es para incidentes que ya traen alerta:** esos tienen su propia técnica y cadena; se abren desde la bandeja. La pantalla debe decirlo de forma visible (el servidor manda el texto en `aviso_alcance`) y, si la persona indica una cuenta, IP o equipo que ya tiene un incidente abierto, mostrar «Ya hay un incidente con esa cuenta» con enlace (`incidentes_relacionados`).

## Flujo
1. **Elegir el tipo de comportamiento** (8 tarjetas o lista): ejecución, acceso, persistencia, privilegios, archivos, red, defensas, otro. Cada una trae título y una línea de ayuda.
2. **Responder las preguntas de ese tipo.** Son de tres clases: `opcion` (una opción), `multi` (varias; casillas) y `texto` (campo corto). Ninguna es obligatoria salvo las marcadas `obligatoria`; basta responder **una** cosa. Mientras más responda, más preciso. No hace falta saber ATT&CK: las opciones están escritas en lenguaje de analista («Tocó la memoria de otro proceso o un proceso del sistema se comportaba raro»).
3. **Ver el resultado:** las técnicas candidatas con su confianza, **por qué** salieron («Táctica coincide con tus respuestas», «Aplica a Windows»), y, si las dos primeras están muy cerca, **1 o 2 preguntas más** que desempatan para que las responda y vuelva a consultar.

## Contrato
### `GET /consulta-asistida/formulario`
Devuelve todo lo que la pantalla debe dibujar (no hay que codificar las preguntas en el front):
```json
{ "alcance": "Para comportamientos que viste y que ninguna alerta cubrió. …",
  "privacidad": "Lo que escribas se envía a Modal … No pegues contraseñas ni datos personales.",
  "tipos": [ { "id": "ejecucion", "titulo": "Se ejecutó un programa o comando", "ayuda": "…",
      "preguntas": [ { "id": "padre", "etiqueta": "¿Quién lo lanzó?", "tipo": "opcion", "ayuda": "El proceso padre.", "obligatoria": false,
          "opciones": [ { "id": "office", "etiqueta": "Un documento de Office o un PDF" }, … ] }, … ] }, … ] }
```
Campos de cada pregunta: `id`, `etiqueta`, `tipo` (`opcion` | `multi` | `texto`), `ayuda`, `obligatoria` (opcional), `max` (largo máximo de un `texto`), `opciones` (`id` y `etiqueta`). Ignora `frase`, `tacticas` y `bucket`: son internos de la búsqueda.

### `POST /consulta-asistida`
Entrada: `{ "tipo": "ejecucion", "respuestas": { "<id de pregunta>": "<id de opción>" | ["<id>", …] | "<texto>" } }`. Ejemplo real: [resultados/ejemplo_consulta_asistida.json](resultados/ejemplo_consulta_asistida.json).
Salida:
| Campo | Qué es |
|---|---|
| `candidatas` | hasta 10 técnicas: `id`, `nombre`, `confianza` (`alta`/`media`/`baja`, relativa a la mejor), `tacticas`, `por_que` (lista de frases), `puntaje` (no mostrarlo: es relativo) |
| `por_tus_respuestas` | qué respuestas pesaron, en frases («Notaste alguna de estas señales: …») |
| `consultas_usadas` | las frases técnicas que se buscaron (útil para un «ver cómo lo entendí», opcional) |
| `preguntas_siguientes` | 0 a 2 preguntas (`id`, `etiqueta`) que desempatan; ids del mismo formulario |
| `incidentes_relacionados` | incidentes abiertos con la misma cuenta, IP o equipo (`id`, `titulo`, `riesgo`, `nivel`) |
| `aviso_alcance`, `aviso_privacidad` | los textos de arriba |

Errores: **422** con un mensaje legible en `detail` («falta responder: …», «responde al menos una pregunta», «opción no válida en …»), **429** si hace demasiadas consultas seguidas. Los nombres de técnicas vienen en inglés (son los de MITRE).

## Qué hay que diseñar (claro y oscuro, escritorio y móvil)
- El **selector de tipo** y las **preguntas** (una pantalla por tipo o un solo formulario con secciones que aparecen; a elección de Design). Sin estilos en línea (CSP), con los tokens y componentes existentes (`.ae-*`).
- El **resultado**: candidatas con confianza (palabra, no decimales), el «por qué» de cada una, el aviso de alcance, los incidentes relacionados y las preguntas siguientes.
- **Estados:** cargando, sin resultados («No encontré técnicas que encajen; prueba a responder más preguntas»), error 422 y 429, y «sin conexión».
- **Dónde vive:** propuesta, en la vista Conversación, como alternativa al cuadro de texto («Describir con preguntas»). Curru puede acompañar (estado `think` mientras busca). Si Design prefiere una ventana aparte, la API no cambia.
- **Accesibilidad:** cada pregunta con su etiqueta; las `multi` como grupo de casillas; foco al resultado al terminar; teclado completo.

## Qué tan bien funciona (medido, con límites)
33 comportamientos escritos por nosotros, cada uno con el relato vago que escribiría una persona y con las respuestas del formulario ([`scripts/evaluar_asistida.py`](../scripts/evaluar_asistida.py), `tests/asistida_casos.json`). Técnica esperada (o su familia) en el top-k:

| Método | top-1 | top-3 | top-5 |
|---|---|---|---|
| Texto libre vago | 72 % | 78 % | 91 % |
| Asistida, sin pistas de táctica ni de sistema | 66 % | 88 % | 91 % |
| **Asistida completa** | 69 % | **94 %** | **94 %** |

Lectura honesta: el top-1 casi no mejora (72 → 69 %); lo que sube es el **top-3 (78 → 94 %)**. Donde más gana es en relatos vagos: «mató un proceso y hay un svchost sospechoso» deja *Process Hollowing* en el puesto 5 con texto libre y en el **1** con el cuestionario; «algo lee cosas del sistema, parece de contraseñas» pasa del 7 al 1. **Límites:** los casos y las frases del formulario los escribimos nosotros, y el formulario codifica conocimiento de ATT&CK en sus opciones (esa es su gracia, pero también un sesgo de la medición); son 33 casos. Dos casos de defensas («antivirus apagado», «auditoría detenida») no aparecen en el top 10 con ninguno de los tres métodos: es una debilidad del buscador, no del cuestionario. Falta medir con analistas reales.
