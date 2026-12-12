# Release checklist

What must be true before this repository is made public, and what is known to be missing afterwards. Updated by hand; each line says who can close it.

## Gate A: before making the repository public

| | Item | Owner |
|---|---|---|
| done | License chosen and `LICENSE` in place: AGPL-3.0-or-later (changed from PolyForm Shield 1.0.0 on 2026-11-28, before any outside contribution; the author holds all the copyright) | |
| done | CI green on every push: build, 25 tests, dependency audit | |
| done | No secrets or personal data in the tree (scanned before every commit) | |
| done | Docker build, init, login and search verified end to end | |
| done | README, architecture, configuration, API, embeddings, evaluation, security, deployment, model card, datasheet | |
| done | Hardening: login (Argon2id, lockout), refuses to listen off-loopback without a login, request limits, prompt-injection defenses with tests, sandboxed systemd unit (exposure 1.1/10) | |
| done | Git history rewritten so that no commit carries the maintainer's personal e-mail (contents identical; a local backup bundle of the old history exists outside the repo) | |
| done | License of the weights decided: Apache-2.0 (as the base model). Package ready in `hf-package/` (outside the repo): GGUF Q8_0 and Q4_K_M, LoRA adapter, checksums, LICENSE, NOTICE | |
| **done** 2026-11-28 | Weights uploaded to https://huggingface.co/Maracuya4263/curru-embed-4b (public, Apache-2.0; sizes match the local files byte for byte; base model license confirmed `apache-2.0` through the public Hugging Face API) | maintainer |
| **open** | University policy on student work and use of the institution's name: ask the professor or the relevant office | maintainer |
| **done** 2026-11-28 | GitHub private vulnerability reporting enabled right after the repository became public (API: `enabled: true`). `SECURITY.md` points to it | maintainer |

## Gate B: known gaps that do not block a release but should be stated

- Evaluation data is synthetic or small; there is no human-written gold set and no paired comparison with confidence intervals against a previous version.
- The GraphRAG answer was checked only by objective rules (see EVALUATION.md); nobody has judged its usefulness with analysts.
- TLS is delegated to a reverse proxy; the login lockout is per client address, which is coarse behind a proxy.
- `chrono` is flagged as unmaintained by RustSec (no vulnerability, no fix available).
- Wazuh reading was verified with the `system-auth` integration only.
- The closed-case memory uses a fixed warning threshold (0.85), not a calibrated one.
- Conversation turns (questions and answers) are stored in clear in SQLite for 30 days by default.
