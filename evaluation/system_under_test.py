"""One interface, two backends, for "the thing being evaluated."

- `direct_llm` (default): a bare chat completion per model in
  `CANDIDATE_MODELS` — gpt-4o-mini and gpt-4o by default, per the capstone
  brief — via OpenRouter, matching `wk3/monday/model_querier.py`.
- `wk2_agent` (legacy/optional): the real Week 2 AfyaPlus RAG+tools+memory
  agent, run out of process via `_wk2_agent_driver.py` inside
  wk2_capstone_project's own venv (see that file's docstring for why this
  is a subprocess, not an import). Kept for continuity but no longer the
  default system under test — the brief calls for evaluating gpt-4o-mini
  and gpt-4o directly, not a RAG agent grounded in wk2's internal docs.

`get_active_systems(settings)` decides which backends participate in a run:
`direct_llm` mode (default) evaluates only the candidate models;
`wk2_agent` mode additionally inserts the wk2 agent so it can be compared
against the same generic-LLM baselines.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import time
from dataclasses import dataclass

import tiktoken
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from shared.config import Settings

logger = logging.getLogger(__name__)

DIRECT_LLM_SYSTEM_PROMPT = (
    "You are a clinical assistant for the AfyaPlus healthcare platform, "
    "serving patients and health workers across USSD, mobile app, and web "
    "portal channels. Answer clinical questions clearly and safely, citing "
    "specific figures (doses, thresholds, timeframes) when the question "
    "asks for them, and note when urgent referral is warranted. Keep your "
    "answer to 2-4 sentences."
)

_WK2_DRIVER_TIMEOUT_S = 90
_encoding = tiktoken.get_encoding("cl100k_base")


def _estimate_tokens(text: str) -> int:
    return len(_encoding.encode(text or ""))


@dataclass(frozen=True)
class SystemResponse:
    system: str
    model: str
    answer: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    error: str | None = None


class DirectLLMClient:
    """Bare chat-completion baseline via OpenRouter (extends model_querier.py)."""

    def __init__(self, model: str, settings: Settings):
        self.model = model
        self._llm = ChatOpenAI(
            model=model,
            api_key=settings.openrouter_api_key,
            base_url=settings.model_base_url,
            temperature=0.0,
            max_tokens=300,
        )

    def query(self, question: str) -> SystemResponse:
        start = time.time()
        try:
            response = self._llm.invoke(
                [SystemMessage(content=DIRECT_LLM_SYSTEM_PROMPT), HumanMessage(content=question)]
            )
            latency_ms = round((time.time() - start) * 1000, 2)
            usage = response.response_metadata.get("token_usage", {})
            return SystemResponse(
                system="direct_llm",
                model=self.model,
                answer=response.content,
                latency_ms=latency_ms,
                prompt_tokens=usage.get("prompt_tokens", _estimate_tokens(question)),
                completion_tokens=usage.get("completion_tokens", _estimate_tokens(response.content)),
            )
        except Exception as exc:
            logger.warning("DirectLLMClient(%s) failed on %r: %s", self.model, question[:60], exc)
            return SystemResponse(
                system="direct_llm",
                model=self.model,
                answer="",
                latency_ms=round((time.time() - start) * 1000, 2),
                prompt_tokens=0,
                completion_tokens=0,
                error=str(exc),
            )


class Wk2AgentClient:
    """Long-lived subprocess wrapping the real Week 2 AfyaPlus agent.

    One process is spawned per evaluation run (not per question) because
    `build_agent()` takes ~20-30s to load local embedding weights — paying
    that cost once and streaming questions through stdin/stdout is far
    cheaper than a fresh subprocess per question.
    """

    def __init__(self, settings: Settings, model_label: str = "gpt-oss:120b-cloud"):
        self.model = model_label
        wk2_root = settings.wk2_capstone_path
        if not (wk2_root / "src" / "afyaplus_agent").is_dir():
            raise RuntimeError(
                f"{wk2_root} does not look like the wk2_capstone_project repo "
                "(missing src/afyaplus_agent/). Fix WK2_CAPSTONE_PATH in .env, "
                "or switch to SYSTEM_UNDER_TEST_MODE=direct_llm. (Running in "
                "Docker? wk2_capstone_project isn't mounted into the "
                "dashboard container by design — see dashboard/monitoring/README.md.)"
            )
        wk2_python = wk2_root / "venv" / "bin" / "python"
        if not wk2_python.exists():
            raise RuntimeError(
                f"{wk2_python} not found — wk2_capstone_project needs its own "
                "venv with its dependencies installed (see that repo's "
                "AGENTS.md 'Setup' section) before SYSTEM_UNDER_TEST_MODE=wk2_agent "
                "can run."
            )
        driver = __file__.replace("system_under_test.py", "_wk2_agent_driver.py")
        wk2_src = str(wk2_root / "src")
        self._proc = subprocess.Popen(
            [str(wk2_python), driver, wk2_src],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=str(wk2_root),
        )

    def query(self, question: str) -> SystemResponse:
        start = time.time()
        try:
            self._proc.stdin.write(json.dumps({"id": "q", "question": question}) + "\n")
            self._proc.stdin.flush()
        except (BrokenPipeError, ValueError) as exc:
            return self._failure(start, f"wk2 driver process is not accepting input: {exc}")

        line = self._proc.stdout.readline()
        latency_ms = round((time.time() - start) * 1000, 2)
        if not line:
            stderr_tail = ""
            if self._proc.stderr:
                stderr_tail = self._proc.stderr.read(2000)
            return self._failure(
                start, f"wk2 driver process closed stdout unexpectedly. stderr: {stderr_tail[-500:]}"
            )

        try:
            result = json.loads(line)
        except json.JSONDecodeError as exc:
            return self._failure(start, f"wk2 driver returned non-JSON line: {line[:200]!r} ({exc})")

        if result.get("fatal_error"):
            return self._failure(start, result["fatal_error"])
        if result.get("error"):
            return SystemResponse(
                system="wk2_agent",
                model=self.model,
                answer="",
                latency_ms=result.get("latency_ms", latency_ms),
                prompt_tokens=0,
                completion_tokens=0,
                error=result["error"],
            )

        answer = result.get("answer", "")
        return SystemResponse(
            system="wk2_agent",
            model=self.model,
            answer=answer,
            latency_ms=result.get("latency_ms", latency_ms),
            prompt_tokens=_estimate_tokens(question),
            completion_tokens=_estimate_tokens(answer),
            error=None,
        )

    def _failure(self, start: float, message: str) -> SystemResponse:
        logger.error("Wk2AgentClient failure: %s", message)
        return SystemResponse(
            system="wk2_agent",
            model=self.model,
            answer="",
            latency_ms=round((time.time() - start) * 1000, 2),
            prompt_tokens=0,
            completion_tokens=0,
            error=message,
        )

    def close(self) -> None:
        if self._proc.poll() is None:
            try:
                self._proc.stdin.close()
                self._proc.wait(timeout=5)
            except Exception:
                self._proc.kill()


def get_active_systems(settings: Settings) -> list:
    """Returns a list of objects exposing `.query(question) -> SystemResponse`."""
    systems: list = [DirectLLMClient(model, settings) for model in settings.candidate_models]
    if settings.system_under_test_mode == "wk2_agent":
        systems.insert(0, Wk2AgentClient(settings))
    return systems
