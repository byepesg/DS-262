# Architecture

```
 Wazuh indexer ──poll──┐                    ┌── Qdrant (technique vectors)
 Wazuh webhook ─signed─┤                    │
                       ▼                    │            ┌── embedding server (llama.cpp / Ollama / hosted)
                 ┌──────────┐   findings    │            │
                 │  SQLite  │◄──────────────┤            │
                 │ findings │               ▼            ▼
                 │  cases   │         ┌────────────────────────┐        ┌────────────┐
                 │  audit   │◄───────►│        curru serve     │───────►│ optional   │
                 └──────────┘         │  incidents · analysis  │ redact │ LLM (any   │
                       ▲              │  chat · assisted query │◄───────│ OpenAI-    │
 ATT&CK STIX ──load────┘              │  memory of closed cases│restore │ compatible)│
 (graph, catalog)  or Neo4j (opt.)    └───────────┬────────────┘        └────────────┘
                                                  ▼
                                            web console
```

## Crates

- **`curru-core`**: the correlation engine (union-find over IP/account within a time window, explainable risk) and the reversible redactor. No I/O, tested against golden output.
- **`curru`**: everything else: ATT&CK catalog, intent filter, relevance policy, incident analysis, assisted query, closed-case memory, clients (embeddings, Qdrant, Wazuh, LLM, Neo4j), SQLite store, HTTP server, setup wizard.

## Data flow of a question

1. **Intent filter** (no LLM, microseconds): greeting / off-topic / too short / "about technique T####" / an observation. The expensive mistake is blocking a real description, so doubtful text is let through and a second layer (minimum score of the best technique) stops it after the search.
2. **Retrieval:** the text is embedded with the same instruction the model was fine-tuned with, and searched in Qdrant. Results are grouped by family (parent + sub-techniques). Searches are cached in memory (10 min) and in SQLite (24 h, keyed by hash, no query text stored).
3. **Graph expansion:** actors (groups and software) that use several candidates, mitigations of the best one, the cheapest path to a mitigation, and 2-hop reach. Built in memory from the STIX bundle, or read from Neo4j when configured (identical shape).
4. **Relevance policy:** groups are named only if the analyst asked, or if a real chain gives clear evidence (>= 3 stages, >= 12 distinct techniques, coverage >= 0.6, margin >= 0.15 over the second group). Mitigations that cover >= 50 techniques are generic and omitted unless requested.
5. **Answer:** an optional LLM writes it from the evidence only (analyst text is delimited as data, redacted before sending, ATT&CK ids not in the evidence are struck out). Without an LLM, a template over the same evidence.

## Why these choices

- **Rust core, parallel:** the correlation step is the only one that scales with traffic; the rest is bound by the embedding model and network.
- **SQLite instead of a database server:** one file, nothing to run. Redis' roles (cache, rate limit) are an in-process cache plus a persistent second level; MongoDB's (findings, closed cases, audit) are SQLite tables. Neo4j is optional: the graph (~1,800 nodes) fits in memory.
- **Embeddings behind an OpenAI-compatible endpoint:** one interface covers llama.cpp, Ollama, vLLM, TEI and hosted services, so a SOC chooses where text is embedded (see EMBEDDINGS.md).
- **The data model is the reference's, key for key:** the web console works unchanged on both implementations.
