import json
import re
import time
from pathlib import Path

from agent import missing_fields, run_agent

CASES_FILE = Path(__file__).parent / "data" / "eval_cases.json"
TASKS = json.loads(CASES_FILE.read_text(encoding="utf-8"))


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


def main():
    rows = []
    for task in TASKS:
        start = time.time()
        out = run_agent(task["q"])
        latency = round(time.time() - start, 2)
        evidence = norm(out["answer"]) + " " + norm(" ".join(t["result"] for t in out["trace"]))
        ok = any(norm(k) in evidence for k in task["expect"])
        rows.append(
            {
                "question": task["q"],
                "pass": ok,
                "latency_s": latency,
                "tool_calls": len(out["trace"]),
                "mock": out.get("mock", False),
            }
        )
    passed = sum(r["pass"] for r in rows)
    output_file = Path(__file__).parent / "output" / "application_completed.json"
    artifact_check = None
    if output_file.exists():
        app = json.loads(output_file.read_text(encoding="utf-8"))
        artifact_check = len(missing_fields(app)) == 0 and bool(app.get("approval_id"))
    print(json.dumps(
        {
            "total": len(rows),
            "passed": passed,
            "pass_rate": f"{passed / len(rows):.0%}",
            "avg_latency_s": round(sum(r["latency_s"] for r in rows) / len(rows), 2),
            "avg_tool_calls": round(sum(r["tool_calls"] for r in rows) / len(rows), 1),
            "artifact_check": artifact_check,
            "rows": rows,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
