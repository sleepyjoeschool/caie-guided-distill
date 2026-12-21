"""Normalise generated crops: canonical function-calling schemas, consistent metadata,
and removal of any stray tool names. Run after generation completes."""
import json, os, glob, re

BASE = r"D:\Crops\9618_Computer_Science\Guided-Learning"
CROPS = os.path.join(BASE, "crops")

TOOL_DEFS = [
    {
        "type": "function",
        "function": {
            "name": "fetch_file_content",
            "description": "Fetch the verbatim text of a question paper, mark scheme or insert from the local 9618 crop store. Use this before answering so that every hint is grounded in the real paper wording.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Full local path to the source text file, for example D:/Crops/9618_Computer_Science/Crops/Paper 1/9618_s21_qp_11.txt"},
                    "reason": {"type": "string", "description": "Why the file content is needed at this point in the dialogue"},
                    "section_hint": {"type": "string", "description": "Optional question part or page to focus on, for example Q1(a)(ii)"}
                },
                "required": ["path", "reason"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_syllabus_outcome",
            "description": "Look up the published 9618 syllabus outcome wording for a topic or subtopic so the tutor stays inside the specification and uses the right depth and terminology for the student's level.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic_code": {"type": "string", "description": "Top-level syllabus topic number, for example 1 or 11"},
                    "subtopic": {"type": "string", "description": "Subtopic name or code, for example Multimedia Graphics or 1.3"}
                },
                "required": ["topic_code", "subtopic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_mark_scheme_summary",
            "description": "Return a short summary of how marks are allocated for one question part, without revealing a complete model answer. Used to decide how many distinct ideas to prompt for.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question_id": {"type": "string", "description": "The classified question id, for example 9618_s21_qp_11_q1"},
                    "part": {"type": "string", "description": "Question part to summarise, for example (a)(ii) or (c)"}
                },
                "required": ["question_id", "part"]
            }
        }
    }
]
CANON = {d["function"]["name"] for d in TOOL_DEFS}


def main():
    changed = 0
    for fp in sorted(glob.glob(os.path.join(CROPS, "*.json"))):
        c = json.load(open(fp, encoding="utf-8"))
        dirty = False
        if c.get("tool_definitions") != TOOL_DEFS:
            c["tool_definitions"] = TOOL_DEFS
            dirty = True
        for t in c.get("conversation", []):
            tc = t.get("tool_call")
            if tc and t.get("text") == "":
                del t["text"]
                dirty = True
            if tc:
                name = tc.get("name")
                if name not in CANON:
                    if "syllab" in str(name) or "outcome" in str(name):
                        tc["name"] = "lookup_syllabus_outcome"
                    elif "mark" in str(name) or "scheme" in str(name):
                        tc["name"] = "get_mark_scheme_summary"
                    else:
                        tc["name"] = "fetch_file_content"
                    dirty = True
                args = tc.setdefault("arguments", {})
                if tc["name"] == "fetch_file_content":
                    if "path" not in args:
                        src = c.get("source", {})
                        folder = "Paper %d" % src.get("paper", 1)
                        kind = "ms" if "ms" in str(src.get("source_file", "")) else "qp"
                        args["path"] = "D:/Crops/9618_Computer_Science/Crops/%s/%s_%s.txt" % (
                            folder, src.get("source_file", ""), kind)
                        dirty = True
                    if "reason" not in args:
                        args["reason"] = "check the exact paper wording before prompting"
                        dirty = True
                elif tc["name"] == "get_mark_scheme_summary":
                    if "question_id" not in args:
                        args["question_id"] = c.get("source", {}).get("question_id", "")
                        dirty = True
                    if "part" not in args:
                        args["part"] = "(a)"
                        dirty = True
        # canonical pedagogy / source type fields
        if c.get("crop_type") != "socratic_guided_learning":
            c["crop_type"] = "socratic_guided_learning"; dirty = True
        if dirty:
            json.dump(c, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            changed += 1
    print("normalised", changed, "of", len(glob.glob(os.path.join(CROPS, "*.json"))))


if __name__ == "__main__":
    main()
