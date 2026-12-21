"""Validate the 500 variant crops and build their index."""
import json, os, glob, collections

BASE = r"D:\Crops\9618_Computer_Science\Guided-Learning"
OUT = os.path.join(BASE, "crops_v2")
QLIST = json.load(open(r"D:\Crops\9618_Computer_Science\Crops\classification\questions.json", encoding="utf-8"))
QS = {q["id"]: q for q in QLIST}
SEL = set(json.load(open(os.path.join(BASE, "_work", "variant_selection.json"))))
REQ = ["crop_id","crop_type","version","language","subject","syllabus","source","pedagogy",
       "framework_alignment","tool_definitions","conversation","knowledge_check","metadata"]
BANNED = ["——", "—", "–", "delve", "tapestry", "landscape", "Great question",
          "I'd be happy", "it is important to note", "In conclusion", "let's dive",
          "Certainly", "I hope this helps"]


def validate(c):
    e = []
    for k in REQ:
        if k not in c: e.append("missing:" + k)
    conv = c.get("conversation", [])
    roles = [t.get("role") for t in conv]
    if len(conv) < 8: e.append("few_turns:%d" % len(conv))
    if roles.count("student") < 3: e.append("few_student")
    if "tool" not in roles: e.append("no_tool_turn")
    if not any(t.get("role") == "tutor" and t.get("tool_call") for t in conv): e.append("no_tool_call")
    if len(c.get("tool_definitions", [])) < 3: e.append("few_tool_defs")
    blob = json.dumps(c, ensure_ascii=False)
    for b in BANNED:
        if b in blob: e.append("banned:" + b)
    if c.get("crop_type") != "socratic_guided_learning_variant": e.append("wrong_type")
    if c.get("metadata", {}).get("variant") != 2: e.append("wrong_variant")
    if not c.get("metadata", {}).get("parent_crop_id"): e.append("no_parent")
    src = c.get("source", {})
    q = QS.get(src.get("question_id"))
    if not q: e.append("unknown_question")
    else:
        if c.get("syllabus", {}).get("topic_code") != q.get("topic_code"): e.append("topic_mismatch")
    return e


def main():
    files = sorted(glob.glob(os.path.join(OUT, "*.json")))
    idx = []; issues = []; openings = collections.defaultdict(list)
    for fp in files:
        try: c = json.load(open(fp, encoding="utf-8"))
        except Exception as ex:
            issues.append({"file": os.path.basename(fp), "errors": ["json:" + str(ex)[:100]]}); continue
        errs = validate(c)
        if errs: issues.append({"file": os.path.basename(fp), "errors": errs})
        qid = c.get("source", {}).get("question_id", "")
        conv = c.get("conversation", [])
        idx.append({
            "crop_id": c.get("crop_id"), "parent_question_id": qid,
            "parent_crop_id": c.get("metadata", {}).get("parent_crop_id"),
            "file": os.path.basename(fp), "variant": 2,
            "topic_code": c.get("syllabus", {}).get("topic_code"),
            "topic_name": c.get("syllabus", {}).get("topic_name"),
            "level": c.get("subject", {}).get("level"),
            "turns": len(conv),
            "tool_calls": sum(1 for t in conv if t.get("role") == "tutor" and t.get("tool_call")),
            "valid": not errs,
        })
        if conv: openings[qid].append(str(conv[0].get("text", ""))[:120])
    json.dump(idx, open(os.path.join(BASE, "index_v2.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # compare openings with originals to confirm variation
    same = []
    for qid, texts in openings.items():
        p = os.path.join(BASE, "crops", qid + ".json")
        if os.path.exists(p):
            oc = json.load(open(p, encoding="utf-8"))
            first = str(oc.get("conversation", [{}])[0].get("text", ""))[:120]
            if first in texts: same.append(qid)
    json.dump({"total_files": len(files), "valid": len(files) - len(issues),
               "invalid": len(issues), "issues": issues,
               "missing_from_selection": sorted(QLIST[i]["id"] for i in SEL if QLIST[i]["id"] not in {r["parent_question_id"] for r in idx}),
               "identical_openings_to_original": same},
              open(os.path.join(BASE, "validation_report_v2.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("files", len(files), "valid", len(files) - len(issues), "issues", len(issues))
    print("identical openings", len(same))
    print("levels", collections.Counter(r["level"] for r in idx))
    print("avg turns", round(sum(r["turns"] for r in idx) / max(1, len(idx)), 1))
    print("sample issues", issues[:5])


if __name__ == "__main__":
    main()
