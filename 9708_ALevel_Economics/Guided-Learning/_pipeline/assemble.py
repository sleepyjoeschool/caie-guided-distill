"""Assemble final guided-learning deliverables. Text only, machine readable."""
import json, os, glob, shutil, collections

GL = 'D:/Crops/9708_ALevel_Economics/Guided-Learning'
RESULTS = GL + '/_results'
RESULTS_API = GL + '/_results_api'
FINAL = GL + '/crops'

os.makedirs(FINAL, exist_ok=True)

rows = []
for p in sorted(glob.glob(RESULTS + '/*.jsonl')) + sorted(glob.glob(RESULTS_API + '/*.jsonl')):
    rows += [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
rows.sort(key=lambda r: r['crop_id'])

# 1. single consolidated machine-readable file
with open(GL + '/guided_learning_crops.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
with open(GL + '/guided_learning_crops.json', 'w', encoding='utf-8') as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)

# 2. per-chapter folders with one JSONL each
os.makedirs(FINAL, exist_ok=True)
by_chapter = collections.defaultdict(list)
for r in rows:
    by_chapter[r['chapter']].append(r)
chapter_index = []
for ch in sorted(by_chapter):
    name = by_chapter[ch][0]['chapter_name']
    folder = FINAL + '/Chapter ' + str(ch).zfill(2)
    os.makedirs(folder, exist_ok=True)
    path = folder + '/chapter_' + str(ch).zfill(2) + '.jsonl'
    with open(path, 'w', encoding='utf-8') as f:
        for r in by_chapter[ch]:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    chapter_index.append({'chapter': ch, 'chapter_name': name, 'crops': len(by_chapter[ch]),
                          'file': path.replace('\\', '/')})

# 3. per-topic index with counts and flags
topic_index = []
by_topic = collections.defaultdict(list)
for r in rows:
    by_topic[r['topic_code']].append(r)
for code in sorted(by_topic, key=lambda c: [int(x) for x in c.split('.')]):
    rs = by_topic[code]
    topic_index.append({
        'topic_code': code,
        'topic_name': rs[0]['topic_name'],
        'chapter': rs[0]['chapter'],
        'level': rs[0]['level'],
        'crops': len(rs),
        'crop_ids': [r['crop_id'] for r in rs],
        'crop_types': sorted(set(r['crop_type'] for r in rs)),
        'question_ids': sorted(set(r['source']['question_id'] for r in rs if r['source'].get('question_id')))
    })

# 4. master index
idx = {
    'title': 'Guided learning crops for a Socratic Economics tutor',
    'subject': 'Economics',
    'syllabus': 'Cambridge International AS & A Level Economics 9708 (2026-2028)',
    'total_crops': len(rows),
    'total_conversation_turns': sum(len(r['conversation']) for r in rows),
    'files': {
        'consolidated_jsonl': 'guided_learning_crops.jsonl',
        'consolidated_json': 'guided_learning_crops.json',
        'protocol': 'PROTOCOL.md',
        'per_chapter_folder': 'crops/Chapter NN/chapter_NN.jsonl'
    },
    'coverage': {
        'subtopics': len(topic_index),
        'levels': dict(collections.Counter(r['level'] for r in rows)),
        'crop_types': dict(collections.Counter(r['crop_type'] for r in rows)),
        'unique_question_ids': len(set(r['source']['question_id'] for r in rows if r['source'].get('question_id'))),
        'crops_with_real_question_id': sum(bool(r['source'].get('question_id')) for r in rows),
        'crops_with_tool_call': sum(bool(r['retrieval']['tools']) for r in rows),
        'crops_with_multi_round_dialogue': sum(r['quality_checks']['multi_round'] for r in rows)
    },
    'framework_alignment': {
        'source': 'Australian Framework for Generative AI in Schools (Commonwealth of Australia, 2023, CC BY 4.0)',
        'principles_used': dict(collections.Counter(t for r in rows for t in r['framework_alignment']['australian_principles']))
    },
    'chapters': chapter_index,
    'topics': topic_index
}
with open(GL + '/INDEX.json', 'w', encoding='utf-8') as f:
    json.dump(idx, f, ensure_ascii=False, indent=1)

# 5. human-readable index (still plain text)
lines = []
lines.append('GUIDED LEARNING CROPS - CAMBRIDGE 9708 ECONOMICS')
lines.append('=' * 60)
lines.append('Socratic tutoring reference for a small language model.')
lines.append('')
lines.append('Total crops: ' + str(len(rows)))
lines.append('Conversation turns: ' + str(sum(len(r['conversation']) for r in rows)))
lines.append('Syllabus subtopics covered: ' + str(len(topic_index)) + ' (all 1.1 to 11.6)')
lines.append('Unique source questions: ' + str(idx['coverage']['unique_question_ids']))
lines.append('Crops with tool calls: ' + str(idx['coverage']['crops_with_tool_call']))
lines.append('')
lines.append('FILES')
lines.append('  guided_learning_crops.jsonl  all crops, one JSON object per line')
lines.append('  guided_learning_crops.json   all crops as one JSON array')
lines.append('  PROTOCOL.md                  authoring schema and rules')
lines.append('  INDEX.json                   machine-readable index')
lines.append('  crops/Chapter NN/            per-chapter JSONL files')
lines.append('')
lines.append('BY CHAPTER')
for c in chapter_index:
    lines.append('  Chapter ' + str(c['chapter']).zfill(2) + ': ' + c['chapter_name'] + ' (' + str(c['crops']) + ' crops)')
lines.append('')
lines.append('BY SUBTOPIC')
for t in topic_index:
    lines.append('  ' + t['topic_code'].ljust(5) + t['topic_name'][:48].ljust(50) +
                 str(t['crops']) + ' crops, ' + ', '.join(t['crop_types']))
open(GL + '/INDEX.txt', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

print('assembled', len(rows), 'crops into', len(chapter_index), 'chapters')
print('files:', GL + '/guided_learning_crops.jsonl', GL + '/INDEX.json', GL + '/INDEX.txt')
