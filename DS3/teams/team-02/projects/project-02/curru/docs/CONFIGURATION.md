# Configuration

`~/.config/curru/config.toml` (or the file named by `$CURRU_CONFIG`). `curru setup` writes it and tests each connection. **Secrets never live in this file**: each is a separate file with mode 0600 under `~/.config/curru/secrets/`, and the config holds only its path.

```toml
[embedding]                      # any server speaking the OpenAI embeddings API
url = "http://127.0.0.1:8097"
model = "curru-embed"
api_key_file = ""                # optional
# instruction = "..."            # the prefix the model was fine-tuned with (default is correct for the bundled vectors)

[qdrant]
url = "http://127.0.0.1:6333"
collection = "aegis_tecnicas"    # `curru init` creates and fills it
api_key_file = "..."             # use a READ-ONLY key here; the admin key is only for `curru init`

[wazuh]                          # optional
url = "https://wazuh.indexer:9200"
user = "curru"                   # a read-only user
password_file = "..."
ca_file = "/path/ca.pem"
resolve = "wazuh.indexer=127.0.0.1:9200"   # reach the certificate name at a local address WITHOUT disabling verification
index = "wazuh-findings-v5-*"
min_level = 0                    # 0 keeps informational findings (a successful login is "informational")

[neo4j]                          # optional: otherwise the graph is built from the STIX bundle
url = "http://127.0.0.1:7474"    # the HTTP port, not bolt
user = "neo4j"
password_file = "..."

[llm]                            # optional: any OpenAI-compatible chat endpoint
name = "ollama"
url = "http://127.0.0.1:11434/v1"
model = "qwen3:8b"
api_key_file = ""

[server]
bind = "127.0.0.1:8000"
store = "~/.local/share/curru/curru.db"
stix = "~/.local/share/curru/enterprise-attack.json"
web = "web"
shared_ips = []                  # office NAT, scanners: never used to join findings into one incident
link_private_ips = true          # join findings through 10.x / 172.16-31.x / 192.168.x / fc00::/7. false for a flat network behind one gateway
max_incident_hours = 168         # no incident spans more than this, however findings chain together
max_findings = 50000             # newest findings that are correlated; the console says when there are more
poll_secs = 60                   # 0 = do not poll Wazuh; after the first read only new findings are requested
max_cases = 100000               # closed cases the memory compares against
webhook_secret_file = ""         # without it the webhook is disabled
retention_days = 30              # conversation turns (0 = forever)
audit_retention_days = 180       # audit log (0 = forever)
finding_retention_days = 0       # findings (0 = forever); closed cases keep their own snapshot
stix_sha256 = ""                 # optional: refuse to start if the ATT&CK bundle is not the one you pinned
```

**Addresses that never join findings:** loopback (`127.0.0.1`, `::1`), unspecified (`0.0.0.0`, `::`), link-local, multicast and broadcast, in every spelling (`::ffff:1.2.3.4` is `1.2.3.4`). Private addresses do join by default: in the real lab data 308 of the 582 findings that carry an address come from RFC 1918 hosts, one of them 160 times, and an internal host attacking the network is a real source. If everything behind one NAT or gateway shows up as one address, list it in `shared_ips` or set `link_private_ips = false`.

An older configuration keeps loading: missing `[server]` fields take their defaults.

## LLM choices

Local (Ollama) sends nothing out. Hosted free tiers differ: some may use prompts for training and they have daily limits, so check the provider's terms. Whatever you pick, redaction runs first. Reasoning models may spend a small token budget thinking and return no text; `curru check` reports that.
