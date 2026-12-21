"""Validate generated guided-learning crops. Text output only."""
import json, os, sys, glob, re, collections

GL = 'D:/Crops/9708_ALevel_Economics/Guided-Learning'
RESULTS = GL + '/_results'
RESULTS_API = GL + '/_results_api'
PACKETS = GL + '/_packets'

BANNED = ['Great question', "I'd be happy to help", "Let's dive in", 'In conclusion',
          'It is important to note', 'delve', 'landscape', 'tapestry', 'crucial',
          'robust', 'seamless', 'empower', 'unlock', 'navigate', 'realm',
          'testament', 'ever-evolving', 'multifaceted', 'As an AI assistant',
          'I am an AI', 'language model', 'training data', 'system prompt']

def load_jsonl(path):
    rows = []
    with open(path, encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                raise ValueError(f'{path}: blank line at {i}')
            rows.append(json.loads(line))
    return rows

def packet_index():
    idx = {}
    for fp in glob.glob(PACKETS + '/GLPKT-*.json'):
        p = json.load(open(fp, encoding='utf-8'))
        idx[p['packet_id']] = p
    return idx

def validate_file(path, pidx):
    errors = []
    rows = load_jsonl(path)
    pid = os.path.basename(path)[:-6]
    pkt = pidx.get(pid)
    if not pkt:
        return [f'unknown packet {pid}'], []
    qids = {q['id'] for q in pkt['questions']}
    files = {q['source_file'] for q in pkt['questions']}
    for e in pkt['evidence']:
        for k in ('mark_scheme_file', 'examiner_report_file'):
            if e.get(k):
                files.add(e[k])
    for gk in pkt['general_knowledge']:
        files.add(gk['file'])
    valid_topic = pkt['subtopic']['code']
    for n, r in enumerate(rows, 1):
        tag = f'{pid}:{n}'
        if r.get('topic_code') != valid_topic:
            errors.append(f'{tag} topic_code {r.get("topic_code")} != {valid_topic}')
        if r.get('mode') != 'student':
            errors.append(f'{tag} mode != student')
        if r.get('chapter') != pkt['subtopic']['chapter']:
            errors.append(f'{tag} chapter mismatch')
        if r.get('level') != pkt['subtopic']['level']:
            errors.append(f'{tag} level mismatch')
        conv = r.get('conversation', [])
        if len(conv) < 6:
            errors.append(f'{tag} only {len(conv)} turns')
        tutors = [t for t in conv if t.get('speaker') == 'tutor']
        if len(tutors) < 3:
            errors.append(f'{tag} only {len(tutors)} tutor turns')
        for t in tutors:
            if t.get('question_count', 0) < 1:
                errors.append(f'{tag} tutor turn {t.get("turn")} has no question')
            if '?' not in t.get('text', '') and '？' not in t.get('text', ''):
                errors.append(f'{tag} tutor turn {t.get("turn")} text has no question mark')
        if r.get('quality_checks', {}).get('direct_answer_turns') != 0:
            errors.append(f'{tag} direct_answer_turns != 0')
        # tool calls
        tools = r.get('retrieval', {}).get('tools', [])
        if not tools:
            errors.append(f'{tag} no retrieval tools')
        for tc in tools:
            fn = tc.get('function', {})
            args = fn.get('arguments', {})
            v = args.get('file_path')
            if v and not os.path.exists(v):
                errors.append(f'{tag} file path does not exist: {v}')
            qid = args.get('question_id')
            if qid and qid not in qids:
                errors.append(f'{tag} unknown question id {qid}')
        flat = json.dumps(r, ensure_ascii=False)
        if '——' in flat or '\u2014' in flat:
            errors.append(f'{tag} em dash present')
        for b in BANNED:
            if b.lower() in flat.lower():
                errors.append(f'{tag} banned phrase: {b}')
        qc = r.get('quality_checks', {})
        for flag in ('multi_round', 'tool_call_present', 'no_ai_slop'):
            if qc.get(flag) is not True:
                errors.append(f'{tag} quality_checks.{flag} not true')
    # coverage across the packet, per protocol section 3 (spread across turns/crops)
    for flag in ('misconception_present', 'concept_request_present', 'further_query_present', 'draft_or_practice_present'):
        if not any(r.get('quality_checks', {}).get(flag) is True for r in rows):
            errors.append(f'{pid} no crop has {flag}')
    return errors, rows

def main():
    pidx = packet_index()
    paths = sorted(glob.glob(RESULTS + '/*.jsonl')) + sorted(glob.glob(RESULTS_API + '/*.jsonl'))
    all_errors = []
    total = 0
    for p in paths:
        errs, rows = validate_file(p, pidx)
        total += len(rows)
        if errs:
            all_errors.append((p, errs))
        print(f'{os.path.basename(p)}: {len(rows)} crops, {len(errs)} errors')
    print(f'TOTAL files {len(paths)}, crops {total}, errors {sum(len(e) for _, e in all_errors)}')
    for p, errs in all_errors[:20]:
        print('FAIL', os.path.basename(p))
        for e in errs[:15]:
            print('  ', e)
    return 1 if all_errors else 0

if __name__ == '__main__':
    sys.exit(main())
