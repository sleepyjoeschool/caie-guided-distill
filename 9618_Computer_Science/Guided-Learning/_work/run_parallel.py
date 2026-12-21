"""Parallel crop generation using a bounded thread pool."""
import json, os, sys, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import gen_crop as G

qs = json.load(open(G.QUESTIONS, encoding="utf-8"))
start = int(sys.argv[1]); end = int(sys.argv[2]); workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
outdir = os.path.join(G.BASE, "crops"); os.makedirs(outdir, exist_ok=True)


def work(idx):
    q = qs[idx]
    fp = os.path.join(outdir, q["id"] + ".json")
    if os.path.exists(fp):
        return idx, q["id"], "skip", []
    last = ""
    for attempt in range(4):
        try:
            crop, errs = G.generate_one(q)
            json.dump(crop, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return idx, q["id"], "ok", errs
        except Exception as e:
            last = str(e)[:250]
    return idx, q["id"], "fail", [last]


results = []
with ThreadPoolExecutor(max_workers=workers) as ex:
    futs = {ex.submit(work, i): i for i in range(start, end)}
    for f in as_completed(futs):
        try:
            r = f.result()
        except Exception as e:
            r = (futs[f], "EXC", "fail", [str(e)[:200]])
        results.append(r)
        print(r[0], r[1], r[2], r[3], flush=True)

results.sort()
logpath = os.path.join(G.BASE, "_work", "gen_log_%d_%d.json" % (start, end))
json.dump([{"index": a, "id": b, "status": c, "errors": d} for a, b, c, d in results],
          open(logpath, "w", encoding="utf-8"), indent=1)
print("DONE", sum(1 for r in results if r[2] == "ok"), "ok;",
      sum(1 for r in results if r[2] == "fail"), "failed")
