"""Generate 500 SECOND-dialogue variants with a hard cap of 5 concurrent API calls.

Original crops in crops/ are never touched. Output goes to crops_v2/.
"""
import json, os, sys, time, random, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import gen_crop as G

BASE = G.BASE
OUT = os.path.join(BASE, "crops_v2")
ORIG = os.path.join(BASE, "crops")
os.makedirs(OUT, exist_ok=True)

MAX_CONNECTIONS = 5
SEM = threading.Semaphore(MAX_CONNECTIONS)

SEL = json.load(open(os.path.join(BASE, "_work", "variant_selection.json")))
QS = json.load(open(G.QUESTIONS, encoding="utf-8"))

VARIANT_USER = """

VARIANT MODE - this is the SECOND dialogue for this question. The first dialogue already exists.
Write a genuinely different conversation, not a variation of the same script.
- Open with a DIFFERENT student scenario than the one shown below. Choose from: pasted draft for feedback, a concept request about one named term, a request for practice questions, a wrong worked answer to check, or a student who has attempted only one part and is stuck on a later part.
- Choose a DIFFERENT misconception from the first dialogue. Do not reuse the same confusion or the same student opening line.
- Use different phrasing in every tutor turn. The order of hints and the parts covered may differ.
- Keep the same strict JSON schema, the same tool-call requirement, the same grounding rules, the same framework alignment, and the same refusal to give a full answer.
- Set crop_type to "socratic_guided_learning_variant".
- Append metadata.parent_crop_id and metadata.variant = 2.

First dialogue opening and closing (DO NOT COPY):
{previous}
"""


def call(payload_messages, max_tokens=12000, retries=8):
    """Text-only LLM call, guarded by a semaphore so at most 5 are in flight."""
    payload = json.dumps({
        "model": G.MODEL,
        "messages": payload_messages,
        "max_tokens": max_tokens,
        "temperature": 0.85,
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    for attempt in range(retries):
        with SEM:
            try:
                req = urllib_request(payload)
                import urllib.request
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = json.loads(r.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
            except Exception as e:
                err = str(e)
                if attempt == retries - 1:
                    raise
        # backoff outside the semaphore so slots free up
        time.sleep(4 + attempt * 6 + random.random() * 4)


def urllib_request(payload):
    import urllib.request
    return urllib.request.Request(G.API, data=payload, headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + G.KEY,
    })


def previous_summary(q):
    fp = os.path.join(ORIG, q["id"] + ".json")
    if not os.path.exists(fp):
        return "(none)"
    c = json.load(open(fp, encoding="utf-8"))
    conv = c.get("conversation", [])
    if not conv:
        return "(none)"
    out = []
    for t in conv[:2] + conv[-1:]:
        if t.get("role") in ("student", "tutor"):
            out.append(t.get("role") + ": " + str(t.get("text", ""))[:220])
    return "\n".join(out)


def work(idx):
    q = QS[idx]
    fp = os.path.join(OUT, q["id"] + ".json")
    if os.path.exists(fp):
        return idx, q["id"], "skip", []
    last = ""
    for attempt in range(4):
        try:
            user = G.build_prompt(q) + VARIANT_USER.format(previous=previous_summary(q))
            raw = G.clean_json(call([
                {"role": "system", "content": G.SYSTEM},
                {"role": "user", "content": user},
            ]))
            c = json.loads(raw)
            # canonical shape fixes
            c["crop_type"] = "socratic_guided_learning_variant"
            c["crop_id"] = q["id"] + "-v2-gsl"
            c.setdefault("metadata", {})["variant"] = 2
            c["metadata"]["parent_crop_id"] = c.get("source", {}).get("question_id", q["id"])
            c["tool_definitions"] = [
                {
                    "type": "function",
                    "function": {
                        "name": "fetch_file_content",
                        "description": "Fetch the verbatim text of a question paper, mark scheme or insert from the local 9618 crop store so every hint is grounded in the real paper wording.",
                        "parameters": {"type": "object", "properties": {
                            "path": {"type": "string", "description": "Full local path to the source text file"},
                            "reason": {"type": "string", "description": "Why the file content is needed"},
                            "section_hint": {"type": "string", "description": "Optional question part to focus on"}},
                            "required": ["path", "reason"]},
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "lookup_syllabus_outcome",
                        "description": "Look up the published 9618 syllabus outcome wording for a topic or subtopic.",
                        "parameters": {"type": "object", "properties": {
                            "topic_code": {"type": "string", "description": "Syllabus topic number"},
                            "subtopic": {"type": "string", "description": "Subtopic name or code"}},
                            "required": ["topic_code", "subtopic"]},
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_mark_scheme_summary",
                        "description": "Return a short summary of mark allocation for one question part without revealing a full answer.",
                        "parameters": {"type": "object", "properties": {
                            "question_id": {"type": "string", "description": "Classified question id"},
                            "part": {"type": "string", "description": "Question part"}},
                            "required": ["question_id", "part"]},
                    },
                },
            ]
            # strip stray text on tool-call turns, map stray names
            canon = {"fetch_file_content", "lookup_syllabus_outcome", "get_mark_scheme_summary"}
            for t in c.get("conversation", []):
                tc = t.get("tool_call")
                if tc:
                    if t.get("text") == "":
                        del t["text"]
                    if tc.get("name") not in canon:
                        n = str(tc.get("name", ""))
                        if "syllab" in n or "outcome" in n: tc["name"] = "lookup_syllabus_outcome"
                        elif "mark" in n or "scheme" in n: tc["name"] = "get_mark_scheme_summary"
                        else: tc["name"] = "fetch_file_content"
                    args = tc.setdefault("arguments", {})
                    if tc["name"] == "fetch_file_content" and (not args.get("path") or ".pdf" in args.get("path", "")):
                        src = c.get("source", {})
                        folder = "Paper %d" % src.get("paper", 1)
                        sf = src.get("source_file", "")
                        args["path"] = "D:/Crops/9618_Computer_Science/Crops/%s/%s_qp.txt" % (folder, sf)
                        if not args.get("reason"): args["reason"] = "check exact paper wording before prompting"
                    if tc["name"] == "get_mark_scheme_summary":
                        if not args.get("question_id"): args["question_id"] = q["id"]
                        if not args.get("part"): args["part"] = "(a)"
            s = json.dumps(c, ensure_ascii=False)
            s = s.replace("——", "-").replace("—", "-").replace("–", "-")
            c = json.loads(s)
            errs = G.validate(c, q)
            if any(e.startswith("missing:") for e in errs):
                raise ValueError("truncated:" + str(errs))
            json.dump(c, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return idx, q["id"], "ok", errs
        except Exception as e:
            last = str(e)[:200]
            print("retry", q["id"], last, flush=True)
    return idx, q["id"], "fail", [last]


if __name__ == "__main__":
    results = []
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else MAX_CONNECTIONS
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work, i): i for i in SEL}
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            print(r[0], r[1], r[2], r[3], flush=True)
    results.sort()
    json.dump([{"index": a, "id": b, "status": c, "errors": d} for a, b, c, d in results],
              open(os.path.join(BASE, "_work", "variant_log.json"), "w", encoding="utf-8"), indent=1)
    print("DONE ok", sum(1 for r in results if r[2] == "ok"),
          "fail", sum(1 for r in results if r[2] == "fail"),
          "skip", sum(1 for r in results if r[2] == "skip"), flush=True)
