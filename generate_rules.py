import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).parent
POLICIES_FILE = ROOT / "data" / "policies.md"
APPLICATION_FILE = ROOT / "data" / "application.json"
ENTERPRISE_FILE = ROOT / "data" / "enterprise_system.json"
RULES_FILE = ROOT / "data" / "rules.json"

PROMPT = """你是合规规则工程师。下面有两部分输入：
1. 企业政策（自然语言）
2. 系统数据文件中的可用字段（字段名与示例值），这是系统里真实存在的字段

你的任务：根据政策判断，这些可用字段中哪些是必填（required_fields）、哪些是条件必填（conditional_fields）。
要求：
- required_fields：所有客户都必须填的字段
- conditional_fields：只在特定条件成立时才必填，例如境外客户才需要 overseas_funding_proof -> {"field": "overseas_funding_proof", "required_if": {"is_overseas": true}}
- 字段名只能从可用字段中选择，不要发明字段
- 政策明确要求但可用字段里没有的，在 note 里注明 need_schema_update 并给出建议字段名
- 只输出 JSON，格式：
{
  "required_fields": ["字段英文名"],
  "conditional_fields": [{"field": "字段英文名", "required_if": {"条件字段": 条件值}}],
  "field_labels": {"字段英文名": "中文名"},
  "source": "policies.md",
  "generated_by": "DeepSeek",
  "note": "说明你的判断依据"
}

可用字段：
{schema}

政策内容：
{text}"""


def load_schema() -> dict:
    fields = {}
    apps = json.loads(APPLICATION_FILE.read_text(encoding="utf-8"))
    for app in apps:
        for k, v in app.items():
            if k not in ("application_id", "status"):
                fields[k] = v
    records = json.loads(ENTERPRISE_FILE.read_text(encoding="utf-8"))
    for record in records:
        for k, v in record.items():
            if k not in ("application_id", "source"):
                fields[k] = v
    return fields


def main():
    text = POLICIES_FILE.read_text(encoding="utf-8")
    schema = json.dumps(load_schema(), ensure_ascii=False, indent=2)
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("请先在 .env 配置 DEEPSEEK_API_KEY，规则必须由模型生成，不使用人工默认清单。")
    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )
    resp = client.chat.completions.create(
        model=os.getenv("CHAT_MODEL", "deepseek-chat"),
        messages=[{"role": "user", "content": PROMPT.replace("{schema}", schema).replace("{text}", text)}],
    )
    raw = resp.choices[0].message.content
    try:
        rules = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        rules = json.loads(raw[start:end])
    rules.setdefault("reviewed", False)
    RULES_FILE.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已生成 data/rules.json，请打开人工审核，确认无误后再运行 agent.py")


if __name__ == "__main__":
    main()
