import json
import os
from pathlib import Path

from dotenv import load_dotenv

from agent import run_agent
from llm_clients import get_judge_client, get_judge_model

load_dotenv()

ROOT = Path(__file__).parent
CASES_FILE = ROOT / "data" / "eval_cases.json"
REPORT_FILE = ROOT / "output" / "eval_report.json"

JUDGE_PROMPT = """你是独立评测裁判。下面是一个 Agent 的题目、答案要点和它的回答。
请根据答案要点判断回答是否合格，只输出 JSON：
{"pass": true 或 false, "reason": "一句话原因"}

题目：{q}
答案要点：{expect}
Agent 回答：{answer}
"""


def main():
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    artifact_id = None
    artifact_file = ROOT / "output" / "application_completed.json"
    if artifact_file.exists():
        try:
            artifact_id = json.loads(artifact_file.read_text(encoding="utf-8")).get("approval_id")
        except Exception:
            artifact_id = None
    if not os.getenv("ZHIPU_API_KEY") and not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit("请先在 .env 配置 ZHIPU_API_KEY（推荐，用于出题/裁判）或 DEEPSEEK_API_KEY。")
    client = get_judge_client()
    report = []
    for case in cases:
        out = run_agent(case["q"])
        prompt = (
            JUDGE_PROMPT.replace("{q}", case["q"])
            .replace("{expect}", "、".join(case["expect"]))
            .replace("{answer}", (out.get("answer") or "")[:2000])
        )
        if artifact_id and ("提交" in case["q"] or "完成" in case["q"]):
            prompt += f"\n本次运行的审批编号应为：{artifact_id}，回答必须包含该编号。"
        resp = client.chat.completions.create(
            model=get_judge_model(),
            messages=[{"role": "user", "content": prompt}],
        )
        raw = resp.choices[0].message.content
        try:
            verdict = json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}") + 1
            verdict = json.loads(raw[start:end])
        report.append(
            {
                "question": case["q"],
                "expect": case["expect"],
                "answer": (out.get("answer") or "")[:500],
                "judge_pass": verdict.get("pass"),
                "judge_reason": verdict.get("reason"),
                "tool_calls": len(out.get("trace") or []),
            }
        )
    REPORT_FILE.parent.mkdir(exist_ok=True)
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(1 for r in report if r["judge_pass"])
    print(
        json.dumps(
            {
                "total": len(report),
                "passed": passed,
                "pass_rate": f"{passed / len(report):.0%}",
                "report_file": str(REPORT_FILE),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
