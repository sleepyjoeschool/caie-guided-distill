"""Regenerate structurally broken crops and fix minor quality flags."""
import json, os, glob, re, sys
import gen_crop as G

BASE = G.BASE
CROPS = os.path.join(BASE, "crops")
REPORT = json.load(open(os.path.join(BASE, "validation_report.json"), encoding="utf-8"))
QS = {q["id"]: q for q in json.load(open(G.QUESTIONS, encoding="utf-8"))}

# 1. Regenerate crops that failed structural validation
bad = []
for issue in REPORT["issues"]:
    if any(e.startswith("missing:") for e in issue["errors"]):
        bad.append(issue["file"])
print("regenerating", len(bad), "structural failures", flush=True)
for fn in bad:
    fp = os.path.join(CROPS, fn)
    qid = fn[:-5]
    q = QS[qid]
    for attempt in range(6):
        try:
            crop, errs = G.generate_one(q)
            if any(e.startswith("missing:") for e in errs):
                raise ValueError(str(errs))
            json.dump(crop, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            print(" regenerated", fn, "errors", errs, flush=True)
            break
        except Exception as e:
            print(" retry", fn, str(e)[:120], flush=True)
    else:
        print(" FAILED to regenerate", fn, flush=True)

# 2. Fix banned en dash in otherwise valid crops (replace with comma/space context)
fixed = 0
for fp in glob.glob(os.path.join(CROPS, "*.json")):
    s = open(fp, encoding="utf-8").read()
    if "–" in s or "—" in s:
        s = s.replace("–", "-").replace("—", "-")
        open(fp, "w", encoding="utf-8").write(s)
        fixed += 1
        print(" fixed dash", os.path.basename(fp), flush=True)
print("dash fixes:", fixed)

# 3. Fix bad tool paths (wrong folder casing / .pdf extension)
path_fixed = 0
for fp in glob.glob(os.path.join(CROPS, "*.json")):
    c = json.load(open(fp, encoding="utf-8"))
    dirty = False
    for t in c.get("conversation", []):
        tc = t.get("tool_call")
        if not tc: continue
        args = tc.get("arguments", {})
        p = args.get("path", "")
        if not p: continue
        newp = p.replace("\\", "/")
        newp = newp.replace("D:/Crops/9618_Computer_Science/Inserts/",
                            "D:/Crops/9618_Computer_Science/Crops/Inserts/")
        newp = re.sub(r"\.pdf$", ".txt", newp)
        if newp != p:
            args["path"] = newp; dirty = True
    if dirty:
        json.dump(c, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        path_fixed += 1
print("path fixes:", path_fixed)

# 4. Remove stray text on tool_call turns and add text if tool turn has none
cleaned = 0
for fp in glob.glob(os.path.join(CROPS, "*.json")):
    c = json.load(open(fp, encoding="utf-8"))
    dirty = False
    for t in c.get("conversation", []):
        if t.get("tool_call") and "text" in t and t["text"] != "":
            del t["text"]; dirty = True
    if dirty:
        json.dump(c, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        cleaned += 1
print("tool-turn cleaned:", cleaned)
