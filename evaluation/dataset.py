"""Fixed clinical/operational evaluation set for the AfyaPlus system(s) under test.

Extends `wk3/monday/evaluation_data.py`'s 2-question toy set to 12 questions
grounded in material the Week 2 agent actually knows: its knowledge base
(`wk2_capstone_project/data/knowledge_base/`: backup_guidelines.txt,
operational_guidelines.txt, extra_notes.txt, the Kenya Data Protection Act
PDF) and its clinical math tools (dosage, BMI). Questions are deliberately
answerable by the wk2 RAG agent (not generic "any doctor would know this"
trivia) so that comparing it against a direct/general LLM is a meaningful
test of retrieval grounding, not a coin flip.

Every reference answer below was written by reading the actual source
document/PDF page, not guessed — see the `source` field on each entry.
"""

from __future__ import annotations

from typing import TypedDict


class EvalExample(TypedDict):
    id: str
    category: str
    question: str
    reference: str
    source: str


EVAL_DATASET: list[EvalExample] = [
    {
        "id": "q1",
        "category": "backup_recovery",
        "question": (
            "What time are patient records backed up each day, and how are "
            "weekly backups stored?"
        ),
        "reference": (
            "Digital patient records are backed up daily at 11 PM, and "
            "weekly full backups are stored offsite."
        ),
        "source": "data/knowledge_base/backup_guidelines.txt",
    },
    {
        "id": "q2",
        "category": "backup_recovery",
        "question": (
            "How quickly must system recovery begin after a failure, and "
            "what is restored first?"
        ),
        "reference": (
            "System recovery must begin within 2 hours of a failure, with "
            "priority given to restoring patient records and clinic stock "
            "data."
        ),
        "source": "data/knowledge_base/backup_guidelines.txt",
    },
    {
        "id": "q3",
        "category": "backup_recovery",
        "question": (
            "How often must IT staff verify backup integrity, and what "
            "should happen if a backup fails?"
        ),
        "reference": (
            "IT staff must verify backup integrity every Monday, and any "
            "failed backup must be reported immediately to the operations "
            "manager."
        ),
        "source": "data/knowledge_base/backup_guidelines.txt",
    },
    {
        "id": "q4",
        "category": "operational_policy",
        "question": (
            "How often are clinic stock counts updated, and what must be "
            "done with expired medications?"
        ),
        "reference": (
            "Clinic stock counts are updated weekly on Fridays, and expired "
            "medications must be removed immediately and logged."
        ),
        "source": "data/knowledge_base/operational_guidelines.txt",
    },
    {
        "id": "q5",
        "category": "operational_policy",
        "question": (
            "How many leave days is each staff member entitled to per year, "
            "and how much advance notice is required for a leave request?"
        ),
        "reference": (
            "Each staff member is entitled to 30 leave days per year, and "
            "leave requests must be submitted at least 2 weeks in advance."
        ),
        "source": "data/knowledge_base/operational_guidelines.txt",
    },
    {
        "id": "q6",
        "category": "operational_policy",
        "question": (
            "Within how many days must staff submit travel expenses, and how "
            "long does reimbursement take after approval?"
        ),
        "reference": (
            "Travel expenses must be submitted within 14 days of the trip, "
            "and reimbursement is processed within 7 business days after "
            "approval."
        ),
        "source": "data/knowledge_base/operational_guidelines.txt",
    },
    {
        "id": "q7",
        "category": "operational_policy",
        "question": "What is the standard shift length, and what is required for overtime?",
        "reference": (
            "The standard shift length is 8 hours, and overtime requires "
            "prior approval from the operations manager."
        ),
        "source": "data/knowledge_base/operational_guidelines.txt",
    },
    {
        "id": "q8",
        "category": "emergency_welfare",
        "question": "What should staff do in case of a medication shortage?",
        "reference": (
            "In case of a medication shortage, staff must contact the "
            "nearest partner clinics, and emergency stock can be requested "
            "from the county health office."
        ),
        "source": "data/knowledge_base/extra_notes.txt",
    },
    {
        "id": "q9",
        "category": "emergency_welfare",
        "question": "What welfare benefits are staff entitled to per shift?",
        "reference": (
            "Staff are entitled to one meal per shift, and counseling "
            "services are available for staff experiencing burnout."
        ),
        "source": "data/knowledge_base/extra_notes.txt",
    },
    {
        "id": "q10",
        "category": "compliance_kdpa",
        "question": (
            "What does the Kenya Data Protection Act (2019) say about "
            "consent for processing personal data?"
        ),
        "reference": (
            "Consent must be an express, unequivocal, free, specific and "
            "informed indication of the data subject's wishes given by a "
            "clear affirmative action. The data controller or processor "
            "bears the burden of proving consent was obtained, and the data "
            "subject has the right to withdraw consent at any time without "
            "affecting the lawfulness of processing carried out before the "
            "withdrawal."
        ),
        "source": "data/knowledge_base/Data-Protection-Act-1.pdf (pages 16-17, sections 30 & 32)",
    },
    {
        "id": "q11",
        "category": "clinical_math",
        "question": "Calculate the medication dose for a 12kg child at 5mg/kg.",
        "reference": (
            "The dose is 60 mg (12 kg multiplied by 5 mg/kg)."
        ),
        "source": "src/afyaplus_agent/tools/clinical_math.py::calculate_medication_dose",
    },
    {
        "id": "q12",
        "category": "clinical_math",
        "question": "What is the BMI for a patient who weighs 68kg and is 1.65m tall?",
        "reference": (
            "The BMI is approximately 24.98 (68 divided by 1.65 squared), "
            "which falls in the normal weight range."
        ),
        "source": "src/afyaplus_agent/tools/clinical_math.py::calculate_bmi",
    },
]
