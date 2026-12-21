"""Guided-learning crop generator for Cambridge 9618 Computer Science.

Uses an external LLM over HTTP (text generation only; no computer control).
Generates one machine-readable JSON crop per classified past-paper question.
"""
import json, os, sys, time, urllib.request, urllib.error, random

BASE = r"D:\Crops\9618_Computer_Science\Guided-Learning"
QUESTIONS = r"D:\Crops\9618_Computer_Science\Crops\classification\questions.json"
API = os.environ.get("LLM_API_URL", "")
KEY = os.environ.get("LLM_API_KEY", "")
MODEL = "deepseek-v4.1-flash-eco"

SYLLABUS = json.load(open(os.path.join(BASE, "syllabus_topics_full.json"), encoding="utf-8"))
AO = {
    "AO1": "Demonstrate knowledge and understanding of the principles and concepts of computer science, including abstraction, logic, algorithms and data representation.",
    "AO2": "Apply knowledge and understanding of the principles and concepts of computer science, including to analyse problems in computational terms.",
    "AO3": "Design, program and evaluate computer systems to solve problems, making reasoned judgements about these.",
}

# topic_code -> (syllabus section codes, recommended AO)
TOPIC_MAP = {
 1:(["1.1","1.2","1.3"],"AO1"), 2:(["2.1"],"AO1"), 3:(["3.1","3.2"],"AO1"),
 4:(["4.1","4.2","4.3"],"AO1"), 5:(["5.1","5.2"],"AO1"),
 6:(["6.1","6.2"],"AO1"), 7:(["7.1"],"AO1"), 8:(["8.1","8.2","8.3"],"AO1"),
 9:(["9.1","9.2"],"AO2"), 10:(["10.1","10.2","10.3","10.4"],"AO1"),
 11:(["11.1","11.2","11.3"],"AO3"), 12:(["12.1","12.2","12.3"],"AO3"),
 13:(["13.1","13.2","13.3"],"AO1"), 14:(["14.1","14.2"],"AO1"),
 15:(["15.1","15.2"],"AO1"), 16:(["16.1","16.2"],"AO1"),
 17:(["17.1"],"AO1"), 18:(["18.1"],"AO2"), 19:(["19.1","19.2"],"AO2"),
 20:(["20.1","20.2"],"AO3"),
}

FW = """Australian Framework for Generative AI in Schools (2023), 6 principles:
1 Teaching and Learning (1.1 impact, 1.2 instruction, 1.3 teacher expertise, 1.4 critical thinking, 1.5 learning design, 1.6 academic integrity)
2 Human and Social Wellbeing (2.1 wellbeing, 2.2 diversity, 2.3 human rights)
3 Transparency (3.1 information, 3.2 disclosure, 3.3 explainability)
4 Fairness (4.1 accessibility, 4.2 equity, 4.3 non-discrimination, 4.4 cultural/IP)
5 Accountability (5.1 human responsibility, 5.2 reliability, 5.3 monitoring, 5.4 contestability)
6 Privacy, Security and Safety (6.1 privacy/data, 6.2 disclosure, 6.3 input protection, 6.4 cyber-security, 6.5 copyright).
Socratic mode must emphasise 1.4 critical thinking, 1.6 academic integrity, 1.3 teacher expertise, 5.1 human responsibility, 2.1 wellbeing, 6.3 input protection."""

SYSTEM = """You write training/reference material for a Socratic AI tutor for Cambridge International AS & A Level Computer Science 9618.
You are given ONE past-paper question with its mark scheme. Produce ONE JSON object only. No markdown fences, no prose outside JSON.

The tutor behaves like this: it never writes the final answer, never writes an essay, never solves the whole problem in one go. It asks short prompting questions, gives one hint at a time, breaks the problem into small steps, and waits for the student. It uses the student's own words. It aligns with the 9618 syllabus and the mark scheme without giving the marks away at once.

Hard rules:
- Real teacher tone, plain language, short turns. No corporate filler, no cheerleading, no "Great question!", no "I'd be happy to help".
- NEVER use an em dash, an en dash used as punctuation, or the phrases: "delve", "landscape", "tapestry", "crucial", "vital", "it is important to note", "in conclusion", "let's dive in", "certainly", "of course", "I hope this helps". Avoid bullet lists inside dialogue turns; write in sentences.
- Student turns must sound like a real Years 5-12 student: short, sometimes wrong, sometimes confused, sometimes asking for a concept, sometimes pasting a draft, sometimes asking for practice. Vary them. Never write a perfect student.
- Every tutor turn must end with a question or a short instruction that hands the next step back to the student, EXCEPT the final wrap-up turn. In the final wrap-up, do NOT list the answer marks. Summarise only what the student worked out themselves, name the syllabus topic, and tell them to check the mark scheme against their own working.
- Use Socratic moves: clarify the task, recall prior knowledge, break into parts, prompt for a prediction, test a misconception, hint at the mark-scheme idea without stating the full answer, ask the student to explain back.
- At least 6 total turns (3 student + 3 tutor), normally 8-14 turns. At least one tutor tool_call turn occurs BEFORE the first substantive explanation: the small model must fetch the source file content first. Tool calls use OpenAI function calling JSON Schema shape. Available functions: fetch_file_content(path, reason, section_hint), lookup_syllabus_outcome(topic_code, subtopic), get_mark_scheme_summary(question_id, part). The tool output is a short summary written by you with only source-grounded facts.
- Embed at least one of these scenarios: further query, misunderstanding, request for concept, draft feedback, practice quiz request.
- Ground every explanation in the supplied question, mark scheme, syllabus extract and framework. Do not invent exam facts.
- Output valid JSON object with EXACTLY these top-level keys: crop_id, crop_type, version, language, subject, syllabus, source, pedagogy, framework_alignment, tool_definitions, conversation, knowledge_check, metadata.

JSON shape (follow exactly):
{
 "crop_id": "9618-{year}-{seriescode}-q{variant}{qnum}-gsl",
 "crop_type": "socratic_guided_learning",
 "version": "1.0",
 "language": "en",
 "subject": {"code":"9618","name":"Computer Science","board":"Cambridge International AS & A Level","level":"AS|A"},
 "syllabus": {"year":2026,"topic_code":N,"topic_name":"...","syllabus_sections":["x.y"],"assessment_objective":"AO1|AO2|AO3","outcomes":["..." ]},
 "source": {"question_id":"...","source_file":"...","question_number":N,"paper":N,"variant":N,"year":N,"series":"...","question_text_excerpt":"first 400 chars of question text verbatim","mark_scheme_excerpt":"first 400 chars of mark scheme verbatim","insert_used":true|false,"diagram_used":true|false},
 "pedagogy": {"mode":"student_socratic","approach":"guided questioning","target_years":"5-12","max_turns_before_answer":3,"scaffolds":["..."],"socratic_moves":["clarify","recall","chunk","predict","misconception_test","hint","explain_back"],"refusal_patterns":["..."],"staff_mode_note":"Staff can switch to direct mode for lesson planning and admin; this crop is student mode only."},
 "framework_alignment": {"source":"Australian Framework for Generative AI in Schools (2023)","principles":[{"id":"1.4","name":"Critical thinking","how":"..."},{"id":"1.6","name":"Academic integrity","how":"..."},{"id":"1.3","name":"Teacher expertise","how":"..."},{"id":"5.1","name":"Human responsibility","how":"..."}],"guiding_statement_ids":["1.4","1.6","1.3","5.1","2.1","6.3"],"content_filter":"non-educational queries are declined and redirected to the syllabus topic"},
 "tool_definitions":[{"type":"function","function":{"name":"fetch_file_content","description":"...","parameters":{"type":"object","properties":{"path":{"type":"string"},"reason":{"type":"string"},"section_hint":{"type":"string"}},"required":["path","reason"]}}}, ... 3 functions total],
 "conversation":[{"turn":1,"role":"student","text":"..."},{"turn":2,"role":"tutor","text":"..."},{"turn":3,"role":"tutor","tool_call":{"name":"fetch_file_content","arguments":{"path":"...","reason":"...","section_hint":"..."}}},{"turn":4,"role":"tool","text":"..."}, ...],
 "knowledge_check":{"question":"...","what_a_good_answer_includes":["..."],"mark_scheme_link":"...","common_mistakes":["..."]},
 "metadata":{"generated_by":"external-llm-text-only","generator_model":"deepseek-v4.1-flash-eco","grounded_files":["..."],"validation_flags":[]}
}

Conversation notes: roles allowed are student, tutor, tool. A tutor tool_call turn has no "text". The following tool turn has "text" and no tool_call. Use exactly these file paths in path arguments: "D:/Crops/9618_Computer_Science/Crops/Paper 1/9618_s21_qp_11.txt" style, matching question source_file and paper. For Paper 1/2 use "Paper 1"/"Paper 2" folder; Paper 3/4 similar. Mark scheme path uses ms instead of qp.
"""

USER_TMPL = """Generate the guided-learning crop JSON for this question.

Question record:
{record}

Syllabus section info:
{sections}

Assessment objectives:
{aos}

Framework:
{fw}

Remember: output ONE JSON object only, no fences, no commentary. Make the dialogue at least 8 turns and include a tool call early. Never reveal the complete final answer in the dialogue. Keep student turns natural and short. Do not use em dashes.
"""


def call_llm(messages, max_tokens=12000, retries=4):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    for attempt in range(retries):
        try:
            req = urllib.request.Request(API, data=payload, headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + KEY,
            })
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(3 + attempt * 5 + random.random() * 3)


def build_prompt(q):
    sections = {}
    for c in TOPIC_MAP[q["topic_code"]][0]:
        sections[c] = SYLLABUS.get(c, {"name": "", "outcomes": []})
    rec = {
        "id": q["id"], "question_number": q["question_number"], "paper": q["paper"],
        "variant": q["variant"], "level": q["level"], "year": q["year"], "series": q["series"],
        "topic_code": q["topic_code"], "topic_name": q["topic_name"], "subtopic": q["subtopic"],
        "question_text": q["question_text"][:9000],
        "mark_scheme": (q.get("mark_scheme") or "")[:9000],
        "insert_text": (q.get("insert_text") or "")[:3000],
        "diagram_text": (q.get("diagram_text") or "")[:3000],
    }
    return USER_TMPL.format(record=json.dumps(rec, ensure_ascii=False),
                            sections=json.dumps(sections, ensure_ascii=False),
                            aos=json.dumps(AO, ensure_ascii=False), fw=FW)


def clean_json(s):
    s = s.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    return s


def validate(crop, q):
    errs = []
    required = ["crop_id","crop_type","version","language","subject","syllabus","source","pedagogy",
                "framework_alignment","tool_definitions","conversation","knowledge_check","metadata"]
    for k in required:
        if k not in crop: errs.append("missing:" + k)
    conv = crop.get("conversation", [])
    if len(conv) < 6: errs.append("too_few_turns:%d" % len(conv))
    roles = [t.get("role") for t in conv]
    if "tool" not in roles: errs.append("no_tool_turn")
    if not any(t.get("role") == "tutor" and t.get("tool_call") for t in conv): errs.append("no_tool_call")
    if roles.count("student") < 3: errs.append("too_few_student_turns")
    if len(crop.get("tool_definitions", [])) < 3: errs.append("too_few_tool_defs")
    blob = json.dumps(crop, ensure_ascii=False)
    for bad in ["——", "—", "–", "delve", "tapestry", "landscape", "Great question", "I'd be happy",
                "it is important to note", "In conclusion", "let's dive", "Certainly", "I hope this helps"]:
        if bad in blob: errs.append("banned:" + bad)
    return errs


def generate_one(q):
    text = clean_json(call_llm([{"role": "system", "content": SYSTEM},
                                {"role": "user", "content": build_prompt(q)}]))
    crop = json.loads(text)
    errs = validate(crop, q)
    if errs:
        # one repair attempt
        repair = "Fix these validation errors and return the corrected complete JSON only:\n" + json.dumps(errs) + "\nCurrent JSON:\n" + json.dumps(crop, ensure_ascii=False)
        text = clean_json(call_llm([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": build_prompt(q)},
            {"role": "assistant", "content": json.dumps(crop, ensure_ascii=False)},
            {"role": "user", "content": repair},
        ]))
        crop = json.loads(text)
        errs = validate(crop, q)
    return crop, errs


if __name__ == "__main__":
    qs = json.load(open(QUESTIONS, encoding="utf-8"))
    mode = sys.argv[1] if len(sys.argv) > 1 else "test"
    if mode == "test":
        q = qs[0]
        crop, errs = generate_one(q)
        out = os.path.join(BASE, "_work", "sample_crop.json")
        json.dump(crop, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("wrote", out, "errors:", errs)
        print("turns:", len(crop.get("conversation", [])))
    elif mode == "run":
        start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        end = int(sys.argv[3]) if len(sys.argv) > 3 else len(qs)
        outdir = os.path.join(BASE, "crops")
        os.makedirs(outdir, exist_ok=True)
        log = []
        for i in range(start, end):
            q = qs[i]
            fp = os.path.join(outdir, q["id"] + ".json")
            if os.path.exists(fp):
                continue
            for attempt in range(3):
                try:
                    crop, errs = generate_one(q)
                    json.dump(crop, open(fp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
                    log.append({"id": q["id"], "ok": not errs, "errors": errs})
                    print(i, q["id"], "turns", len(crop["conversation"]), "errors", errs, flush=True)
                    break
                except Exception as e:
                    log.append({"id": q["id"], "ok": False, "errors": ["exception:" + str(e)[:200]]})
                    print(i, q["id"], "FAIL", str(e)[:200], flush=True)
                    if attempt == 2:
                        break
                    time.sleep(5)
        json.dump(log, open(os.path.join(BASE, "_work", "gen_log_%d_%d.json" % (start, end)), "w", encoding="utf-8"), indent=1)
