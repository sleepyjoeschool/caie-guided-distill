"""Validate all generated crops, produce an index and a validation report."""
import json, os, collections, re

BASE = r"D:\Crops\9618_Computer_Science\Guided-Learning"
CROPS = os.path.join(BASE, "crops")
QUESTIONS = r"D:\Crops\9618_Computer_Science\Crops\classification\questions.json"

REQUIRED = ["crop_id","crop_type","version","language","subject","syllabus","source",
            "pedagogy","framework_alignment","tool_definitions","conversation",
            "knowledge_check","metadata"]
BANNED = ["——", "—", "–", "delve", "tapestry", "landscape", "Great question",
          "I'd be happy", "it is important to note", "In conclusion", "let's dive",
          "Certainly", "I hope this helps", "delve into"]


def validate(c):
    e = []
    for k in REQUIRED:
        if k not in c: e.append("missing:" + k)
    conv = c.get("conversation", [])
    roles = [t.get("role") for t in conv]
    if len(conv) < 8: e.append("few_turns:%d" % len(conv))
    if roles.count("student") < 3: e.append("few_student")
    if "tool" not in roles: e.append("no_tool_turn")
    if not any(t.get("role") == "tutor" and t.get("tool_call") for t in conv):
        e.append("no_tool_call")
    if len(c.get("tool_definitions", [])) < 3: e.append("few_tool_defs")
    blob = json.dumps(c, ensure_ascii=False)
    for b in BANNED:
        if b in blob: e.append("banned:" + b)
    fa = c.get("framework_alignment", {})
    if not isinstance(fa.get("principles"), list) or len(fa["principles"]) < 3:
        e.append("framework_principles")
    sc = c.get("source", {})
    for k in ["question_id", "source_file", "question_number", "paper", "variant", "year", "series"]:
        if k not in sc: e.append("source_missing:" + k)
    return e


def main():
    qs = json.load(open(QUESTIONS, encoding="utf-8"))
    files = sorted(f for f in os.listdir(CROPS) if f.endswith(".json"))
    idx = []
    issues = []
    for f in files:
        try:
            c = json.load(open(os.path.join(CROPS, f), encoding="utf-8"))
        except Exception as ex:
            issues.append({"file": f, "errors": ["json:" + str(ex)[:150]]}); continue
        errs = validate(c)
        if errs:
            issues.append({"file": f, "crop_id": c.get("crop_id"), "errors": errs})
        qid = c.get("source", {}).get("question_id", f[:-5])
        conv = c.get("conversation", [])
        idx.append({
            "crop_id": c.get("crop_id"), "question_id": qid, "file": f,
            "topic_code": c.get("syllabus", {}).get("topic_code"),
            "topic_name": c.get("syllabus", {}).get("topic_name"),
            "level": c.get("subject", {}).get("level"),
            "paper": c.get("source", {}).get("paper"),
            "year": c.get("source", {}).get("year"),
            "series": c.get("source", {}).get("series"),
            "turns": len(conv),
            "tool_calls": sum(1 for t in conv if t.get("role") == "tutor" and t.get("tool_call")),
            "valid": not errs,
        })
    # find missing question ids
    have = {r["question_id"] for r in idx}
    missing = [q["id"] for q in qs if q["id"] not in have]
    json.dump(idx, open(os.path.join(BASE, "index.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump({"total_files": len(files), "valid": len(files) - len(issues),
               "invalid": len(issues), "missing_questions": missing,
               "issues": issues},
              open(os.path.join(BASE, "validation_report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("files", len(files), "valid", len(files) - len(issues), "issues", len(issues), "missing", len(missing))
    print("topics:", collections.Counter(r["topic_name"] for r in idx).most_common(5))
    print("levels:", collections.Counter(r["level"] for r in idx))
    print("avg turns:", round(sum(r["turns"] for r in idx) / max(1, len(idx)), 1))
    print("sample issues:", issues[:5])


if __name__ == "__main__":
    main()
