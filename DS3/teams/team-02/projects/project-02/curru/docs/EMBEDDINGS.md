# The embedding model

Technique search needs a model that maps a description to ATT&CK. Curru uses **Qwen3-Embedding-4B fine-tuned for that task** (merged weights). The 706 technique vectors in `assets/` were computed with it, so **queries must be embedded with the same model**; any other model needs `curru init` with its own vectors.

## Where text is embedded

Anything that serves `POST /v1/embeddings`: llama.cpp's `llama-server --embedding --pooling last`, Ollama, vLLM, TEI, or a hosted endpoint. Point `[embedding].url` at it. Nothing about the choice leaks into the rest of the system.

## Running it on your own CPU

The weights are 8.0 GB in bf16. Quantizing to GGUF makes them fit and run without a GPU. Measured on an 8-thread CPU with AVX2 only (no AVX-512), reference vectors computed on a GPU, 240 exam queries (120 operator descriptions, 120 alert titles, Spanish):

| | full precision | **Q8_0** (4.3 GB) | Q4_K_M (2.5 GB) |
|---|---|---|---|
| technique correct at rank 1 | 48.3 % | **48.3 %** | 45.4 % |
| in top 3 | 76.7 % | **76.7 %** | 76.2 % |
| in top 10 | 90.4 % | **90.4 %** | 90.0 % |
| similarity of the vector to the reference | | 0.9997 | 0.981 |
| top-10 list overlap with the reference | | 98.5 % | 93.5 % |
| latency per query (median / p95) | | 4.5 s / 7.4 s | 3.8 s / 6.1 s |

**Recommendation: Q8_0.** Q4_K_M is only ~15 % faster and changes the vectors. A 2.9-point drop at rank 1 is within the noise of 240 queries, but the vector similarity shows the model is perturbed. Single run; do not quote it as a confidence interval.

**The honest limit:** ~4 s per new query on a CPU is fine for an analyst typing a sentence and too slow for bulk embedding. With a GPU it is a fraction of that; faster CPUs (AVX-512, more cores) help; repeated queries are served from the cache in about a millisecond.

End-to-end check of the local model against the GPU service it replaces (40 operator queries): same top-1 in 97.5 %, top-10 overlap 98.5 %, same hit rate (90 % of the correct techniques inside the top 10).

## Making the weights available

The merged model is not in this repository (8 GB). Convert and quantize with llama.cpp's `convert_hf_to_gguf.py` and `llama-quantize`; `tools/eval_quant.py` re-runs the comparison above. Publishing the GGUF files somewhere downloadable is still to do.
