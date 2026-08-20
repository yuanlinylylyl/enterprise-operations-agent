import json
import os
from pathlib import Path

from dotenv import load_dotenv

from llm_clients import get_judge_client, get_judge_model

load_dotenv()

ROOT = Path(__file__).parent
POLICIES_FILE = ROOT / "data" / "policies.md"
CASES_FILE = ROOT / "data" / "eval_cases.json"

PROMPT = """你是测试设计工程师。根据下面的企业政策，自动设计 6 个测试问题（至少包含 1 个执行类问题，例如“帮我完成客户准入审核并提交”），并为每个问题生成：
1. expect：答案中必须出现的关键词数组（只能从政策原文中提取，不要编造）
2. rubric：评分标准（一句话，说明判对/判错依据，例如必须明确“需要”而非“不需要”）

只输出 JSON 数组，格式：
[
  {"q": "问题", "expect": ["关键词"], "rubric": "评分标准", "reviewed": false}
]

政策：
{text}"""


def main():
    text = POLICIES_FILE.read_text(encoding="utf-8")
    if not os.getenv("ZHIPU_API_KEY") and not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit("请先在 .env 配置 ZHIPU_API_KEY（推荐，用于出题/裁判）或 DEEPSEEK_API_KEY。")
    client = get_judge_client()
    resp = client.chat.completions.create(
        model=get_judge_model(),
        messages=[{"role": "user", "content": PROMPT.replace("{text}", text)}],
    )
    raw = resp.choices[0].message.content
    try:
        cases = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("[")
        end = raw.rfind("]") + 1
        cases = json.loads(raw[start:end])
    CASES_FILE.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已生成 data/eval_cases.json，请人工审核 expect 和 rubric 后使用")


if __name__ == "__main__":
    main()
