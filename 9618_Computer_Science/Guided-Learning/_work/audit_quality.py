"""Independent quality and grounding audit of generated crops.

Checks structural integrity and cross-references each crop against the source
question record. Run after normalization / indexing.
"""
import json, os, glob, collections, re

BASE = r"D:\Crops\9618_Computer_Science\Guided-Learning"
CROPS = os.path.join(BASE, "crops")
QS = json.load(open(r"D:\Crops\9618_Computer_Science\Crops\classification\questions.json", encoding="utf-8"))
QMAP = {q["id"]: q for q in QS}

STATS = collections.Counter()
FLAGS = []


def flag(fid, code, detail=""):
    FLAGS.append({"file": fid, "flag": code, "detail": detail[:200]})


def main():
    files = sorted(glob.glob(os.path.join(CROPS, "*.json")))
    for fp in files:
        fn = os.path.basename(fp)
        STATS["files"] += 1
        try:
            c = json.load(open(fp, encoding="utf-8"))
        except Exception as e:
            flag(fn, "bad_json", str(e)); continue
        src = c.get("source", {})
        q = QMAP.get(src.get("question_id"))
        if not q:
            flag(fn, "unknown_question_id", str(src.get("question_id"))); continue
        # metadata consistency with source record
        for a, b in [("paper", "paper"), ("variant", "variant"), ("year", "year"),
                     ("series", "series"), ("question_number", "question_number")]:
            if src.get(a) != q.get(b):
                flag(fn, "meta_mismatch_" + a, "%r vs %r" % (src.get(a), q.get(b)))
        if c.get("syllabus", {}).get("topic_code") != q.get("topic_code"):
            flag(fn, "topic_mismatch")
        # conversation audit
        conv = c.get("conversation", [])
        turns = len(conv)
        STATS["turns_total"] += turns
        if turns < 8: flag(fn, "short_dialogue", str(turns))
        roles = [t.get("role") for t in conv]
        for i, t in enumerate(conv):
            if t.get("role") not in {"student", "tutor", "tool"}:
                flag(fn, "bad_role", str(t.get("role")))
            if t.get("role") == "tutor" and t.get("tool_call") and "text" in t:
                flag(fn, "tool_call_with_text", str(i))
            if t.get("role") == "tool" and "text" not in t:
                flag(fn, "tool_no_text", str(i))
            if t.get("role") == "student" and len(str(t.get("text", ""))) > 500:
                flag(fn, "long_student_turn", str(i))
        tc = [t for t in conv if t.get("role") == "tutor" and t.get("tool_call")]
        if not tc: flag(fn, "no_tool_call")
        if tc and any(t["turn"] > 4 for t in tc):
            STATS["late_tool_call"] += 1
        # tool path grounding
        for t in tc:
            args = t["tool_call"].get("arguments", {})
            p = str(args.get("path", ""))
            if p and ("9618" not in p or ("Paper 1" not in p and "Paper 2" not in p and
                                         "Paper 3" not in p and "Paper 4" not in p)):
                flag(fn, "bad_tool_path", p)
        # banned phrases
        blob = json.dumps(c, ensure_ascii=False)
        for b in ["——", "—", "–", "delve", "tapestry", "landscape", "Great question",
                  "I'd be happy", "it is important to note", "In conclusion",
                  "let's dive", "Certainly", "I hope this helps"]:
            if b in blob: flag(fn, "banned_phrase", b)
        # final turn should not contain full worked answer markers dump
        last = str(conv[-1].get("text", "")) if conv else ""
        if len(last) > 900: flag(fn, "long_final_turn", str(len(last)))
        # knowledge check grounded
        kc = c.get("knowledge_check", {})
        if not kc.get("what_a_good_answer_includes"): flag(fn, "empty_knowledge_check")
        STATS["with_tool_call"] += 1 if tc else 0
        STATS["with_insert"] += 1 if q.get("insert_text") else 0
        STATS["with_diagram"] += 1 if q.get("diagram_text") else 0

    report = {
        "stats": dict(STATS),
        "flag_counts": dict(collections.Counter(f["flag"] for f in FLAGS)),
        "flags": FLAGS[:500],
    }
    json.dump(report, open(os.path.join(BASE, "quality_audit.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print("files", STATS["files"], "avg turns",
          round(STATS["turns_total"] / max(1, STATS["files"]), 1))
    print("flags:", report["flag_counts"])
    print("sample:", FLAGS[:10])


if __name__ == "__main__":
    main()
