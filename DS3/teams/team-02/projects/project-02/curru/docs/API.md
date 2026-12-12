# HTTP API

The console uses these; they are stable and mirror the reference implementation. Errors are `{"detail": "..."}` (422 validation, 429 rate limit, 404, 503). Limits: 30 requests/min per session for search and chat, 60/min for analysis.

| Method and path | Purpose |
|---|---|
| `GET /salud` | health of Qdrant, embeddings, store, Neo4j (if configured), and `faltan`: what is missing and how to fix it |
| `GET /incidentes?limite=` | open incidents, highest risk first, with the tactics catalog. Each incident carries `uniones` (what joined its findings: addresses and accounts), `duplicados` (findings that repeat an event already counted) and, when it was closed before and new findings joined it, `evidencia_nueva` and `caso_previo`. The response has `recortado`, `hallazgos_sin_correlar` and `aviso` when there are more findings than `max_findings` |
| `GET /incidentes/{id}/analisis?sugerir=` | summary, chain grouped by stage, actions, what to look for, graph context |
| `POST /incidentes/{id}/cerrar` | close with `falso_positivo`, `confirmado` or `mitigado` (feeds the memory) |
| `POST /incidentes/{id}/reabrir` | undo a closure |
| `GET /incidentes/{id}/parecidos` | closed cases similar to this incident (it abstains when nothing is similar enough) |
| `GET /avisos/parecidos` | open incidents that closely match a past case |
| `GET /casos/{id}` | a closed case in full |
| `POST /conversar` | `{consulta, sesion_id?, historial?: [{rol, texto}]}` -> `{respuesta, modo, aviso}`. Free conversation with the LLM about the open queue (needs an LLM; if the model fails the queue summary comes back with `modo: "sin-llm"` and the reason in `aviso`) |
| `POST /casos/{id}/excluir` | `{excluir: bool}` keeps a closed case but stops it from being used as a precedent |
| `POST /chat` | `{consulta, sesion_id?, forzar?, tecnica_contexto?}` -> answer, candidates, graph context |
| `POST /buscar` | candidates only |
| `GET /consulta-asistida/formulario` | the guided questionnaire (data, drawn by the console) |
| `POST /consulta-asistida` | `{tipo, respuestas}` -> fused candidates with reasons, related open incidents, follow-up questions |
| `GET /contexto/{tid}` | graph context of one technique |
| `GET /autocompletar?q=` | names and ids (techniques, groups, software, mitigations) |
| `GET /alertas` | stored findings |
| `POST /wazuh/webhook` | one finding; header `x-curru-signature: sha256=<hmac>` over the raw body; body <= 256 KB |
| `POST /calentar` | wakes a hosted embedding service (no-op for local servers) |

Responses carry `"modo": "llm" | "sin-llm" | "regla"` so the console can say how an answer was produced.
