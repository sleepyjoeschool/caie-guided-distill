GUIDED LEARNING CROPS FOR A SOCRATIC ECONOMICS TUTOR
Cambridge International AS & A Level Economics 9708 (syllabus 2026-2028)

WHAT THIS IS
500 machine-readable training and reference records for a small language model that
tutors economics students using a Socratic approach. Each record is one scripted
multi-turn conversation between a student and a tutor, with the tutor's internal
reference notes, OpenAI function-calling tool calls, curriculum alignment, and
Australian Framework tags attached as structured metadata.

The tutor never hands over a finished answer. It asks questions, offers hints,
requests evidence, and scaffolds the student's own reasoning. Every tutor turn
contains a question. Students can ask for a concept, present a wrong idea, paste a
draft, request practice, or ask a follow-up. The simulated model fetches source
material with a tool call before answering, because a small model cannot hold all
the question wording, mark schemes and subject notes in memory.

FILES
  guided_learning_crops.jsonl  all 500 records, one JSON object per line (UTF-8)
  guided_learning_crops.json   the same 500 records as one JSON array
  INDEX.json                   machine-readable index of chapters and subtopics
  INDEX.txt                    plain-text index
  PROTOCOL.md                  the exact authoring schema and rules
  crops/Chapter NN/            per-chapter JSONL files, 11 folders
  _packets/                    source packets used to build the crops
  _results/                    200 original crops, one JSONL per packet
  _results_api/                300 script-generated crops, one JSONL per packet
  _pipeline/                   build, validation, audit, generation and assembly scripts

COVERAGE
  500 crops, 4,311 conversation turns, average 8.6 turns per crop
  50 of 50 syllabus subtopics (1.1 to 11.6), 4 crops per subtopic
  260 AS crops and 240 A Level crops
  6 crop types: question_guidance, concept_guidance, draft_feedback,
  further_query (100 each); practice_quiz and misconception_repair (50 each)
  real question ids from the Cambridge 9708 dataset from the Cambridge 9708 question dataset
  500 out of 500 crops include a tool call with valid OpenAI function-calling
  JSON Schema arguments

RECORD STRUCTURE (top-level keys)
  crop_id, subject, syllabus, syllabus_code, syllabus_year, topic_code,
  topic_name, chapter, chapter_name, level, year_level, mode, crop_type,
  difficulty, student_profile, source, framework_alignment,
  curriculum_alignment, learning_intent, retrieval, conversation,
  internal_reference, quality_checks

TOOL FUNCTIONS USED
  fetch_source_crop, fetch_mark_scheme, fetch_examiner_report,
  fetch_general_knowledge, lookup_syllabus_outcome, verify_calculation
Each tool call is {"type":"function","function":{"name":...,"arguments":{...}}}
and appears both in retrieval.tools and in the matching conversation turn with
identical arguments. Tool results are short verbatim excerpts from the prepared
source packets.

ALIGNMENT
  Cambridge 9708 syllabus outcomes, assessment objectives AO1 to AO4, command
  words, terminology and marking focus are recorded per crop.
  Australian Framework for Generative AI in Schools (Commonwealth of Australia,
  2023, CC BY 4.0): tags such as 1.4 Critical thinking, 1.6 Academic integrity,
  3.3 Explainability and 5.1 Human responsibility are recorded with a behaviour
  note explaining how the crop demonstrates them.

STYLE
  No em dashes, no generic AI filler phrases, no bullets inside dialogue text,
  and no mention of crops, training, models or rubrics in the dialogue. The
  dialogue reads like a patient human tutor.

VALIDATION
  _pipeline/validate.py checks schema, topic and level consistency, minimum
  turns, a question in every tutor turn, zero direct-answer turns, tool-call
  presence and argument validity, existing file paths, real question ids,
  style constraints, and coverage of the six scenario types. Result: 500
  crops, 0 errors.
  _pipeline/llm_audit.py sends sampled transcripts to an external language
  model for a read-only quality verdict. The external model does not run
  commands or access the computer.

USAGE NOTE
  Do not treat internal_reference or quality_checks as student-facing text.
  They are metadata for the training pipeline and for reviewers. The
  conversation array is the Socratic tutoring example.
