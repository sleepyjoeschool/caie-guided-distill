"""Build one source packet per Cambridge 9708 syllabus subtopic.
Everything written is UTF-8 text. No binary output.
"""
import json, os, re, glob, random
from collections import Counter

BASE = 'D:/Crops/9708_ALevel_Economics'
GL = BASE + '/Guided-Learning'
OUT = GL + '/_packets'
ECON = 'D:/ima/ECON/Convert'
random.seed(9708)

os.makedirs(OUT, exist_ok=True)

NOTE_INDEX = {}
for dp, dn, fn in os.walk(ECON):
    for f in fn:
        if f.endswith('.md'):
            NOTE_INDEX.setdefault(f, os.path.join(dp, f).replace('\\', '/'))

topics = json.load(open(BASE + '/ByChap/syllabus_topics.json', encoding='utf-8'))
qs = [json.loads(l) for l in open(BASE + '/Crops/classification/questions.jsonl', encoding='utf-8')]
bychap = json.load(open(BASE + '/_work/bychap_questions.json', encoding='utf-8'))
meta = {q['id']: q for q in bychap}
ms_files = {os.path.basename(p)[:-4] for p in glob.glob(BASE + '/Crops/Mark Schemes/*.txt')}
er_files = {os.path.basename(p)[:-4] for p in glob.glob(BASE + '/Crops/Examiner Reports/*.txt')}

STOP = set('the a an of in on for to and or with at is are was were be been by as from that this these those it its into about which what when how why not but if then than can could would should will may might must each other more most some such only own same so such very also'.split())

def words(s):
    return [w for w in re.findall(r'[a-z]+', s.lower()) if w not in STOP and len(w) > 2]

def pick_questions(topic):
    chapter = int(topic['code'].split('.')[0])
    kw = set(words(topic['name'] + ' ' + topic['description'].split('=====')[0]))
    pool = [q for q in qs if q.get('topic_code') == chapter and 120 <= len(q.get('question_text', '')) <= 1600]
    if len(pool) < 12:
        pool = [q for q in qs if 120 <= len(q.get('question_text', '')) <= 1600]
    scored = []
    for q in pool:
        qw = set(words(q.get('question_text', '')))
        overlap = len(kw & qw)
        # prefer questions with clear educational content, fewer diagram artefacts
        arte = q.get('question_text', '').count('=====') + q.get('question_text', '').count('www.')
        score = overlap * 3 - arte + (1 if q.get('marks') else 0)
        scored.append((score, q))
    scored.sort(key=lambda x: -x[0])
    chosen, seen = [], set()
    for score, q in scored:
        if len(chosen) >= 4:
            break
        key = q['source_file']
        if key in seen:
            continue
        seen.add(key)
        m = meta.get(q['id'], {})
        # question id format: 9708_<sy><yy>_qp_<paper><variant>_q<n>
        mm = re.match(r'^(9708_[smw]\d{2}_qp_\d+)_q\d+$', q['id'])
        exact_src = mm.group(1) if mm else q['source_file']
        chosen.append({
            'id': q['id'], 'source_file': exact_src,
            'paper': m.get('paper', q.get('paper')), 'variant': m.get('variant', q.get('variant')),
            'series': m.get('series', q.get('series')), 'year': m.get('year', q.get('year')),
            'level': m.get('level', q.get('level')), 'marks': m.get('marks', q.get('marks')),
            'question_text': q['question_text'][:1600]
        })
    return chosen

def section_from(text, number, label, ms=False):
    # mark schemes: find question number heading followed by marking content
    if ms:
        pats = [r'(?mi)^\s*' + str(number) + r'\s*[\.\:\s]',
                r'(?mi)^\s*question\s*' + str(number) + r'\b']
        for pat in pats:
            for m in re.finditer(pat, text):
                chunk = text[m.start():m.start() + 1600]
                if len(re.findall(r'(?i)mark|answer|explain|define|award|point|level', chunk)) >= 4:
                    return chunk.strip()
        return text[:900].strip()
    # examiner reports: find "Question N" heading
    m = re.search(r'(?mi)^\s*question\s*' + str(number) + r'\b', text)
    if m:
        return text[m.start():m.start() + 1500].strip()
    # fallback: any "Question N" occurrence
    m = re.search(r'(?i)question\s*' + str(number) + r'\b', text)
    if m:
        return text[m.start():m.start() + 1200].strip()
    return text[:800].strip()

def evidence_for(question):
    src = question['source_file']
    num = int(re.search(r'_q(\d+)$', question['id']).group(1)) if re.search(r'_q(\d+)$', question['id']) else 1
    mm = re.match(r'^(9708_[smw]\d{2})_qp_(\d+)$', src)
    if mm:
        ms_code = mm.group(1) + '_ms_' + mm.group(2)
    else:
        ms_code = src.replace('_qp_', '_ms_')
    er_code = re.sub(r'_qp_\d+$', '_er', src)
    out = {'mark_scheme_file': None, 'mark_scheme_excerpt': None,
           'examiner_report_file': None, 'examiner_report_excerpt': None}
    if ms_code in ms_files:
        path = BASE + '/Crops/Mark Schemes/' + ms_code + '.txt'
        out['mark_scheme_file'] = path.replace('\\', '/')
        out['mark_scheme_excerpt'] = section_from(open(path, encoding='utf-8').read(), num, 'QUESTION', ms=True)
    if er_code in er_files:
        path = BASE + '/Crops/Examiner Reports/' + er_code + '.txt'
        out['examiner_report_file'] = path.replace('\\', '/')
        out['examiner_report_excerpt'] = section_from(open(path, encoding='utf-8').read(), num, 'Question')
    return out

NOTE_MAP = {
 '1.1': ['9708_Definitions_by_Topic_v2.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '1.2': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '1.3': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '1.4': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '1.5': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '1.6': ['9708_Definitions_by_Topic_v2.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '2.1': ['9708_Definitions_by_Topic_v2.md', 'ASA2 formula and definitions.md'],
 '2.2': ['9708_Definitions_by_Topic_v2.md', 'ASA2 formula and definitions.md'],
 '2.3': ['9708_Definitions_by_Topic_v2.md', 'ASA2 formula and definitions.md'],
 '2.4': ['9708_Definitions_by_Topic_v2.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '2.5': ['9708_Definitions_by_Topic_v2.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '3.1': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '3.2': ['Chapter 38 Government Intervention.md', '9708_Definitions_by_Topic_v2.md'],
 '3.3': ['chapter 39 equity and Income Redistribution.md', '8.2 Equity and Redistribution - Q1-30 Method and Explanations.md'],
 '4.1': ['Chapter 41 The Circular Flow of Income.md', '9708_Definitions_by_Topic_v2.md'],
 '4.2': ['Chapter 41 The Circular Flow of Income.md', '9708_Definitions_by_Topic_v2.md'],
 '4.3': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '4.4': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '4.5': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '4.6': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '5.1': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '5.2': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '5.3': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '5.4': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '6.1': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '6.2': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '6.3': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '6.4': ['Economics_for_Cambridge_International_AS_A_level.md', 'ASA2 formula and definitions.md'],
 '6.5': ['Economics_for_Cambridge_International_AS_A_level.md', '9708_Definitions_by_Topic_v2.md'],
 '7.1': ['chapter 30_Topic_7.1_Utility_Revision_Guide.md', 'Chapter 30_Utility.md'],
 '7.2': ['chapter 31_Topic_7.2_Indifference_Curves_Revision_Guide.md', 'chapter 31 indifference curve.md'],
 '7.3': ['chapter 32_Topic_7.3_Efficiency_and_Market_Failure_Revision_Guide.md', 'Chapter 32 - Efficiency and Market Failure.md'],
 '7.4': ['chapter 33_Topic_7.4_Private_Costs_and_Benefits_Revision_Guide.md', 'Chapter 33_Private_costs_and_benefits__externalities_and_social_costs_and_benefits.md'],
 '7.5': ['chapter 34_Topic_7.5_Types_of_Cost_Revenue_and_Profit_Revision_Guide.md', '34.3 economies of scale answer key.md'],
 '7.6': ['chapter 35_Topic_7.6_Different_Market_Structures_Revision_Guide.md', 'A2_Market_Structures_Study_Notes.md'],
 '7.7': ['Chapter 36 Growth and survival of firms.md', '7.7 Growth and Survival of Firms - Q1-30 Method and Explanations.md'],
 '7.8': ['chapter 37 differing Objectives and policies of firms.md', '7.8 Differing Objectives and Policies of Firms - Q1-30 Method and Explanations.md'],
 '8.1': ['Chapter 38 Government Intervention.md', '8.1 Government Policies - Q1-30 Method and Explanations.md'],
 '8.2': ['chapter 39 equity and Income Redistribution.md', '8.2 Equity and Redistribution - Q1-30 Method and Explanations.md'],
 '8.3': ['chapter 40 labour market forces and government intervention.md', '8.3 Labour Market Q1-30 Explanations (EN-CN).md'],
 '9.1': ['Chapter 41 The Circular Flow of Income.md', '9708_Definitions_by_Topic_v2.md'],
 '9.2': ['INTRO TO A2 ECON.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '9.3': ['chapter 40 labour market forces and government intervention.md', '9708_Definitions_by_Topic_v2.md'],
 '9.4': ['9708_Definitions_by_Topic_v2.md', 'INTRO TO A2 ECON.md'],
 '10.1': ['INTRO TO A2 ECON.md', '9708_Definitions_by_Topic_v2.md'],
 '10.2': ['INTRO TO A2 ECON.md', '9708_Definitions_by_Topic_v2.md'],
 '10.3': ['INTRO TO A2 ECON.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '11.1': ['9708_Definitions_by_Topic_v2.md', 'Economics_for_Cambridge_International_AS_A_level.md'],
 '11.2': ['9708_Definitions_by_Topic_v2.md', 'ASA2 formula and definitions.md'],
 '11.3': ['INTRO TO A2 ECON.md', '9708_Definitions_by_Topic_v2.md'],
 '11.4': ['INTRO TO A2 ECON.md', '9708_Definitions_by_Topic_v2.md'],
 '11.5': ['INTRO TO A2 ECON.md', '9708_Definitions_by_Topic_v2.md'],
 '11.6': ['CAIE-A2 Level-Economics - znotes2023.md', '9708_Definitions_by_Topic_v2.md'],
}

def note_excerpt(code):
    out = []
    for name in NOTE_MAP.get(code, ['9708_Definitions_by_Topic_v2.md']):
        path = NOTE_INDEX.get(name)
        if not path or not os.path.exists(path):
            continue
        txt = open(path, encoding='utf-8').read()
        txt = re.sub(r'^---.*?---', '', txt, flags=re.S)
        # take a window around the subtopic code if mentioned, else the first chunk
        m = re.search(r'(?i)' + re.escape(code) + r'\b', txt)
        start = max(0, m.start() - 200) if m else 0
        out.append({'file': path.replace('\\', '/'), 'excerpt': txt[start:start + 1800].strip()})
    return out

FRAMEWORK = """Australian Framework for Generative AI in Schools (Commonwealth of Australia, 2023, CC BY 4.0).
Six principles: 1 Teaching and Learning; 2 Human and Social Wellbeing; 3 Transparency; 4 Fairness; 5 Accountability; 6 Privacy, Security and Safety.
Relevant guiding statements: 1.1 Impact; 1.2 Instruction; 1.3 Teacher expertise; 1.4 Critical thinking; 1.5 Learning design; 1.6 Academic integrity; 2.1 Wellbeing; 2.2 Diversity of perspectives; 2.3 Human rights; 3.1 Information and support; 3.2 Disclosure; 3.3 Explainability; 4.1 Accessibility and inclusivity; 4.2 Equity and access; 4.3 Non-discrimination; 4.4 Cultural and intellectual property; 5.1 Human responsibility; 5.2 Reliability; 5.3 Monitoring; 5.4 Contestability; 6.1 Privacy and data protection; 6.2 Privacy disclosure; 6.3 Protection of student inputs; 6.4 Cyber-security and resilience; 6.5 Copyright compliance.
Socratic crop behaviour must support critical thinking (1.4), academic integrity (1.6), teacher expertise (1.3), explainability of hints (3.3), human responsibility (5.1), reliability (5.2), and protection of student inputs (6.3)."""

manifest = []
for t in topics:
    code = t['code']
    pid = 'GLPKT-' + code.replace('.', '_')
    questions = pick_questions(t)
    evidence = [evidence_for(q) for q in questions]
    packet = {
        'packet_id': pid,
        'syllabus': 'Cambridge International AS & A Level Economics 9708 (2026-2028)',
        'subtopic': {'code': code, 'name': t['name'], 'chapter': t['chapter'],
                     'chapter_name': t['chapter_name'], 'level': t['level'],
                     'description': t['description'].split('=====')[0].strip()},
        'questions': questions,
        'evidence': evidence,
        'general_knowledge': note_excerpt(code),
        'framework': FRAMEWORK,
        'task': {
            'crops_to_write': 4,
            'crop_types': ['question_guidance', 'concept_guidance', 'draft_feedback', 'further_query'],
            'note': 'Use at least three different question ids across the four crops where possible. Every crop must contain a tool call. Keep all paths and question ids exactly as supplied.'
        }
    }
    path = OUT + '/' + pid + '.json'
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(packet, f, ensure_ascii=False, indent=1)
    manifest.append({'packet_id': pid, 'file': path, 'subtopic_code': code,
                     'questions': len(questions), 'evidence': len(evidence),
                     'notes': len(packet['general_knowledge']), 'bytes': os.path.getsize(path)})

with open(OUT + '/_manifest.json', 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1)
print('packets', len(manifest), 'avg bytes', sum(m['bytes'] for m in manifest)//len(manifest))
print('total questions referenced', sum(m['questions'] for m in manifest))