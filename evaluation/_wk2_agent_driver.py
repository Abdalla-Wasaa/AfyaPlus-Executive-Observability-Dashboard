"""Standalone driver run inside wk2_capstone_project's own venv/interpreter.

wk2_capstone_project has its own isolated dependency set (langgraph,
llama-index, chromadb, transformers) that this repo deliberately does not
install — see AGENTS.md's "project-local venv" note on avoiding a
dependency conflict. Instead, `evaluation/system_under_test.py` spawns this
script as a subprocess using `wk2_capstone_project/venv/bin/python`, so wk2
stays a black box: this repo never imports its packages directly, and wk2's
repo is never modified.

Protocol: reads one JSON object per line from stdin, `{"id": ..., "question": ...}`;
writes one JSON object per line to stdout, `{"id", "answer", "latency_ms", "error"}`
— flushed immediately so the parent process can stream results and a slow
question doesn't block visibility into earlier ones.

Usage: `python _wk2_agent_driver.py <path-to-wk2-src-dir>`
"""

from __future__ import annotations

import json
import sys
import time


def main() -> None:
    if len(sys.argv) != 2:
        print(json.dumps({"fatal_error": "usage: _wk2_agent_driver.py <wk2-src-dir>"}))
        sys.exit(1)

    wk2_src_dir = sys.argv[1]
    sys.path.insert(0, wk2_src_dir)

    try:
        from afyaplus_agent.agent.orchestrator import build_agent
        from afyaplus_agent.memory.session import ConversationSession
        from afyaplus_agent.pipeline import handle_message
    except Exception as exc:  # defensive: surface as structured JSON, not a raw traceback
        print(json.dumps({"fatal_error": f"failed to import wk2 agent: {exc}"}))
        sys.exit(1)

    try:
        agent = build_agent()
    except Exception as exc:
        print(json.dumps({"fatal_error": f"failed to build_agent(): {exc}"}))
        sys.exit(1)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            print(json.dumps({"id": None, "error": f"bad request JSON: {exc}"}), flush=True)
            continue

        qid = request.get("id")
        question = request.get("question", "")
        session = ConversationSession()
        start = time.time()
        try:
            answer = handle_message(agent, session, question)
            latency_ms = round((time.time() - start) * 1000, 2)
            print(
                json.dumps({"id": qid, "answer": answer, "latency_ms": latency_ms, "error": None}),
                flush=True,
            )
        except Exception as exc:  # one bad question must not kill the whole batch
            latency_ms = round((time.time() - start) * 1000, 2)
            print(
                json.dumps(
                    {"id": qid, "answer": "", "latency_ms": latency_ms, "error": str(exc)}
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
