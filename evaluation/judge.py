"""LLM-as-a-Judge: scores a hypothesis against a reference on 4 dimensions.

Ported from `wk3/monday/llm_judge.py`, with two changes:
  1. The judge model comes from `shared.config.Settings.judge_model`, which
     `get_settings()` guarantees is never one of `CANDIDATE_MODELS` — a
     model must never grade its own output.
  2. JSON parse failures are logged (`logging.warning`), not silently
     swallowed into an all-zero score.
"""

from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from shared.config import Settings, get_settings

logger = logging.getLogger(__name__)

JUDGE_SYSTEM_PROMPT = """
You are an expert medical AI evaluation assistant for the AfyaPlus healthcare platform.
Evaluate the AI response on FOUR distinct dimensions, each scored from 1 to 5:

1. CORRECTNESS (1-5):  5=completely accurate, 3=minor gaps, 1=factually wrong or unsafe
2. GROUNDEDNESS (1-5): 5=fully supported by context, 3=minor unverified details, 1=hallucinated
3. RELEVANCE (1-5):    5=directly answers the query, 3=partially addresses it, 1=off-topic
4. HELPFULNESS (1-5):  5=immediately actionable for health workers, 3=vague, 1=unusable

Respond ONLY with valid JSON in this exact structure:
{
  "correctness": <1-5>,
  "groundedness": <1-5>,
  "relevance": <1-5>,
  "helpfulness": <1-5>,
  "overall": <average rounded to 1 decimal>,
  "reasoning": "<2-3 sentences explaining your assigned scores>"
}
"""

_FAILURE_RESULT = {
    "correctness": 0,
    "groundedness": 0,
    "relevance": 0,
    "helpfulness": 0,
    "overall": 0,
    "reasoning": "JSON parse failure — see logs.",
}


def llm_judge(question: str, reference: str, hypothesis: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    judge_llm = ChatOpenAI(
        model=settings.judge_model,
        api_key=settings.openrouter_api_key,
        base_url=settings.model_base_url,
        temperature=0,
        max_tokens=400,
    )

    user_prompt = f"""
USER SYMPTOM QUERY: {question}
REFERENCE PROTOCOL:   {reference}
AI ASSISTANT RESPONSE: {hypothesis}
"""
    response = judge_llm.invoke(
        [SystemMessage(content=JUDGE_SYSTEM_PROMPT), HumanMessage(content=user_prompt)]
    )
    raw = response.content.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        logger.warning(
            "llm_judge: failed to parse judge response as JSON (question=%r): %s\nraw=%r",
            question,
            exc,
            raw,
        )
        return dict(_FAILURE_RESULT)
