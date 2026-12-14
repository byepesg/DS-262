# Filtro de intención del chat (sin LLM)

Problema: el chat trataba todo texto como una descripción de ataque. Un «hola» pasaba por Modal y Qdrant y devolvía técnicas sin sentido (puntaje ~0,38).

## Dos capas, ambas deterministas
1. **Antes de buscar** (`app/intencion.py`, ~0,25 ms): clasifica en `charla` (saludo, gracias, despedida, quién eres, ayuda, ok), `poco_texto`, `fuera_de_tema`, `tecnica` (un ID T#### → contexto del grafo) y `observacion` (`alta` si hay señal fuerte o patrón técnico —IP, ruta, archivo, hash, bandera de comando, CVE—; `dudosa` si solo hay palabras ambiguas como «cuenta» o «proceso»). Lo que no es observación se responde al instante, sin embedding, sin Qdrant y sin LLM.
2. **Después de buscar**: si la mejor técnica no llega al puntaje mínimo (0,40 para `dudosa`; 0,36 para `alta`, solo se avisa «tómalas como pistas»), la `dudosa` se rechaza **con «Buscar de todos modos»**, así un falso rechazo cuesta un clic.

Raíces cortas (≤ 4 letras) coinciden exactas; las largas por prefijo (si no, `su` de sudo coincidía con «subió» y `cuenta` con «cuéntame»).

## Medición (`scripts/evaluar_intencion.py`, `scripts/evaluar_puntaje_minimo.py`)
Positivos: 240 consultas y alertas reales en español + 10 casos de búsqueda (el léxico se ajustó mirando solo los fallos de la mitad A; se reporta la B). Negativos: 161 frases escritas a mano (charla, fuera de tema, ruido y 50 engañosas con palabras como «cuenta», «proceso», «correo»).
- **Descripciones reales bloqueadas por error:** 1 de 125 en la mitad A (ajuste) y **0 de 125 en la B**.
- **Charla, fuera de tema y ruido:** 111 de 111 bloqueados antes de gastar una búsqueda.
- **Frases engañosas:** la primera capa solo frena 4 de 50 (por diseño: una palabra ambigua sola no basta); el puntaje mínimo rechaza ~87 % de las que pasan (mitad B) y conserva ~85-90 % de las consultas dudosas reales. Quedan ~13-22 % de frases cotidianas que aún pasan: es el costo de no perder descripciones reales.
- **Puntaje de la mejor técnica:** consultas reales mediana 0,49 (p5 0,385); charla y fuera de tema 0,38 (hasta 0,54): el puntaje solo NO separa «hola» de un ataque, por eso hace falta la primera capa.
- **Velocidad:** «hola» pasa de 1 a 2,6 s (embedding + búsqueda + LLM) a ~3 ms.

## Límites
- Los negativos los escribí yo: 100 % en charla no significa 100 % en el mundo real. Hay que ir añadiendo lo que se cuele (`tests/intencion_negativos.json`).
- Léxico en español e inglés técnico; otro idioma o jerga muy local puede caer en `fuera_de_tema` (un clic en «Buscar de todos modos» solo existe para las `dudosa`; para `fuera_de_tema` hay que reescribir).
- Los umbrales salen de este modelo de embedding y de estos textos; si se cambia el modelo hay que repetir `evaluar_puntaje_minimo.py`.
