# Deployment

## What you need

| | Required | Notes |
|---|---|---|
| Qdrant | yes | holds the 706 technique vectors (`curru init`) |
| An embedding server | yes | the fine-tuned model; see EMBEDDINGS.md |
| ATT&CK STIX bundle | yes | `data/enterprise-attack.json`, v20.1 |
| Wazuh 5.x | no | without it, findings arrive by webhook or `curru import` |
| An LLM | no | without it, answers are a template over the evidence |
| Neo4j | no | the graph is built from the STIX bundle |

## Docker (tested with Docker 29)

`Dockerfile` builds the binary and bundles the console, the technique vectors and the pinned ATT&CK bundle (image ~228 MB, first build ~6 minutes). `compose.yml` runs Qdrant, Curru and (profile `local-embeddings`) a llama.cpp server, on an internal network; only the console is published, on `127.0.0.1:8000`. Curru refuses to start without a login, so the first run creates one.

```bash
mkdir -p models data && cp /path/to/q4b-Q8_0.gguf models/            # the quantized model (see EMBEDDINGS.md)
printf 'CURRU_UID=%s\nCURRU_GID=%s\n' "$(id -u)" "$(id -g)" > .env      # the container runs as YOU, so it can write ./data
cp config.docker.toml data/config.toml                                # edit it if you use Wazuh, Neo4j or an LLM
docker compose --profile local-embeddings run --rm curru passwd       # prints the password ONCE; only its hash is kept
docker compose --profile local-embeddings up -d
docker compose run --rm curru init --assets /opt/curru/assets         # loads the 706 technique vectors into Qdrant (once)
docker compose run --rm curru check
# open http://127.0.0.1:8000  (user admin)
```

If your Qdrant needs an API key, put the admin key in `data/secrets/` and pass `--admin-key-file`. Without the `local-embeddings` profile, point `[embedding].url` at your own server. Without a GPU the model runs on the CPU (see EMBEDDINGS.md for the cost).

## Manual and systemd

Build with `cargo build --release -p curru`, configure with `curru setup`, set the login with `curru passwd`, back up the SQLite file (`[server].store`). `contrib/curru.service` is a sandboxed unit (no capabilities, read-only filesystem except its state directory, system-call filter): `systemd-analyze security --offline=true contrib/curru.service` scores its exposure at 1.1 of 10 ("OK").

## TLS: put a proxy in front

Curru speaks plain HTTP and listens on `127.0.0.1` by default. To reach it from other machines, bind it to loopback and let a reverse proxy terminate TLS, for example with Caddy (automatic certificates):

```
curru.example.org {
    reverse_proxy 127.0.0.1:8000
    header Strict-Transport-Security "max-age=31536000"
}
```

Keep Curru's own login on: Basic credentials are only safe over TLS. **Known limitation:** behind a proxy, every client appears with the proxy's address, so the lockout after 10 failed logins applies to everyone at once (Curru does not read `X-Forwarded-For`, because trusting it would let a client spoof it). Rate-limit logins at the proxy as well.
