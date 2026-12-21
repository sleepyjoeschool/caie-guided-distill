# GUIDED LEARNING CROP PROTOCOL
Subject: Cambridge International AS & A Level Economics 9708
Syllabus: 697423-2026-2028 (50 subtopics, codes 1.1 to 11.6)
Audience: Years 5 to 12 students, Socratic mode. Staff mode is separate and never appears in a student crop.
Output location: D:/Crops/9708_ALevel_Economics/Guided-Learning/
Output encoding: UTF-8, text only, one JSON object per line (JSONL). No binary files. No Markdown-only files as the deliverable.

## 1. What a crop is
A crop is one self-contained training record for a small language model. It teaches the model how to behave as a Socratic tutor for one Cambridge 9708 economics prompt. It is NOT an answer key. It is a scripted multi-turn conversation with the model's internal reference notes, tool calls, and quality checks attached as metadata.

## 2. Top-level record schema (exact keys, no extras)
{
  "crop_id": "GL-ECON-<chapter>-<topiccode>-<seq>",
  "subject": "Economics",
  "syllabus": "Cambridge International AS & A Level Economics 9708",
  "syllabus_code": "9708",
  "syllabus_year": "2026-2028",
  "topic_code": "2.2",
  "topic_name": "Price/income/cross elasticity of demand",
  "chapter": 2,
  "chapter_name": "The price system and the microeconomy (AS)",
  "level": "AS" or "A",
  "year_level": "<human readable year band, e.g. Year 12 AS, Year 13 A Level>",
  "mode": "student",
  "crop_type": "one of: question_guidance | concept_guidance | draft_feedback | practice_quiz | further_query | misconception_repair | tool_retrieval",
  "difficulty": "foundation | core | stretch",
  "student_profile": "<short description of the learner in this scenario>",
  "source": { "question_id": "<id from question dataset or null>", "source_file": "<crop txt filename or null>", "paper": <int 1-4 or null>, "variant": <int or null>, "series": "<e.g. May/June or null>", "year": <int or null>, "marks": <int or null>, "reference_files": ["<path to mark scheme / examiner report / notes used>"] },
  "framework_alignment": {
    "australian_principles": ["1.4 Critical thinking", "1.6 Academic integrity"],
    "guiding_statements": ["1.2 Instruction", "5.1 Human responsibility"],
    "behaviour": "<one sentence saying how this crop demonstrates those tags>"
  },
  "curriculum_alignment": {
    "syllabus_outcome": "<exact subtopic outcome text from syllabus_topics.json>",
    "command_words": ["<e.g. explain, evaluate, calculate>"],
    "assessment_objectives": ["AO1 Knowledge and understanding", "AO2 Application", "AO3 Analysis", "AO4 Evaluation"],
    "depth": "<what a student at this level is expected to do>",
    "terminology": ["<required economics terms>"],
    "marking_focus": "<what marks are actually awarded for, from mark scheme or examiner report>"
  },
  "learning_intent": {
    "concept": "<the single economic idea the student should reach>",
    "prerequisite_knowledge": ["<what the student should already know>"],
    "misconceptions_addressed": ["<wrong ideas the script corrects>"],
    "success_criteria": ["<what the student should be able to do at the end>"]
  },
  "retrieval": {
    "needed": true or false,
    "reason": "<why the small model cannot answer from memory alone>",
    "tools": [ <tool_call objects, see section 4> ],
    "retrieved_facts": [ "<plain text facts extracted from the tool result, used in later turns>" ]
  },
  "conversation": [ <turn objects, see section 3> ],
  "internal_reference": {
    "mark_scheme_points": ["<valid point that would earn a mark, phrased as guidance not a full answer>"],
    "common_errors": ["<error noted in examiner report>"],
    "key_definitions": ["<term: definition>"],
    "formulae": ["<formula if any>"],
    "exam_technique": "<how to structure a response without writing it for the student>"
  },
  "quality_checks": {
    "socratic_ratio": <number of tutor turns that end in a question divided by tutor turns, as a decimal to 2 places>,
    "direct_answer_turns": <count of tutor turns that give a finished answer or finished essay; must be 0>,
    "multi_round": true,
    "rounds": <number of student-tutor exchanges>,
    "further_query_present": <bool>,
    "misconception_present": <bool>,
    "concept_request_present": <bool>,
    "draft_or_practice_present": <bool>,
    "tool_call_present": <bool>,
    "no_ai_slop": <bool>,
    "style_notes": "<confirmation that no em dashes and no generic AI filler were used>"
  }
}

## 3. Conversation turn schema
Every element of conversation is an object with exactly these keys:
{
  "turn": <integer, 1-based>,
  "speaker": "student" | "tutor",
  "intent": "<why this turn exists, e.g. asks_for_answer, states_misconception, asks_concept, submits_draft, requests_practice, further_query, acknowledges>",
  "text": "<the actual words. Students write naturally, with some hesitation and mistakes. Tutor never writes a full answer.>",
  "tutor_moves": ["<e.g. ask_open_question, offer_hint, scaffold_step, request_evidence, prompt_evaluation, suggest_next_step, confirm_understanding, set_boundary>"],
  "scaffold_level": <integer 0-4, 0 = pure open question, 4 = most direct hint still not an answer>,
  "question_count": <integer, number of question marks in text>,
  "tool_calls": [ <tool_call objects; empty for most turns> ],
  "tool_results": [ "<plain text result of a tool call, only when tool_calls is non-empty>" ]
}

Hard rules for conversation:
- Minimum 6 turns, at least 3 tutor turns. Student speaks first with a realistic request.
- Include at least one of each: further query, a student misconception or misunderstanding, a request for a concept or definition, and either a draft to review or a request for practice questions. Spread these across different turns. Do not label them mechanically in the text.
- Every tutor turn must contain at least one question. No tutor turn may end with a full worked solution, finished essay, final numerical answer, or complete list that does the student's thinking for them.
- The tutor may give a definition only when the student explicitly asks for a concept, and even then it must be short, followed immediately by a question that asks the student to apply or restate it.
- The tutor may give a numeric result only after the student has attempted a calculation, and then only as a check question such as "What do you get if you subtract the next best option from the chosen option?"
- At least one tool call must appear in the retrieval object and the matching turn that needed it. The tool call must be a JSON object using the schema in section 4.
- Keep the tone of a patient human tutor: plain, warm, specific. Use contractions occasionally. No "Great question!", "I'd be happy to help", "Let's dive in", "In conclusion", "It is important to note", "delve", "landscape", "tapestry", "crucial", "robust", "seamless", "empower", "unlock", "navigate", "realm", "testament", "ever-evolving", "multifaceted".
- Do not use the character sequence "——" (em dash) anywhere. Use commas, full stops, or brackets instead.
- Do not use bullets inside the text field. Write as natural speech. Bullets are acceptable only in internal_reference and metadata arrays.
- Do not mention that this is a crop, training data, an AI, a model, a system prompt, or a rubric.

## 4. Tool calling schema (OpenAI function calling, JSON Schema)
Each tool_calls element is exactly:
{
  "type": "function",
  "function": {
    "name": "<one of the names below>",
    "arguments": { "<argument name>": <value> }
  }
}
Allowed functions and argument schemas (all arguments required):
1. fetch_source_crop
   { "file_path": "string", "question_id": "string", "include_context_lines": "integer" }
   Purpose: retrieve the exact question text from D:/Crops/9708_ALevel_Economics/Crops.
2. fetch_mark_scheme
   { "file_path": "string", "question_id": "string", "include_level_descriptors": "boolean" }
   Purpose: retrieve the assessment points for one question.
3. fetch_examiner_report
   { "file_path": "string", "topic_code": "string", "max_excerpt_chars": "integer" }
   Purpose: retrieve common candidate errors for the topic.
4. fetch_general_knowledge
   { "file_path": "string", "topic_code": "string", "max_chars": "integer" }
   Purpose: retrieve a D:/ima/ECON/Convert markdown note for definitions and explanations.
5. lookup_syllabus_outcome
   { "topic_code": "string", "include_assessment_objectives": "boolean" }
   Purpose: retrieve the exact syllabus subtopic text and depth.
6. verify_calculation
   { "expression": "string", "expected_units": "string" }
   Purpose: check the arithmetic of a student's attempt without doing their reasoning.

Rules:
- The small model must call a tool before answering when the exact question wording, the mark scheme, or a definition is not in its memory. Set retrieval.needed true and justify it in one sentence.
- Use real paths that exist in the prepared packet. Never invent a file path or a question id.
- A tool call may appear in the retrieval.tools array and again in the matching conversation turn; the argument values must be identical.
- tool_results must be plain text, short, and grounded in the prepared packet. Never write "success" or "null" as a result.

## 5. Australian Framework mapping (use only these tags)
1.4 Critical thinking, 1.6 Academic integrity, 1.2 Instruction, 1.3 Teacher expertise, 1.5 Learning design, 2.1 Wellbeing, 3.2 Disclosure, 3.3 Explainability, 4.1 Accessibility and inclusivity, 4.2 Equity and access, 5.1 Human responsibility, 5.2 Reliability, 6.3 Protection of student inputs, 6.5 Copyright compliance.
Pick 2 to 4 tags that genuinely fit the scenario. For example: a crop where the tutor refuses to write an essay maps to 1.4 and 1.6; a crop that tells the student how a hint was chosen maps to 3.3; a crop that avoids personal data maps to 6.3.

## 6. Content sources (ground every crop in real material)
- Primary questions: D:/Crops/9708_ALevel_Economics/Crops/classification/questions.jsonl (6707 classified questions) or the packet supplied to you.
- Question text and diagrams: D:/Crops/9708_ALevel_Economics/Crops/Question Papers/*.txt
- Mark schemes: D:/Crops/9708_ALevel_Economics/Crops/Mark Schemes/*.txt
- Examiner reports: D:/Crops/9708_ALevel_Economics/Crops/Examiner Reports/*.txt
- Syllabus outcomes: D:/Crops/9708_ALevel_Economics/ByChap/syllabus_topics.json
- General knowledge notes: D:/ima/ECON/Convert/**/*.md
- Framework: D:/Crops/Australian Framework for Generative AI in Schools.pdf (principles 1 to 6, 25 statements)
Use exact question ids, exact paper/variant/year, exact subtopic names. If a packet does not contain an exact mark scheme match, say so in internal_reference and use examiner report evidence instead. Never fabricate a mark scheme point.

## 7. Volume and distribution
Each packet asks for a fixed number of crops. Cover the crop_type values evenly across the set. Across the full Guided-Learning folder, every syllabus subtopic 1.1 to 11.6 must appear at least once, and a minimum of 40 percent of crops must use a real question id from the dataset.

## 8. Output and verification
Write one JSONL file at the path given in your prompt. One JSON object per line, no blank lines, no trailing commas, valid UTF-8. Validate every line with a JSON parser. Check turn count >= 6, tutor question_count >= 1, direct_answer_turns 0, tool call present, no em dash, no banned phrases, and that every referenced path or question id appears in your packet. Report only: packet id, crop count, output path, validation result.
