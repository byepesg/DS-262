"""Exports the technique vectors from a Qdrant collection into two small files that `curru init` loads: a float32 matrix and the payloads in the same order.
Usage: ~/aegis/.venv/bin/python -I export_vectors.py <qdrant_url> <api_key_file> <collection> <out_dir>"""
import json, sys
import httpx, numpy as np
url, keyfile, col, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
key = open(keyfile).read().strip(); pts = []; off = None
while True:
    r = httpx.post(f"{url}/collections/{col}/points/scroll", headers={"api-key": key}, json={"limit": 256, "with_payload": True, "with_vector": True, **({"offset": off} if off is not None else {})}, timeout=60).json()["result"]
    pts += r["points"]; off = r.get("next_page_offset")
    if off is None: break
pts.sort(key=lambda p: p["id"])
M = np.array([p["vector"] for p in pts], dtype="<f4"); M.tofile(f"{out}/attack-vectors.f32")
meta = {"count": len(pts), "dim": int(M.shape[1]), "distance": "Cosine", "model": "Qwen3-Embedding-4B fine-tuned for ATT&CK mapping (merged); query instruction in config.rs", "attack_version": "20.1",
        "points": [{"id": p["id"], "payload": p["payload"]} for p in pts]}
json.dump(meta, open(f"{out}/attack-vectors.json", "w"), ensure_ascii=False)
print(len(pts), "points,", M.shape, f"{M.nbytes/1e6:.1f} MB")
