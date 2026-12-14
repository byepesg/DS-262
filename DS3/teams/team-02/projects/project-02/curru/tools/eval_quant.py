"""Does quantizing the embedding model hurt retrieval? Embeds the 240 exam queries with a GGUF model served by llama.cpp (/v1/embeddings, OpenAI-compatible)
and compares with the reference vectors computed by the full-precision model on GPU: (a) cosine between the two vectors of the same text, (b) top-1/3/10 accuracy against the stored document vectors.
Usage: python eval_quant.py <model.gguf> <label> <n_queries> [threads]"""
import json, subprocess, sys, time, os, signal
from pathlib import Path
import httpx, numpy as np

AEGIS = Path(os.environ.get("AEGIS_REPO", "~/aegis")).expanduser(); FT = Path(os.environ.get("AEGIS_FT", "~/sdd/aegis-data/ft/q-4b-reportes")).expanduser()
LLAMA = Path(os.environ.get("LLAMA_SERVER", "~/sdd/curru-models/llama.cpp/build/bin/llama-server")).expanduser()
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
gguf, label, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); threads = sys.argv[4] if len(sys.argv) > 4 else "8"

OP = json.loads((AEGIS / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((AEGIS / "tests/espanol/alertas_deepseek.json").read_text())
texts = [a["consulta"] for a in OP] + [a["alerta"] for a in AL]; labels = [a["tecnica"] for a in OP] + [a["tecnica"] for a in AL]
Qref = np.load(FT / "Q_examen.npy"); D = np.load(FT / "E_enr.npy"); ents = json.loads((AEGIS / "colab/bundle_q/ents.json").read_text()); ix = {e: i for i, e in enumerate(ents)}
sel = np.linspace(0, len(texts) - 1, n).astype(int) if n < len(texts) else np.arange(len(texts))      # spread over operator queries and alerts

port = 8097
srv = subprocess.Popen([str(LLAMA), "-m", gguf, "--embedding", "--pooling", "last", "-c", "1024", "-t", threads, "--port", str(port), "--no-webui", "-ub", "512"], stdout=subprocess.DEVNULL, stderr=open(f"/tmp/llama_{label}.log", "w"))
try:
    base = f"http://127.0.0.1:{port}"; t0 = time.time()
    while True:
        try:
            if httpx.get(base + "/health", timeout=2).status_code == 200: break
        except Exception: pass
        if srv.poll() is not None: sys.exit("llama-server died; see /tmp/llama_%s.log" % label)
        time.sleep(1)
    load = time.time() - t0; vecs, lat = [], []
    for i in sel:
        t = time.perf_counter(); r = httpx.post(base + "/v1/embeddings", json={"input": INS + texts[i], "model": "x"}, timeout=300).json(); lat.append(time.perf_counter() - t)
        v = np.array(r["data"][0]["embedding"], dtype=np.float32); vecs.append(v / np.linalg.norm(v))
    Q = np.array(vecs); ref = Qref[sel]
    cos = (Q * ref).sum(1)
    def acc(M):
        o = np.argsort(-(M @ D.T), axis=1)[:, :10]; li = np.array([ix[labels[i]] for i in sel])
        return (o[:, 0] == li).mean(), (o[:, :3] == li[:, None]).any(1).mean(), (o == li[:, None]).any(1).mean()
    a_q, a_r = acc(Q), acc(ref)
    # does the top-10 list change? (overlap with the reference list)
    ov = np.mean([len(set(np.argsort(-(Q[k] @ D.T))[:10]) & set(np.argsort(-(ref[k] @ D.T))[:10])) / 10 for k in range(len(sel))])
    print(json.dumps({"model": label, "queries": int(len(sel)), "load_s": round(load, 1), "latency_ms_median": round(float(np.median(lat)) * 1000), "latency_ms_p95": round(float(np.percentile(lat, 95)) * 1000),
                      "cosine_vs_reference_mean": round(float(cos.mean()), 5), "cosine_min": round(float(cos.min()), 4), "top10_overlap_with_reference": round(float(ov), 3),
                      "top1_quant": round(a_q[0], 3), "top1_reference": round(a_r[0], 3), "top3_quant": round(a_q[1], 3), "top3_reference": round(a_r[1], 3), "top10_quant": round(a_q[2], 3), "top10_reference": round(a_r[2], 3)}))
finally:
    srv.send_signal(signal.SIGTERM); srv.wait(timeout=20)
