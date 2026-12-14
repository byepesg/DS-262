"""Faithfulness checks on the full pipeline (search + graph + LLM) through a running `curru serve`. Objective checks only: it does NOT judge whether prose is "good".
Per answer: did the LLM keep the retrieval signal (does it cite the correct technique when retrieval had it in the top 3?), did it invent ids (the server strikes them as "[ID no verificado]"),
did it break the prompt's rules (numeric scores, more than 150 words, mentioning groups/mitigations that were not asked for), and how long did it take.
Usage: python eval_graphrag.py <server_url> <queries.json> [n]   (queries.json: [{"consulta": ..., "tecnica": "T1110"}, ...]; optional basic auth in $CURRU_AUTH as user:password)"""
import base64, json, os, re, statistics, sys, time, urllib.request
url, path, n = sys.argv[1].rstrip("/"), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 40
data = json.load(open(path)); step = max(1, len(data) // n); sample = data[::step][:n]
hdr = {"Content-Type": "application/json"}
if os.environ.get("CURRU_AUTH"): hdr["Authorization"] = "Basic " + base64.b64encode(os.environ["CURRU_AUTH"].encode()).decode()
rows = []
for q in sample:
    t = time.time()
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat", data=json.dumps({"consulta": q["consulta"]}).encode(), headers=hdr), timeout=120))
    except Exception as e: rows.append({"error": repr(e)[:80]}); continue
    ans, ids = r.get("respuesta") or "", [c["id"] for c in r.get("candidatas", [])]
    gold = q["tecnica"]; fam = gold.split(".")[0]
    rows.append({"modo": r.get("modo"), "intencion": r.get("intencion"), "t": time.time() - t, "ids": ids, "gold": gold, "ans": ans, "n_ids": len(ids),
                 "gold_top3": gold in ids[:3], "gold_top10": gold in ids, "fam_top3": any(i.split(".")[0] == fam for i in ids[:3]),
                 "cites_gold": gold in ans, "cites_fam": bool(re.search(rf"\b{fam}\b", ans)), "cites_top1": bool(ids) and ids[0] in ans,
                 "invented": ans.count("[ID no verificado]"), "score_numbers": bool(re.search(r"\b0[.,]\d{2,}\b|puntaje", re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "", ans), re.I)), "words": len(ans.split()),
                 "unasked": bool(re.search(r"\b[GSM]\d{4}\b", ans)) or bool(re.search(r"(?i)\b(?:APT\d+|grupo\s+[A-Z])", ans))})
ok = [x for x in rows if "error" not in x and x["modo"] == "llm"]; m = len(ok)
pct = lambda k: round(100 * sum(1 for x in ok if x[k]) / max(1, m), 1)
retr3 = [x for x in ok if x["gold_top3"]]
res = {"queries": len(rows), "errors": sum(1 for x in rows if "error" in x), "answered_by_llm": m, "answered_without_llm": sum(1 for x in rows if x.get("modo") == "sin-llm"), "blocked_by_intent_filter": sum(1 for x in rows if x.get("modo") == "regla"),
       "retrieval_gold_in_top3_pct": pct("gold_top3"), "retrieval_gold_in_top10_pct": pct("gold_top10"),
       "answer_cites_top1_pct": pct("cites_top1"), "of_those_with_gold_in_top3__answer_cites_gold_pct": round(100 * sum(1 for x in retr3 if x["cites_gold"]) / max(1, len(retr3)), 1),
       "answers_with_an_invented_id_pct": round(100 * sum(1 for x in ok if x["invented"]) / max(1, m), 1), "invented_ids_total": sum(x["invented"] for x in ok),
       "answers_with_numeric_scores_pct": pct("score_numbers"), "answers_over_150_words_pct": round(100 * sum(1 for x in ok if x["words"] > 150) / max(1, m), 1),
       "answers_mentioning_groups_or_mitigations_unasked_pct": pct("unasked"),
       "latency_s_median": round(statistics.median([x["t"] for x in ok]), 1) if ok else None, "latency_s_p95": round(sorted(x["t"] for x in ok)[int(0.95 * (len(ok) - 1))], 1) if ok else None}
print(json.dumps(res, indent=1))
json.dump(rows, open(os.path.splitext(path)[0] + ".graphrag_rows.json", "w"), ensure_ascii=False)
