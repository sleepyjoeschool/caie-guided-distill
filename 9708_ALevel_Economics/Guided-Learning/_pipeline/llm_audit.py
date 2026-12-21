"""External LLM quality audit of guided-learning crops.
The API is used for READ-ONLY verification. It never runs commands or controls the computer.
Output: one compact JSON verdict line per crop, plus a summary line.
"""
import json, os, sys, urllib.request, re, glob

KEY = os.environ.get('LLM_API_KEY', '')
URL = os.environ.get('LLM_API_URL', '')
MODEL = 'deepseek-v4.1-flash-eco'
GL = 'D:/Crops/9708_ALevel_Economics/Guided-Learning'

# Short answer format avoids reasoning-token truncation in this small model.
QUESTIONS = [
 ('socratic', 'Does each tutor turn end with a question and guide the student with prompts or hints? Answer YES or NO then one short reason.'),
 ('no_finished_answer', 'Does the tutor avoid writing a finished essay, worked solution or final conclusion? Short definitions the student asked for are allowed. Answer YES or NO then one short reason.'),
 ('natural_voice', 'Is the tutor voice natural and human, with no em dashes and no AI filler phrases? Answer YES or NO then one short reason.'),
 ('economics_accurate', 'Is the economics correct for Cambridge A-Level topic {topic}? Answer YES or NO then one short reason.'),
]

def ask(prompt, max_tokens=500):
    data = json.dumps({'model': MODEL, 'messages': [{'role': 'user', 'content': prompt}],
                       'max_tokens': max_tokens, 'temperature': 0}).encode('utf-8')
    req = urllib.request.Request(URL, data=data,
                                 headers={'Authorization': 'Bearer ' + KEY,
                                          'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as resp:
        d = json.load(resp)
    msg = d['choices'][0]['message']
    content = msg.get('content') or ''
    if content.strip():
        return content[-500:]
    return (msg.get('reasoning_content') or '')[-500:]

def verdict(text):
    # the conclusion is the first standalone YES / NO of the answer
    m = re.search(r'\b(YES|NO)\b', text, flags=re.I)
    if m:
        return m.group(1).upper() == 'YES'
    return None

def audit_record(r):
    conv = [[t.get('speaker'), t.get('text', '')] for t in r.get('conversation', [])]
    topic = str(r.get('topic_code')) + ' ' + str(r.get('topic_name'))
    transcript = json.dumps(conv, ensure_ascii=False)[:5000]
    out = {}
    for key, q in QUESTIONS:
        q = q.format(topic=topic)
        text = ask('Answer briefly. ' + q + '\nTRANSCRIPT:\n' + transcript)
        out[key] = verdict(text)
        out[key + '_reason'] = text[:120]
    out['issues'] = [k for k, v in out.items() if v is False]
    return out

def main():
    paths = sys.argv[1:] or sorted(glob.glob(GL + '/_results/*.jsonl'))
    total, review = 0, 0
    for p in paths:
        rows = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        for r in rows:
            v = audit_record(r)
            total += 1
            bad = v['issues'] or None in (v['socratic'], v['no_finished_answer'],
                                          v['natural_voice'], v['economics_accurate'])
            if bad:
                review += 1
            print(json.dumps({'file': os.path.basename(p), 'crop': r.get('crop_id'),
                              'status': 'REVIEW' if bad else 'PASS',
                              'flags': {k: v[k] for k in ('socratic', 'no_finished_answer',
                                                          'natural_voice', 'economics_accurate')},
                              'issues': v['issues']}, ensure_ascii=False))
    print(json.dumps({'total': total, 'review': review}, ensure_ascii=False))
    return 0 if review == 0 else 2

if __name__ == '__main__':
    sys.exit(main())
