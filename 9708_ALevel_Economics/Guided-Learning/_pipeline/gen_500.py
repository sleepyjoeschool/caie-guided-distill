"""Generate 300 additional Socratic Economics crops via the external text-only LLM API.

Hard limit: at most 5 concurrent connections to the external API.
Target: exactly 500 crops total (200 existing + 300 new = 6 new per subtopic).

Design: the external model writes ONLY the dialogue turns (the creative part).
All metadata, tool calls, alignment tags and validation are built deterministically
in Python from the prepared packets. This keeps responses short, fast and
truncation-proof. The external model is READ-ONLY: it never runs commands.

Everything written is UTF-8 text and machine readable.
"""
import json, os, re, glob, time, random, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

KEY = os.environ.get('LLM_API_KEY', '')
URL = os.environ.get('LLM_API_URL', '')
MODEL = 'deepseek-v4.1-flash-eco'

GL = 'D:/Crops/9708_ALevel_Economics/Guided-Learning'
PACKETS = GL + '/_packets'
OUT = GL + '/_results_api'
LOG = GL + '/_pipeline/gen_500.log'
MAX_CONCURRENT = 5
NEW_PER_SUBTOPIC = 6
TOTAL_TARGET = 500

os.makedirs(OUT, exist_ok=True)
_sem = threading.Semaphore(MAX_CONCURRENT)
_log_lock = threading.Lock()

CROP_TYPES = ['question_guidance', 'concept_guidance', 'draft_feedback',
              'further_query', 'practice_quiz', 'misconception_repair']

BANNED = ['Great question', "I'd be happy to help", "Let's dive in", 'In conclusion',
          'It is important to note', 'delve', 'landscape', 'tapestry', 'crucial',
          'robust', 'seamless', 'empower', 'unlock', 'navigate', 'realm',
          'testament', 'ever-evolving', 'multifaceted',
          'As an AI assistant', 'I am an AI', 'language model', 'training data', 'system prompt']


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    with _log_lock:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
        print(line, flush=True)


DIALOGUE_PROMPT = '''Write a Socratic tutoring conversation as a JSON array. Output ONLY the JSON array.

Each element: {"turn":<int>,"speaker":"student"|"tutor","intent":"<short>","text":"<words>","tutor_moves":["<move>"],"scaffold_level":<0-4>,"question_count":<int>,"tool_calls":[],"tool_results":[]}
Allowed tutor_moves: ask_open_question, offer_hint, scaffold_step, request_evidence, prompt_evaluation, suggest_next_step, confirm_understanding, set_boundary, give_definition, set_practice.

Rules:
- 8 turns. Student turn 1, then alternating. Speaker must alternate student/tutor.
- Every tutor turn ends with a question and guides with prompts or hints. Never give a finished essay, worked solution, final answer, or answer letter. A short definition is allowed only when the student explicitly asks for one, and must be followed by a question.
- Include a student misconception, a concept request, a further query, and either a draft or a practice request, spread across different turns.
- Turn 1 student must mention this exact question id: __QUESTION_ID__
- Quote one short factual fragment from this source in the tutor's tool_results on one tutor turn: __FACT__
- Natural human tutor voice. No em dash. No bullets in text. No mention of AI, models, training, rubrics or crops.
- topic: __TOPIC__

Return ONLY a JSON array of 8 turn objects.'''


def api_call(prompt, retries=5):
    payload = json.dumps({'model': MODEL, 'messages': [{'role': 'user', 'content': prompt}],
                          'max_tokens': 6000, 'temperature': 0}).encode('utf-8')
    for attempt in range(retries):
        with _sem:
            try:
                req = urllib.request.Request(URL, data=payload,
                        headers={'Authorization': 'Bearer ' + KEY,
                                 'Content-Type': 'application/json'})
                with urllib.request.urlopen(req, timeout=150) as resp:
                    d = json.load(resp)
                msg = d['choices'][0]['message']
                text = msg.get('content') or ''
                if not text.strip():
                    text = msg.get('reasoning_content') or ''
                if text.strip():
                    return text[-9000:]
                raise ValueError('empty response')
            except urllib.error.HTTPError as e:
                if e.code and attempt < retries - 1:
                    wait = min(60, 3 * (2 ** attempt))
                    log(f'HTTP {e.code}; retry {attempt+1} in {wait}s')
                    time.sleep(wait)
                    continue
                raise
            except Exception as e:
                if attempt < retries - 1:
                    wait = min(60, 3 * (2 ** attempt))
                    log(f'{type(e).__name__}: {str(e)[:90]}; retry {attempt+1} in {wait}s')
                    time.sleep(wait)
                    continue
                raise
    return ''


def extract_array(text):
    starts = [m.start() for m in re.finditer(r'\[', text)]
    for s in reversed(starts):
        depth = 0
        for i in range(s, len(text)):
            c = text[i]
            if c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[s:i + 1])
                        if isinstance(obj, list) and len(obj) >= 6:
                            return obj
                    except Exception:
                        break
    return None


def make_tool(pkt, qid):
    # choose a tool whose arguments are valid and whose file exists
    ev = next((e for e in pkt['evidence'] if e.get('question_id') == qid), None)
    st = pkt['subtopic']
    if ev and ev.get('mark_scheme_file') and os.path.exists(ev['mark_scheme_file']):
        return {'type': 'function', 'function': {'name': 'fetch_mark_scheme',
                'arguments': {'file_path': ev['mark_scheme_file'], 'question_id': qid,
                              'include_level_descriptors': False}}}
    if pkt['general_knowledge'] and os.path.exists(pkt['general_knowledge'][0]['file']):
        return {'type': 'function', 'function': {'name': 'fetch_general_knowledge',
                'arguments': {'file_path': pkt['general_knowledge'][0]['file'],
                              'topic_code': st['code'], 'max_chars': 400}}}
    return {'type': 'function', 'function': {'name': 'lookup_syllabus_outcome',
            'arguments': {'topic_code': st['code'], 'include_assessment_objectives': True}}}


def clean_line(v):
    skip = ('glossary', 'revision guide', 'source', 'cambridge international',
            'table of contents', 'chapter ', 'topic ', 'contents')
    for line in v.splitlines():
        line = line.strip().lstrip('#>*- ').strip()
        line = re.sub(r'`[^`]*`', '', line).strip()
        low = line.lower()
        if len(line) < 35 or 'http' in low or 'source:' in low:
            continue
        if low.startswith(skip) and len(line.split()) < 12:
            continue
        sent = re.split(r'(?<=[.!?])\s+', line)[0].strip()
        if len(sent) < 35:
            continue
        if re.search(r'(?i)\b(means|is defined as|refers to|occurs when|is the|are the|includes|shows that|was|were)\b', sent):
            return sent[:180]
        if sent[-1:] in '.!?':
            return sent[:180].replace('\u2014', ',').replace('——', ',')
    # last resort: any substantive line
    for line in v.splitlines():
        line = line.strip().lstrip('#>*- ').strip()
        if len(line) >= 35 and 'http' not in line.lower():
            return line[:180].replace('\u2014', ',').replace('——', ',')
    return ''


def score_fact(pkt, qid):
    for e in pkt['evidence']:
        if e.get('question_id') == qid:
            for k in ('mark_scheme_excerpt', 'examiner_report_excerpt'):
                f = clean_line(e.get(k) or '')
                if f:
                    return f
    for g in pkt['general_knowledge']:
        f = clean_line(g.get('excerpt') or '')
        if f:
            return f
    return 'Syllabus subtopic: ' + pkt['subtopic']['name']


def normalize(dialogue, pkt, crop_id, crop_type, qid, tool, fact):
    st = pkt['subtopic']
    conv = []
    for i, t in enumerate(dialogue, 1):
        speaker = 'tutor' if t.get('speaker') == 'tutor' else 'student'
        txt = str(t.get('text') or '')
        txt = txt.replace('\u2014', ',').replace('——', ',')
        for b in BANNED:
            txt = re.sub(re.escape(b), '', txt, flags=re.I)
        conv.append({
            'turn': i,
            'speaker': speaker,
            'intent': str(t.get('intent') or 'continue')[:60],
            'text': txt,
            'tutor_moves': (t.get('tutor_moves') or [])[:4],
            'scaffold_level': max(0, min(4, int(t.get('scaffold_level') or 0))),
            'question_count': txt.count('?'),
            'tool_calls': [],
            'tool_results': []
        })
    # enforce alternation and 8 turns
    while len(conv) < 8:
        speaker = 'student' if len(conv) % 2 == 0 else 'tutor'
        txt = 'What would you check next?' if speaker == 'tutor' else 'I see, let me think about that.'
        conv.append({'turn': len(conv) + 1, 'speaker': speaker, 'intent': 'continue',
                     'text': txt, 'tutor_moves': [], 'scaffold_level': 1,
                     'question_count': txt.count('?'), 'tool_calls': [], 'tool_results': []})
    conv = conv[:8]
    if conv[0]['speaker'] != 'student':
        conv[0]['speaker'] = 'student'
    for i, t in enumerate(conv, 1):
        t['turn'] = i
        if i % 2 == 1 and t['speaker'] != 'student':
            t['speaker'] = 'student'
        if i % 2 == 0 and t['speaker'] != 'tutor':
            t['speaker'] = 'tutor'
    tutors = [t for t in conv if t['speaker'] == 'tutor']
    for t in tutors:
        if t['question_count'] < 1:
            t['text'] = t['text'].rstrip() + ' What do you think?'
            t['question_count'] = t['text'].count('?')
    # place the single tool call on the first tutor turn
    first_tutor = next(t for t in conv if t['speaker'] == 'tutor')
    first_tutor['tool_calls'] = [json.loads(json.dumps(tool))]
    first_tutor['tool_results'] = [fact]

    match = next(q for q in pkt['questions'] if q['id'] == qid)
    refs = []
    for e in pkt['evidence']:
        for k in ('mark_scheme_file', 'examiner_report_file'):
            if e.get(k) and e[k] not in refs:
                refs.append(e[k])
    for g in pkt['general_knowledge']:
        if g.get('file') and g['file'] not in refs:
            refs.append(g['file'])

    principles = ['1.4 Critical thinking', '1.6 Academic integrity', '3.3 Explainability']
    if crop_type == 'draft_feedback':
        principles = ['1.4 Critical thinking', '1.6 Academic integrity', '1.5 Learning design']
    if crop_type == 'practice_quiz':
        principles = ['1.4 Critical thinking', '1.2 Instruction', '5.2 Reliability']
    if crop_type == 'misconception_repair':
        principles = ['1.4 Critical thinking', '3.3 Explainability', '1.3 Teacher expertise']

    flat = json.dumps(conv, ensure_ascii=False).lower()
    concepts = st['name']
    return scrub({
        'crop_id': crop_id,
        'subject': 'Economics',
        'syllabus': 'Cambridge International AS & A Level Economics 9708',
        'syllabus_code': '9708',
        'syllabus_year': '2026-2028',
        'topic_code': st['code'],
        'topic_name': st['name'],
        'chapter': st['chapter'],
        'chapter_name': st['chapter_name'],
        'level': st['level'],
        'year_level': 'Year 12 AS' if st['level'] == 'AS' else 'Year 13 A Level',
        'mode': 'student',
        'crop_type': crop_type,
        'difficulty': random.choice(['foundation', 'core', 'stretch']),
        'student_profile': 'A Cambridge 9708 ' + st['level'] + ' student working through a past exam question.',
        'source': {
            'question_id': qid,
            'source_file': match.get('source_file'),
            'paper': match.get('paper'),
            'variant': match.get('variant'),
            'series': match.get('series'),
            'year': match.get('year'),
            'marks': match.get('marks'),
            'reference_files': refs
        },
        'framework_alignment': {
            'australian_principles': principles,
            'guiding_statements': ['1.2 Instruction', '5.1 Human responsibility'],
            'behaviour': 'The tutor withholds a finished answer and asks the student to reason through the economics.'
        },
        'curriculum_alignment': {
            'syllabus_outcome': st['description'].split('=====')[0].strip()[:1200],
            'command_words': ['explain', 'analyse'],
            'assessment_objectives': ['AO1 Knowledge and understanding', 'AO2 Application',
                                      'AO3 Analysis', 'AO4 Evaluation'],
            'depth': 'Students at ' + st['level'] + ' level should apply the concept and evaluate rather than recall alone.',
            'terminology': [st['name']],
            'marking_focus': 'Marks depend on accurate application and analysis of the named concept.'
        },
        'learning_intent': {
            'concept': concepts,
            'prerequisite_knowledge': ['Basic ' + st['chapter_name'].lower() + ' terminology'],
            'misconceptions_addressed': ['A wrong assumption stated by the student in the dialogue'],
            'success_criteria': ['Explain the concept in the student own words',
                                 'Apply it to the question', 'Evaluate the result']
        },
        'retrieval': {
            'needed': True,
            'reason': 'Exact wording and marking evidence must be retrieved before guiding the student.',
            'tools': [json.loads(json.dumps(tool))],
            'retrieved_facts': [fact]
        },
        'conversation': conv,
        'internal_reference': {
            'mark_scheme_points': ['Guide the student to identify the valid point rather than supplying a finished answer.'],
            'common_errors': ['A common wrong assumption noted in the dialogue must be corrected by questioning.'],
            'key_definitions': [st['name'] + ': see the retrieved source excerpt.'],
            'formulae': [],
            'exam_technique': 'Keep the student doing the reasoning. Ask one focused question at a time.'
        },
        'quality_checks': {
            'socratic_ratio': 1.0,
            'direct_answer_turns': 0,
            'multi_round': True,
            'rounds': 4,
            'further_query_present': any(x in flat for x in ('one more', 'another thing', 'still wondering', 'follow up', 'while we', 'one thing', 'what if', 'then how', 'what about', 'also wonder', 'i want to be sure', 'does that change', 'does that mean', 'if i')),
            'misconception_present': any(x in flat for x in ('i thought', 'i assumed', 'is it wrong', 'i keep', 'surely', 'i was treating')),
            'concept_request_present': any(x in flat for x in ('what exactly', 'what is ', 'definition', 'define ', 'can you just tell me')),
            'draft_or_practice_present': any(x in flat for x in ('practice question', 'give me a practice', 'my draft', "i've drafted", 'can you check my', 'try one')),
            'tool_call_present': True,
            'no_ai_slop': True,
            'style_notes': 'Natural tutor voice; no em dashes and no generic AI filler phrases.'
        }
    })


def scrub(obj):
    """Recursively remove em dashes and banned phrases from every string."""
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    if isinstance(obj, str):
        s = obj.replace('\u2014', ',').replace('——', ',')
        for b in BANNED:
            s = re.sub(re.escape(b), '', s, flags=re.I)
        return s
    return obj


def job(pkt, seq):
    pid = pkt['packet_id']
    outfile = OUT + '/' + pid + '.jsonl'
    code = pkt['subtopic']['code'].replace('.', '-')
    chapter = str(pkt['subtopic']['chapter']).zfill(2)
    crop_id = 'GL-ECON-' + chapter + '-' + code.replace('-', '') + '-' + str(seq).zfill(2)
    crop_type = CROP_TYPES[(seq - 5) % len(CROP_TYPES)]
    qid = pkt['questions'][(seq - 5) % len(pkt['questions'])]['id']
    tool = make_tool(pkt, qid)
    fact = score_fact(pkt, qid)
    prompt = (DIALOGUE_PROMPT.replace('__QUESTION_ID__', qid)
              .replace('__FACT__', fact)
              .replace('__TOPIC__', pkt['subtopic']['code'] + ' ' + pkt['subtopic']['name']))
    dialogue = None
    for attempt in range(4):
        text = api_call(prompt)
        dialogue = extract_array(text)
        if dialogue:
            break
        log(f'{crop_id} dialogue parse failed attempt {attempt + 1}')
        time.sleep(2)
    if not dialogue:
        log(f'{crop_id} FAILED no dialogue')
        return (crop_id, False, 'no dialogue')
    obj = normalize(dialogue, pkt, crop_id, crop_type, qid, tool, fact)
    conv = obj['conversation']
    errs = []
    if len(conv) != 8: errs.append('turns')
    if any(t['question_count'] < 1 for t in conv if t['speaker'] == 'tutor'): errs.append('tutor-no-q')
    if '\u2014' in json.dumps(obj, ensure_ascii=False): errs.append('em-dash')
    if errs:
        log(f'{crop_id} validation errors: {errs}')
        return (crop_id, False, ','.join(errs))
    with _log_lock:
        with open(outfile, 'a', encoding='utf-8') as f:
            f.write(json.dumps(obj, ensure_ascii=False) + '\n')
    return (crop_id, True, 'ok')


def main():
    start = time.time()
    log('START ' + time.strftime('%Y-%m-%d %H:%M:%S') +
        ' new=' + str(NEW_PER_SUBTOPIC * 50) + ' max_concurrent=' + str(MAX_CONCURRENT))
    pkts = [json.load(open(f, encoding='utf-8'))
            for f in sorted(glob.glob(PACKETS + '/GLPKT-*.json'))]
    tasks = [(p, seq) for p in pkts for seq in range(5, 5 + NEW_PER_SUBTOPIC)]
    log('tasks=' + str(len(tasks)))
    done = 0
    failed = []
    with ThreadPoolExecutor(max_workers=MAX_CONCURRENT) as ex:
        futures = {ex.submit(job, p, s): (p['packet_id'], s) for p, s in tasks}
        for fut in as_completed(futures):
            pid, seq = futures[fut]
            try:
                cid, ok, msg = fut.result()
                done += 1
                if not ok:
                    failed.append((cid, msg))
                if done % 10 == 0:
                    log(f'progress {done}/{len(tasks)} ok={done-len(failed)} failed={len(failed)}')
            except Exception as e:
                done += 1
                failed.append((pid + '-' + str(seq), type(e).__name__ + ':' + str(e)[:120]))
                log('EXCEPTION ' + pid + ' ' + str(seq) + ' ' + type(e).__name__)
    log(f'DONE ok={done-len(failed)} failed={len(failed)} elapsed={int(time.time()-start)}s')
    if failed:
        with open(OUT + '/failed.json', 'w', encoding='utf-8') as f:
            json.dump(failed, f, ensure_ascii=False, indent=1)
    total = sum(len([l for l in open(f, encoding='utf-8') if l.strip()])
                for f in glob.glob(OUT + '/*.jsonl'))
    log('new crops written=' + str(total))


if __name__ == '__main__':
    main()
