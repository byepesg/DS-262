# Estándares para declarar "versión final" de AEGIS (buscador de técnicas ATT&CK)

Fecha: 2026-11-26. Qué sale de una búsqueda web (con enlace) y qué es de memoria sin verificar se marca en cada fila. Este documento es una lista de verificación: cada estándar tiene la acción concreta para AEGIS y su estado real hoy.

## 1. Rigor de evaluación de recuperación (fuentes consultadas hoy)
Fuentes: [Cormack & Lynam, bootstrap para intervalos en colecciones de prueba](https://cormack.uwaterloo.ca/sigirboot) · [Smucker, Allan & Carterette; Urbano et al.; Sakai (resumen de resultados en búsqueda)](https://arxiv.org/pdf/1905.11096v2.pdf) · [Soboroff, intervalos de confianza](https://www.nist.gov/node/555621).
- Reportar **intervalos de confianza** (bootstrap o estándar) y **tamaño del efecto**, no solo el número puntual.
- Comparar sistemas con **prueba pareada** (t de Student, bootstrap o aleatorización, que coinciden en general); **evitar Wilcoxon y de signos** para comparar medias (poco poder).
- Con varias comparaciones, **corregir** (p. ej. Benjamini-Hochberg).
- *AEGIS hoy:* reportamos números puntuales sobre 120 consultas (un intervalo del ±7 puntos aprox. en un 82 %). **Pendiente:** añadir IC bootstrap y prueba pareada a las cifras de cabecera y no afirmar mejoras < ~7 puntos.

## 2. Documentación del modelo y de los datos
- **Model Card** ([Mitchell et al. 2019, FAT*](https://arxiv.org/abs/1810.03993v2); [Google Research](https://research.google/pubs/model-cards-for-model-reporting/)): uso previsto y fuera de alcance, métricas con su motivación, datos de evaluación, resultados **desagregados por subgrupos** y limitaciones. *Hoy:* no existe. **Pendiente (lo puedo redactar):** `MODEL_CARD.md` con desagregación breve/detallada, técnica padre/subtécnica, plataforma.
- **Datasheet for Datasets** (Gebru et al.; *de memoria, no consultado hoy*): cómo se generaron los datos de entrenamiento y examen (DeepSeek, prompts, sin validación humana), sesgos y usos desaconsejados. **Pendiente.**

## 3. Buenas prácticas de mapeo a ATT&CK
- **CISA, "Best Practices for MITRE ATT&CK Mapping"** ([PDF](https://www.cisa.gov/sites/default/files/2023-01/Best%20Practices%20for%20MITRE%20ATTCK%20Mapping.pdf)). **Solo vi el título en los resultados; no he leído su contenido.** Antes de citar sus recomendaciones concretas hay que leerlo. Pendiente: leerlo (necesito tu OK para usar la herramienta de lectura web o que pegues el texto).
- **TRAM (MITRE CTID)** ([proyecto](https://ctid.mitre.org/projects/threat-report-attck-mapper-tram/), [blog con resultados](https://medium.com/mitre-engenuity/our-tram-large-language-model-automates-ttp-identification-in-cti-reports-5bc0a30d4567)): referencia pública comparable. Reportan precisión/recall/F1 de un SciBERT afinado (blog de vendedor, no revisión por pares; verificar en su repositorio). Su tarea es otra (etiquetar frases de informes), así que **no se compara 1 a 1** con la nuestra (consulta → top-k técnicas).
- *Práctica a adoptar en AEGIS:* el sistema **propone candidatos con evidencia y confianza**, no un veredicto; la decisión es del analista (humano en el ciclo). Ya está en el diseño (`confianza: baja` → revisión humana).

## 4. Seguridad de la aplicación con LLM
Fuente: [OWASP Top 10 para LLM 2025](https://www.infosecurity-magazine.com/news/owasp-data-exposure-risk-ai/) (LLM01 inyección de prompt, LLM02 divulgación de información sensible; mitigaciones: separar contenido externo de instrucciones, privilegios mínimos, monitorear/redactar salidas).
- *Hoy:* el rerank trata la alerta como dato y valida los ids de salida contra la lista de candidatos (`vector/rerank.py`); el prompt de entrada prohíbe obedecer instrucciones dentro del texto. **Pendiente:** pruebas de inyección explícitas (consultas con instrucciones escondidas) y redacción de datos sensibles antes de enviar a una API de terceros; modo local documentado para quien no pueda enviar alertas fuera.

## 5. Gobierno de riesgo de IA (de memoria; verificar antes de citar)
- **NIST AI RMF 1.0** (Gobernar, Mapear, Medir, Gestionar) e **ISO/IEC 42001** (sistema de gestión de IA). Útiles como marco para el informe; no los consulté hoy. No es requisito de AEGIS para ser "versión final".

## 6. Reproducibilidad y gestión de versiones (práctica general)
- Semillas fijas, versiones de dependencias bloqueadas, hashes de datos y de modelos, un script por cada tabla del informe, versión semántica del modelo y de la versión de ATT&CK (20.1).
- *Hoy:* semillas fijas, hashes de las etiquetas auditadas, todos los experimentos documentados con script y salida. **Pendiente:** archivo de dependencias bloqueadas y un `Makefile`/script único que regenere las cifras de cabecera.

## 7. Higiene del examen (la mayor debilidad actual)
- **Conjunto de oro escrito por humanos** (30 a 50 consultas) y **acuerdo entre anotadores** (kappa) en una muestra de etiquetas: lo recomienda la revisión externa (`docs/REVISION_EXTERNA.md`). *Hoy:* todo el examen es sintético, del mismo generador que el entrenamiento, sin validación humana. C ya se gastó.
- Exposición de técnicas del examen en el entrenamiento en inglés (documentada y corregida en el registro).

## Criterios propuestos para llamarla "versión final" (a acordar con Miguel)
1. Top-10 reportado con **IC al 95 %** y prueba pareada frente a la versión anterior, sobre un examen **no usado para elegir nada**.
2. **Model Card** y **Datasheet** publicados.
3. **Conjunto de oro humano** medido (aunque sea de 30 consultas) y reportado aparte de los sintéticos.
4. Pruebas de inyección de prompt superadas y modo sin envío a terceros documentado.
5. Pipeline conectado a Qdrant y reproducible con un solo comando.
