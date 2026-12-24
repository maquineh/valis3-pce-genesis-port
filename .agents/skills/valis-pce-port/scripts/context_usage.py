"""Report context pressure for this local Codex chat without printing its transcript."""
import json
import os
from pathlib import Path
import sys
from uuid import UUID


def latest_usage(path):
    usage = None
    with path.open("rb") as records:
        for record in records:
            if b'"token_count"' not in record:
                continue
            try:
                event = json.loads(record)
            except (json.JSONDecodeError, UnicodeError):
                continue  # a writer may still be appending the last record
            payload = event.get("payload") or {}
            if event.get("type") != "event_msg" or payload.get("type") != "token_count":
                continue
            info = payload.get("info") or {}
            latest = info.get("last_token_usage") or {}
            used = latest.get("total_tokens")
            window = info.get("model_context_window")
            if isinstance(used, int) and used >= 0 and isinstance(window, int) and window > 0:
                usage = used, window
    return usage


def main():
    thread_id = str(UUID(os.environ["CODEX_THREAD_ID"]))
    codex_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    paths = list((codex_dir / "sessions").rglob(f"*-{thread_id}.jsonl"))
    if len(paths) != 1:
        raise ValueError("expected one local rollout for the active chat")
    usage = latest_usage(paths[0])
    if usage is None:
        raise ValueError("no context usage event for the active chat")
    used, window = usage
    print(json.dumps({"used": used, "window": window, "percent": round(100 * used / window, 2),
                      "decision": "handoff" if used * 5 >= window * 3 else "continue"}))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError) as exc:
        sys.exit(f"Context usage unavailable: {exc}")
