# LLM con API gratuita: qué hay y qué implica

Hoy AEGIS **no necesita** un LLM: las respuestas del chat se arman con reglas y plantillas, y cuando el texto claramente no es de SOC, lo dice. Un LLM se usa solo para redactar la respuesta del chat y para resumir en español la descripción oficial de una técnica. Si no hay LLM, la API responde con un resumen automático y lo avisa. Esto documenta las opciones investigadas el 2026-11-27.

## Cómo se conecta (ya implementado)
`app/llm.py` prueba los proveedores en orden (`AEGIS_LLM_ORDEN`, por defecto `gemini,nvidia,groq`) y usa el primero con clave que responda. `AEGIS_LLM=ninguno` los apaga todos. Los IDs que invente el modelo se **tachan** (solo se aceptan IDs presentes en la evidencia).

| Proveedor | Clave (archivo en `secrets/` o variable) | Modelo por defecto (cambiable) |
|---|---|---|
| Gemini | `gemini_api_key.txt` / `GEMINI_API_KEY` | `gemini-3.5-flash-lite` (`AEGIS_LLM_MODELO`) |
| NVIDIA NIM | `nvidia_api_key.txt` / `NVIDIA_API_KEY` | `meta/llama-3.3-70b-instruct` (`AEGIS_NVIDIA_MODELO`) |
| Groq | `groq_api_key.txt` / `GROQ_API_KEY` | `llama-3.3-70b-versatile` (`AEGIS_GROQ_MODELO`) |

**Los modelos de NVIDIA y Groq son valores razonables que NO se probaron con una clave real** (no teníamos clave). Hay que comprobar el nombre exacto en el catálogo del proveedor. El código de respaldo sí está probado con una respuesta simulada (`tests/test_front_api.py`).

## Lo que se encontró (fuentes secundarias: casi todo viene de foros y blogs)
- **NVIDIA NIM (`build.nvidia.com`)**: las cuentas gratuitas parecen tener un tope de unos **40 peticiones por minuto** ([foro de NVIDIA](https://forums.developer.nvidia.com/t/is-nim-free/369368)); un moderador dice que depende del modelo y del tráfico, y que no se pueden subir ([foro](https://forums.developer.nvidia.com/t/api-rate-limit-increase-is-not-granted-by-requesting-it-here/368420)). Una respuesta de foro dice que el plan gratuito es solo para estudio o desarrollo, **no producción** (de segunda mano: confirmar los términos). Se usa por la API compatible con OpenAI en `integrate.api.nvidia.com/v1` (según foros, no según documentación oficial). Algunas guías dicen que **pide verificar un número de teléfono**.
- **Groq** y **Cerebras**: rápidos y con API compatible con OpenAI; Groq no pide teléfono según las guías; Cerebras tiene información contradictoria sobre pedir tarjeta. Lista comunitaria: [awesome-freellm-apis](https://github.com/open-free-llm-api/awesome-freellm-apis).
- **Gemini** (Google AI Studio): límites que cambian con frecuencia (nuestra cuota diaria ya se agotó una vez).
- **Las cifras de límites varían entre fuentes: verifícalas en la página de cada proveedor antes de depender de ellas.**

## El punto que más importa: privacidad
Un SOC maneja IPs internas, nombres de cuenta y líneas de comandos. Con un LLM gratuito ese texto sale de la organización, y **varias guías indican que los planes gratuitos pueden usar los datos para entrenar** (por ejemplo Google AI Studio fuera de la UE/UK/EEA/CH y la capa gratuita de Mistral), y no encontramos esa información para NVIDIA, Groq ni Cerebras: habría que leer sus términos. Por eso:
1. Con **datos reales de una organización** no usar un plan gratuito sin leer sus términos de datos; para eso, un modelo **local** (Ollama) o un plan de pago que garantice no entrenar.
2. Con **datos de demostración o sintéticos** (el caso del curso), un plan gratuito es razonable.
3. Antes de enviar texto a un LLM habría que **redactar** (quitar IPs, cuentas y rutas); hoy no se hace. Es una tarea pendiente, ya anotada en `NOTAS_NOSOTROS.md`.
4. El texto de las consultas **ya sale** hacia Modal (para calcular el vector de búsqueda); el aviso está en la pantalla.

## Recomendación
Para el curso: dejar el LLM como **opcional** (ya lo es), con NVIDIA o Groq como respaldo si Gemini se queda sin cuota, solo con datos sintéticos. Para uso real: modelo local. Lo que el chat hace **sin** LLM (intención, relevancia, descripción de técnicas con el texto oficial de MITRE, consulta asistida) ya cubre la mayoría de los casos y no manda nada fuera salvo el embedding.
