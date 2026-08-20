import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).parent
DATA_FILE = ROOT / "data" / "policies.md"
APPLICATION_FILE = ROOT / "data" / "application.json"
ENTERPRISE_FILE = ROOT / "data" / "enterprise_system.json"
RULES_FILE = ROOT / "data" / "rules.json"

def load_required_fields() -> list[str]:
    if not RULES_FILE.exists():
        raise SystemExit("缺少 data/rules.json，请先运行 python generate_rules.py 生成并审核规则。")
    data = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    if data.get("reviewed") is not True:
        raise SystemExit("data/rules.json 尚未人工审核（reviewed=false）。请打开文件审核，确认无误后将 reviewed 改为 true 再运行。")
    fields = data.get("required_fields") or []
    if not fields:
        raise SystemExit("rules.json 里没有 required_fields，请重新生成并审核。")
    return fields


REQUIRED_FIELDS = load_required_fields()


def load_conditional_fields() -> list[dict]:
    if not RULES_FILE.exists():
        return []
    data = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    return data.get("conditional_fields") or []


CONDITIONAL_FIELDS = load_conditional_fields()

BASE_APPLICATION = json.loads(APPLICATION_FILE.read_text(encoding="utf-8"))[0]


def missing_fields(application: dict) -> list[str]:
    context = {**BASE_APPLICATION, **application}
    missing = [f for f in REQUIRED_FIELDS if not str(context.get(f, "")).strip()]
    for cond in CONDITIONAL_FIELDS:
        required_if = cond.get("required_if") or {}
        if all(str(context.get(k, "")) == str(v) for k, v in required_if.items()):
            if not str(context.get(cond["field"], "")).strip():
                missing.append(cond["field"])
    return missing

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "检索企业运营政策库中与问题相关的政策条文",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_application",
            "description": "读取指定客户准入申请单的当前状态和字段",
            "parameters": {
                "type": "object",
                "properties": {"application_id": {"type": "string"}},
                "required": ["application_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_missing_details",
            "description": "从企业系统读取申请单缺失字段的补充资料",
            "parameters": {
                "type": "object",
                "properties": {"application_id": {"type": "string"}},
                "required": ["application_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_application",
            "description": "提交客户准入申请，字段不全会返回失败原因",
            "parameters": {
                "type": "object",
                "properties": {
                    "application": {
                        "type": "object",
                        "properties": {
                            "company_name": {"type": "string"},
                            "license_no": {"type": "string"},
                            "legal_rep": {"type": "string"},
                            "beneficial_owner": {"type": "string"},
                            "contract_no": {"type": "string"},
                        },
                    }
                },
                "required": ["application"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "final_answer",
            "description": "给出最终结论",
            "parameters": {
                "type": "object",
                "properties": {"answer": {"type": "string"}},
                "required": ["answer"],
            },
        },
    },
]

SYSTEM_PROMPT = """你是企业运营数字 Agent，负责完成「客户准入审核」这类真实企业工作流。
政策咨询问题：直接引用检索到的政策原文回答，列出具体材料名称（如营业执照、法定代表人身份证明、受益所有人信息、业务合同），禁止自行概括成其他词汇。
执行工作流时必须实际调用工具：search_policy -> get_application -> submit_application；若返回 failed，调用 get_missing_details 获取缺失字段，再重新 submit_application，最后用 final_answer 给出结论。
submit_application 的 application 参数必须包含申请单全部字段以及 get_missing_details 返回的全部字段（含 overseas_funding_proof）。
如果问题只是询问政策内容，直接检索并回答，不要执行申请流程。
不要编造政策。"""


def load_policies() -> list[str]:
    text = DATA_FILE.read_text(encoding="utf-8")
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def is_mock() -> bool:
    return os.getenv("MOCK_MODE", "0") == "1" or not os.getenv("DEEPSEEK_API_KEY")


def get_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY") or "mock",
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )


def tokenize(text: str) -> list[str]:
    text = re.sub(r"\s+", "", text)
    if len(text) <= 2:
        return list(text)
    return list(text) + [text[i : i + 2] for i in range(len(text) - 1)]


def build_index() -> tuple[list[str], np.ndarray, np.ndarray, dict[str, int]]:
    """轻量 TF-IDF 检索，不依赖 embedding API，离线可跑。"""
    policies = load_policies()
    df = Counter()
    for p in policies:
        for t in set(tokenize(p)):
            df[t] += 1
    vocab = {t: i for i, t in enumerate(df)}
    matrix = np.zeros((len(policies), len(vocab)))
    for i, p in enumerate(policies):
        tf = Counter(tokenize(p))
        for t, c in tf.items():
            if t in vocab:
                matrix[i, vocab[t]] = c * math.log((len(policies) + 1) / (df[t] + 1))
    norms = np.linalg.norm(matrix, axis=1) + 1e-9
    return policies, matrix, norms, vocab


def retrieve(query: str, k: int = 3) -> list[str]:
    policies, matrix, norms, vocab = build_index()
    tf = Counter(tokenize(query))
    qvec = np.zeros(len(vocab))
    for t, c in tf.items():
        if t in vocab:
            qvec[vocab[t]] = c
    scores = (matrix @ qvec) / (norms * (np.linalg.norm(qvec) + 1e-9))
    idx = np.argsort(scores)[::-1][:k]
    hits = [policies[i] for i in idx if scores[i] > 0]
    return hits or policies[:k]


def search_policy(query: str) -> str:
    return json.dumps(retrieve(query), ensure_ascii=False)


def get_application(application_id: str) -> str:
    apps = json.loads(APPLICATION_FILE.read_text(encoding="utf-8"))
    app = dict(next((a for a in apps if a["application_id"] == application_id), apps[0]))
    missing = missing_fields(app)
    return json.dumps({"status": "draft", "application": app, "missing": missing}, ensure_ascii=False)


def get_missing_details(application_id: str) -> str:
    records = json.loads(ENTERPRISE_FILE.read_text(encoding="utf-8"))
    record = next((r for r in records if r["application_id"] == application_id), records[0])
    return json.dumps(record, ensure_ascii=False)


def submit_application(application: dict) -> str:
    missing = missing_fields(application)
    if missing:
        return json.dumps(
            {"status": "failed", "errors": ["缺少字段: " + ", ".join(missing)], "hint": "请补齐后重新调用 submit_application"},
            ensure_ascii=False,
        )
    return json.dumps({"status": "success", "approval_id": "APV-2026-0818-001", "message": "客户准入审核已提交"}, ensure_ascii=False)


def call_tool(name: str, args: dict) -> str:
    if name == "search_policy":
        return search_policy(args.get("query", ""))
    if name == "get_application":
        return get_application(args.get("application_id", "APP-2026-001"))
    if name == "get_missing_details":
        return get_missing_details(args.get("application_id", "APP-2026-001"))
    if name == "submit_application":
        return submit_application(args.get("application") or {})
    if name == "final_answer":
        return args.get("answer", "")
    return json.dumps({"error": "unknown tool"}, ensure_ascii=False)


def policy_by_keywords(question: str) -> str:
    rules = [
        (r"境外", "境外客户准入政策"),
        (r"风险|尽调", "风险分级政策"),
        (r"证照|有效期|过期", "资料有效期政策"),
        (r"缺失|补正", "材料缺失处理政策"),
        (r"审批|初审|终审", "审批流程政策"),
        (r"材料|营业执照|准入", "客户准入政策"),
    ]
    topic = next((t for pat, t in rules if re.search(pat, question)), "客户准入政策")
    return next((p for p in load_policies() if topic in p), load_policies()[0])


def mock_tool_plan(question: str) -> list[dict]:
    if any(k in question for k in ["帮我", "完成", "工作流"]):
        return [
            {"name": "search_policy", "args": {"query": question}},
            {"name": "get_application", "args": {"application_id": "APP-2026-001"}},
            {"name": "submit_application", "args": {"application": {"company_name": "上海示例科技有限公司", "license_no": "91310000MA1FL0000X", "contract_no": "HT-2026-0818-001"}}},
            {"name": "get_missing_details", "args": {"application_id": "APP-2026-001"}},
            {"name": "submit_application", "args": {"application": {"company_name": "上海示例科技有限公司", "license_no": "91310000MA1FL0000X", "legal_rep": "张三", "beneficial_owner": "李四", "contract_no": "HT-2026-0818-001", "overseas_funding_proof": "境外资金来源证明-附件.pdf"}}},
            {"name": "final_answer", "args": {"answer": "客户准入审核已提交成功，审批编号 APV-2026-0818-001。流程：检索准入政策 -> 读取申请 -> 提交校验 -> 收到缺失反馈 -> 从企业系统读取缺失资料 -> 补正重提。"}},
        ]
    return [
        {"name": "search_policy", "args": {"query": question}},
        {"name": "final_answer", "args": {"answer": policy_by_keywords(question)}},
    ]


def run_mock(question: str) -> dict:
    trace = []
    answer = ""
    final_app = None
    for step in mock_tool_plan(question):
        result = call_tool(step["name"], step["args"])
        trace.append({"step": step["name"], "result": result[:500]})
        if step["name"] == "submit_application" and '"status": "success"' in result:
            final_app = {**BASE_APPLICATION, **(step["args"].get("application") or {})}
            final_app["approval_id"] = json.loads(result)["approval_id"]
        if step["name"] == "final_answer":
            answer = result
    out = {"question": question, "trace": trace, "answer": answer, "mock": True}
    if final_app:
        out["final_application"] = final_app
    return out


def run_real(question: str, max_steps: int = 8) -> dict:
    client = get_client()
    context = ""
    if any(k in question for k in ["帮我", "完成", "工作流"]):
        context = "\n当前申请单 ID 为 APP-2026-001，直接调用工具完成，不要向用户提问。"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question + context},
    ]
    trace = []
    final_app = None
    for _ in range(max_steps):
        resp = client.chat.completions.create(
            model=os.getenv("CHAT_MODEL", "deepseek-chat"),
            messages=messages,
            tools=TOOLS,
        )
        msg = resp.choices[0].message
        calls = getattr(msg, "tool_calls", None) or []
        if not calls:
            out = {"question": question, "trace": trace, "answer": msg.content, "mock": False}
            if final_app:
                out["final_application"] = final_app
            return out
        messages.append(msg)
        for tc in calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = call_tool(name, args)
            trace.append({"step": name, "result": result[:500]})
            if name == "submit_application" and '"status": "success"' in result:
                final_app = {**BASE_APPLICATION, **(args.get("application") or {})}
                final_app["approval_id"] = json.loads(result)["approval_id"]
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
    out = {"question": question, "trace": trace, "answer": "未在步数内收敛。", "mock": False}
    if final_app:
        out["final_application"] = final_app
    return out


def run_agent(question: str, max_steps: int = 8) -> dict:
    if is_mock():
        return run_mock(question)
    try:
        return run_real(question, max_steps)
    except Exception as e:  # API 异常时回退到 mock，保证演示不中断
        out = run_mock(question)
        out["fallback_reason"] = str(e)[:300]
        return out


if __name__ == "__main__":
    q = "帮我完成客户准入审核并提交"
    out = run_agent(q)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if out.get("final_application"):
        out_dir = ROOT / "output"
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / "application_completed.json"
        out_file.write_text(json.dumps(out["final_application"], ensure_ascii=False, indent=2), encoding="utf-8")
        print("已保存补全后的申请单:", out_file)
