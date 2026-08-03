"""Fixed clinical evaluation set for the AfyaPlus system(s) under test.

Redesigned for the gpt-4o-mini / gpt-4o direct-LLM pivot (capstone brief):
the previous 12-question set was grounded in wk2_capstone_project's internal
operational docs (staff leave policy, backup schedules) — a fair retrieval
test for the wk2 RAG agent, but not a meaningful test for a generic model
with no access to those docs. This set instead uses general clinical
knowledge (WHO/Kenya primary-care guidance) that a competent clinical LLM
should be able to answer well, so gpt-4o-mini vs gpt-4o is a meaningful
quality/cost comparison rather than a coin flip.

15 questions, balanced 5/5/5 across the three AfyaPlus channels (`channel`
field): USSD (short, feature-phone-friendly queries), Mobile App, and Web
Portal. `id`s q1/q2 are the original wk3/monday lab questions (pediatric
fever escalation, diarrhea referral) — kept per the brief's "keep the
existing two" instruction; q3-q15 are new. `category` is a secondary,
clinical-domain label (not used for gating/grouping, just descriptive).
"""

from __future__ import annotations

from typing import TypedDict


class EvalExample(TypedDict):
    id: str
    channel: str
    category: str
    question: str
    clinical_reference: str


EVAL_DATASET: list[EvalExample] = [
    {
        "id": "q1",
        "channel": "Mobile App",
        "category": "pediatric_care",
        "question": "What indicators require immediate escalation for pediatric fever?",
        "clinical_reference": (
            "Pediatric fever requires immediate clinical escalation if the child is under "
            "three months old, exhibits a temperature exceeding 39 degrees Celsius, displays "
            "persistent lethargy, or struggles with labored breathing patterns."
        ),
    },
    {
        "id": "q2",
        "channel": "USSD",
        "category": "gastrointestinal",
        "question": "What is the baseline observation duration for acute diarrhea before referral?",
        "clinical_reference": (
            "Initial monitoring is conducted for up to 48 hours for standard adult presentations. "
            "If symptoms persist past 48 hours, or are accompanied by severe dehydration or "
            "high fever, immediate escalation to a medical officer is mandatory."
        ),
    },
    {
        "id": "q3",
        "channel": "USSD",
        "category": "maternal_health",
        "question": (
            "What are the danger signs during pregnancy that require a woman to seek "
            "emergency care immediately?"
        ),
        "clinical_reference": (
            "Danger signs in pregnancy requiring immediate emergency care include vaginal "
            "bleeding, severe headache with blurred vision, convulsions, high fever, severe "
            "abdominal pain, reduced or absent fetal movement, and swelling of the face and "
            "hands suggestive of pre-eclampsia. Any of these signs warrants urgent referral "
            "to a health facility."
        ),
    },
    {
        "id": "q4",
        "channel": "USSD",
        "category": "malaria",
        "question": (
            "What are the first-line treatment and key symptoms of uncomplicated malaria "
            "in adults?"
        ),
        "clinical_reference": (
            "Uncomplicated malaria typically presents with fever, chills, headache, muscle "
            "aches, and fatigue. First-line treatment is an artemisinin-based combination "
            "therapy (ACT), such as artemether-lumefantrine, taken for 3 days alongside "
            "supportive care. Confusion, repeated vomiting, or inability to drink are danger "
            "signs requiring urgent referral for parenteral treatment."
        ),
    },
    {
        "id": "q5",
        "channel": "USSD",
        "category": "immunization",
        "question": (
            "At what age should a child receive the measles vaccine according to the "
            "standard immunization schedule?"
        ),
        "clinical_reference": (
            "The first dose of measles-containing vaccine (MCV1) is given at 9 months of "
            "age, with a second dose (MCV2) recommended at 18 months, per the WHO Expanded "
            "Programme on Immunization schedule."
        ),
    },
    {
        "id": "q6",
        "channel": "USSD",
        "category": "family_planning",
        "question": (
            "What common contraceptive options are available at primary care level, and how "
            "long does each protect against pregnancy?"
        ),
        "clinical_reference": (
            "Common primary-care options include combined oral contraceptive pills (daily, "
            "protection only while used correctly), the 3-month injectable (protects about "
            "3 months per dose), implants (protect 3-5 years depending on type), and condoms "
            "(protect only during use). Method choice should consider the client's health "
            "history and preferences, ideally with counseling."
        ),
    },
    {
        "id": "q7",
        "channel": "Mobile App",
        "category": "diabetes",
        "question": (
            "What fasting blood glucose level indicates a diagnosis of diabetes, and what "
            "lifestyle advice should be given?"
        ),
        "clinical_reference": (
            "A fasting plasma glucose of 126 mg/dL (7.0 mmol/L) or higher on two separate "
            "occasions indicates diabetes. Patients should be advised on a balanced "
            "low-sugar diet, regular physical activity, and weight management, with "
            "referral for medication such as metformin if lifestyle changes alone don't "
            "achieve control."
        ),
    },
    {
        "id": "q8",
        "channel": "Mobile App",
        "category": "hypertension",
        "question": (
            "What blood pressure reading defines hypertension in adults, and what is the "
            "recommended first step in management?"
        ),
        "clinical_reference": (
            "Hypertension in adults is defined as a blood pressure of 140/90 mmHg or "
            "higher, confirmed on at least two separate readings. The recommended first "
            "step is lifestyle modification — reduced salt intake, regular exercise, weight "
            "loss, and limiting alcohol — with antihypertensive medication added if blood "
            "pressure remains elevated after lifestyle changes or is severely elevated at "
            "diagnosis."
        ),
    },
    {
        "id": "q9",
        "channel": "Mobile App",
        "category": "child_nutrition",
        "question": (
            "How is severe acute malnutrition identified in children using MUAC, and what "
            "action should be taken?"
        ),
        "clinical_reference": (
            "Severe acute malnutrition in children aged 6-59 months is identified by a "
            "Mid-Upper Arm Circumference (MUAC) of less than 11.5 cm, or the presence of "
            "bilateral pitting oedema. Children meeting this criterion should be urgently "
            "referred for therapeutic feeding, such as ready-to-use therapeutic food, and "
            "clinical assessment for complications."
        ),
    },
    {
        "id": "q10",
        "channel": "Mobile App",
        "category": "hiv_care",
        "question": (
            "What is the recommended action if a patient misses several days of "
            "antiretroviral therapy (ART) doses?"
        ),
        "clinical_reference": (
            "A patient who misses ART doses should resume treatment as soon as possible "
            "and receive adherence counseling; missing doses for under 48 hours generally "
            "does not require restarting the regimen but does warrant follow-up viral load "
            "monitoring. A prolonged interruption of weeks may require clinical "
            "reassessment before restarting to check for resistance risk and current "
            "health status."
        ),
    },
    {
        "id": "q11",
        "channel": "Web Portal",
        "category": "mental_health",
        "question": (
            "What screening questions can help identify a patient at risk of depression "
            "during a routine consultation?"
        ),
        "clinical_reference": (
            "A brief screen such as PHQ-2 asks: 'Over the past two weeks, have you felt "
            "down, depressed, or hopeless?' and 'Have you had little interest or pleasure "
            "in doing things?' A positive response to either warrants a fuller assessment, "
            "such as PHQ-9, and evaluation for suicide risk, with referral to mental health "
            "services if indicated."
        ),
    },
    {
        "id": "q12",
        "channel": "Web Portal",
        "category": "first_aid",
        "question": (
            "What is the correct first-aid management for a second-degree burn covering a "
            "small area of skin?"
        ),
        "clinical_reference": (
            "For a small second-degree burn, cool the area under clean, cool (not "
            "ice-cold) running water for 10-20 minutes, cover loosely with a sterile "
            "non-adhesive dressing, avoid popping blisters, and give appropriate pain "
            "relief. Seek medical care if the burn covers a large area, is on the "
            "face/hands/genitals, or shows signs of infection."
        ),
    },
    {
        "id": "q13",
        "channel": "Web Portal",
        "category": "rehydration",
        "question": (
            "How should oral rehydration solution (ORS) be prepared and administered to a "
            "child with diarrhea?"
        ),
        "clinical_reference": (
            "ORS is prepared by dissolving one sachet in the exact volume of clean water "
            "stated on the packet, commonly one liter, never diluted with less or more "
            "water. It should be given in small, frequent sips — roughly 50-100 mL after "
            "each loose stool for a child under 2 years and 100-200 mL for older children — "
            "continuing until diarrhea stops."
        ),
    },
    {
        "id": "q14",
        "channel": "Web Portal",
        "category": "neonatal_care",
        "question": (
            "What are key danger signs in a newborn that require urgent referral to a "
            "health facility?"
        ),
        "clinical_reference": (
            "Danger signs in a newborn requiring urgent referral include difficulty "
            "breathing or fast breathing, poor feeding or refusal to feed, temperature "
            "abnormalities (fever or hypothermia), lethargy or reduced movement, "
            "convulsions, jaundice especially in the first 24 hours, and a bulging "
            "fontanelle."
        ),
    },
    {
        "id": "q15",
        "channel": "Web Portal",
        "category": "tuberculosis",
        "question": (
            "What are the cardinal symptoms suggestive of pulmonary tuberculosis that "
            "should prompt sputum testing?"
        ),
        "clinical_reference": (
            "Cardinal symptoms suggestive of pulmonary TB include a cough lasting more "
            "than 2 weeks, unexplained weight loss, persistent fever with night sweats, "
            "and hemoptysis (coughing up blood). Any patient with these symptoms should "
            "have a sputum sample tested, such as GeneXpert MTB/RIF, and be evaluated for "
            "TB treatment initiation if positive."
        ),
    },
]
