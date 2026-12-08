# Índice de documentación

**Entrada:** [README](../README.md) · **Para Esteban (grafo):** [PARA_ESTEBAN.md](PARA_ESTEBAN.md) · **Cifras y límites:** [RESULTADOS.md](RESULTADOS.md)

## Qué es y cómo está hecho
| Documento | Contenido |
|---|---|
| [DISENO_CORRELACION.md](DISENO_CORRELACION.md) | Cómo se agrupan hallazgos en incidentes, el riesgo, y los fallos que se midieron con datos sucios |
| [MEMORIA_INCIDENTES.md](MEMORIA_INCIDENTES.md) | Casos parecidos en Qdrant: diseño, eficiencia hasta 1 millón de puntos, precisión, umbral calibrado |
| [FILTRO_INTENCION.md](FILTRO_INTENCION.md) | Cómo el chat distingue saludo, fuera de tema y consulta de SOC sin LLM |
| [CONSULTA_ASISTIDA.md](CONSULTA_ASISTIDA.md) | Cuestionario guiado para comportamientos sin alerta (contrato para Design) |
| [LLM_GRATIS.md](LLM_GRATIS.md) | Opciones de LLM con API gratuita y sus implicaciones de privacidad |
| [ESTRUCTURAS_DATOS.md](ESTRUCTURAS_DATOS.md) · [BENCHMARKS_DS.md](BENCHMARKS_DS.md) | Las estructuras propias (`aegis.ds`), dónde se usan y su rendimiento medido |
| [BUSQUEDA_EXPERIMENTOS.md](BUSQUEDA_EXPERIMENTOS.md) | Experimentos del buscador (modelos, afinado, evaluación honesta) |

## Integraciones
| Documento | Contenido |
|---|---|
| [WAZUH.md](WAZUH.md) | El adaptador de Wazuh 5.0: esquema real verificado, tres vías de conexión |
| [WAZUH_DOCKER.md](WAZUH_DOCKER.md) | Cómo se levantó Wazuh 5.0 en Docker, qué se verificó y las trampas encontradas |
| [CONTRATO_GRAPHRAG.md](CONTRATO_GRAPHRAG.md) · [CONTRATO_IDS.md](CONTRATO_IDS.md) | Contrato entre buscador, grafo y API; identificadores acordados |

## Diseño
| Documento | Contenido |
|---|---|
| [diseno/](diseno/) | Copia del sistema de diseño (README, pantallas, implementación, tokens, componentes incluidos Curru, ChatEmpty, ChatMessage y Shell) |
| [BRIEF_DISENO.md](BRIEF_DISENO.md) | El encargo original a Claude Design |
| `capturas/` | Capturas de la consola |

## Estado y revisiones
| Documento | Contenido |
|---|---|
| [NOTAS_NOSOTROS.md](NOTAS_NOSOTROS.md) | Lista de trabajo honesta: problemas abiertos, ideas, prioridades |
| [REVISION_EXTERNA.md](REVISION_EXTERNA.md) · [REVISION_EXTERNA_2.md](REVISION_EXTERNA_2.md) · [CRITERIO_AUDITORIA_B.md](CRITERIO_AUDITORIA_B.md) | Revisiones y auditorías del buscador |
| [ESTANDARES_VERSION_FINAL.md](ESTANDARES_VERSION_FINAL.md) | Estándares de la versión final |
| `resultados/` | Salidas crudas de las mediciones (JSON) |
