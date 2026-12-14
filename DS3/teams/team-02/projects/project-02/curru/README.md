# Curru

A SOC triage assistant written in Rust. It turns a flood of security findings into a short list of incidents an analyst can act on, and answers "what technique is this?" in plain language.

Made by students. By **Maracuya** and contributors.

Website: https://maracuya4263.github.io/curru/ · Model weights: https://huggingface.co/Maracuya4263/curru-embed-4b

- **Correlates findings into incidents** with an explainable risk score, on every CPU core (1 million findings in under a second on 8 cores).
- **Finds the matching MITRE ATT&CK technique** from a description, using a fine-tuned embedding model that can run on your own CPU (quantized) or on a GPU service.
- **GraphRAG, not just search:** vector retrieval, then expansion through the ATT&CK knowledge graph (groups, software, mitigations, shortest path to a mitigation), then an optional LLM that writes the answer from that evidence only.
- **Reads Wazuh 5.x** (read-only user, verified TLS) by polling the indexer or through a signed webhook.
- **Optional LLM, privacy first:** IPs, e-mails, user paths and secrets are replaced by tags before anything leaves your machine and restored in the answer.
- **A web console** (incidents, per-incident analysis, chat, a guided "describe with questions" mode) served by the same binary.

## Quick start

You need: Rust, a Qdrant, an embedding server and (optionally) Wazuh and an LLM. Details in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

```bash
# 1. the ATT&CK bundle (pinned to v20.1) and the build
mkdir -p data && curl -fsSL -o data/enterprise-attack.json \
  https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack-20.1.json
cargo build --release -p curru

# 2. an embedding server with the model (see docs/EMBEDDINGS.md), e.g. llama.cpp:
llama-server -m q4b-Q8_0.gguf --embedding --pooling last --port 8097 -c 1024

# 3. configure (asks only for what is missing and tests each connection)
./target/release/curru setup

# 4. load the bundled technique vectors into Qdrant (needs an admin key, once)
./target/release/curru init --admin-key-file path/to/qdrant_admin_key

# 5. go
./target/release/curru check
./target/release/curru serve          # http://127.0.0.1:8000
```

Other commands: `curru search "..."`, `curru ask "..."`, `curru incidents`, `curru ingest` (read Wazuh once), `curru import file.json`.

## Documentation

| | |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | components, data flow and why each choice |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | every setting, secrets handling |
| [docs/API.md](docs/API.md) | HTTP endpoints |
| [docs/EMBEDDINGS.md](docs/EMBEDDINGS.md) | the model, quantization costs, how to serve it |
| [docs/EVALUATION.md](docs/EVALUATION.md) | what was measured, how, and what it does NOT show |
| [docs/MODEL_CARD.md](docs/MODEL_CARD.md) · [docs/DATASHEET.md](docs/DATASHEET.md) | the embedding model and the data behind it, with their limits |
| [docs/SECURITY.md](docs/SECURITY.md) | threat model, privacy, known gaps |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Docker and manual deployment |

## Honest status

Early development. It reproduces its reference implementation exactly on the logic that has tests (incidents, analysis, intent, relevance, catalog, assisted query) and was exercised against a real stack (Qdrant, Wazuh 5.0.0-rc2, a local quantized model, an LLM). What is NOT done or NOT proven is listed in [docs/EVALUATION.md](docs/EVALUATION.md) and [docs/SECURITY.md](docs/SECURITY.md): in short, evaluation data is synthetic or small, there is no login or TLS (it listens on 127.0.0.1), and the embedding weights still need a public home.

## Third-party notices

Curru builds on the MITRE ATT&CK® knowledge base and a derivative of Qwen3-Embedding-4B; see [NOTICE](NOTICE). Curru is not affiliated with or endorsed by MITRE.

## License

[AGPL-3.0-or-later](LICENSE): free and open source. Use it, change it and share it, including inside a company. If you modify Curru and offer it to others over a network, you must publish your changes under the same license. The model weights are a separate work under Apache-2.0.
