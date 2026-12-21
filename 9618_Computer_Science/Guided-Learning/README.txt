GUIDED LEARNING CROPS - CAMBRIDGE INTERNATIONAL AS & A LEVEL COMPUTER SCIENCE 9618
=================================================================================

PURPOSE
-------
This folder contains 610 machine-readable training and reference crops plus
500 second-dialogue variants (1,110 crops in total) for a Socratic AI tutor.
The tutor guides students in Years 5 to 12 through Cambridge 9618 questions
using open-ended questions, hints and scaffolding. It does not hand over
finished answers, write essays or solve whole problems in one turn.

crops/ holds the first dialogue for every classified question. crops_v2/ holds
a second, genuinely different dialogue for 500 of those questions. Each variant
opens with a different student scenario (a pasted draft, a concept request, a
practice-quiz request, a wrong worked answer to check, or a student stuck on a
later part), uses a different misconception, and never repeats the first
dialogue's opening line. Variants carry crop_type
"socratic_guided_learning_variant", metadata.variant = 2, and
metadata.parent_crop_id pointing back to the original question id.

The crop set was built only from Computer Science material. The sister folder
D:/Crops/9708_ALevel_Economics/Guided-Learning is for Economics and is out of
scope for this run.

FOLDER CONTENTS
---------------
crops/                     One JSON file per classified question, named
                           <question_id>.json (610 files).
crops_v2/                  500 variant dialogues, named <question_id>.json.
                           The same filename in both folders refers to the
                           same question; the content is a different dialogue.
index.json                 Flat index of the 610 first-dialogue crops.
index_v2.json              Flat index of the 500 variant crops.
validation_report.json     Validation of the 610 first-dialogue crops.
validation_report_v2.json  Validation of the 500 variants, including a check
                           that no variant opening repeats its original.
validation_report.json     Validation summary, invalid-file details and any
                           question ids with no crop.
syllabus_reference.json    Machine-readable 2026 syllabus metadata: assessment
                           objectives, subtopic codes and names, and source.
syllabus_topics_full.json  Extracted "Candidates should be able to" outcome
                           text for syllabus sections 1.1 through 20.2.
_work/                     Generation scripts and run logs (not needed by the
                           consuming application).

CROP JSON STRUCTURE (all text, UTF-8, no binary data)
-----------------------------------------------------
crop_id                    Stable id, e.g. 9618-2021-mj-q11-gsl.
crop_type                  socratic_guided_learning.
version                    1.0.
language                   en.
subject                    code, name, board, level (AS or A).
syllabus                   year, topic_code, topic_name, syllabus_sections,
                           assessment_objective (AO1/AO2/AO3), outcomes.
source                     question_id, source_file, question_number, paper,
                           variant, year, series, verbatim excerpts of the
                           question and mark scheme, insert/diagram flags.
pedagogy                   mode, approach, target_years, scaffolds,
                           socratic_moves, refusal_patterns, staff_mode_note.
framework_alignment        Australian Framework principle ids, how each is
                           enacted, guiding statement ids, content_filter.
tool_definitions           Three OpenAI function-calling definitions with JSON
                           Schema parameters: fetch_file_content,
                           lookup_syllabus_outcome, get_mark_scheme_summary.
conversation               Ordered turns. role is student, tutor or tool.
                           A tutor turn with tool_call has no text; the tool
                           turn that follows has text and no tool_call.
knowledge_check            A question, what a good answer includes, the mark
                           scheme link, and common mistakes.
metadata                   generator model, grounded files, validation flags.

HOW THE SOCRATIC MODE WORKS
---------------------------
Student mode asks short prompting questions back. A typical crop opens with a
student asking for help or for a concept. The tutor clarifies the task, then
makes an early tool call to fetch the actual question paper text before giving
any substantive explanation. This models a small LLM that cannot hold all
knowledge in its weights and must fetch source content first.

Dialogues contain multiple rounds: follow-up queries, a misconception, a
concept request, draft feedback or a practice-quiz request. Tutor turns end by
handing the next step back to the student, except the closing turn, which
recaps only what the student worked out and points them to the mark scheme.

Staff mode is described in pedagogy.staff_mode_note. It is a separate interface
for lesson planning, administration and resource creation, with direct
assistance. These crops are student mode only.

GUARDRAILS AND FRAMEWORK ALIGNMENT
----------------------------------
Content filtering declines non-educational queries and redirects to the
syllabus topic. Alignment uses the Australian Framework for Generative AI in
Schools (Commonwealth of Australia, 2023, CC BY 4.0):
  1.4 Critical thinking      student derives the reasoning, not the tutor.
  1.6 Academic integrity     no model answer is supplied for submission.
  1.3 Teacher expertise      prompts are tied to published mark schemes.
  5.1 Human responsibility   student chooses what to attempt and brings work back.
  2.1 Wellbeing              short, supportive, non-judgemental turns.
  6.3 Input protection       students are not asked for personal data.

The six Framework principles are Teaching and Learning, Human and Social
Wellbeing, Transparency, Fairness, Accountability, and Privacy, Security and
Safety. The full 25 guiding statements are summarised in the generator prompt.

ASSESSMENT OBJECTIVES
---------------------
AO1 Demonstrate knowledge and understanding of principles and concepts.
AO2 Apply knowledge and understanding, including analysing problems.
AO3 Design, program and evaluate systems, making reasoned judgements.

Grounding sources
-----------------
Question text, mark schemes, inserts and diagram transcriptions come from
D:/Crops/9618_Computer_Science/Crops/classification/questions.json, which was
derived from 297 past-paper PDFs. Syllabus content comes from
697372-2026-syllabus.pdf (version 2, December 2025). External generation used
text-only LLM calls. No external service operated the computer or ran commands.
