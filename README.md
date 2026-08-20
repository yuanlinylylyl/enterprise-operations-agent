# Enterprise Operations Agent Demo

个人实战项目（2026-08，48 小时构建）。一个最小可运行的企业运营数字 Agent：完成「客户准入审核」真实工作流，对应 Pragmatik Labs 官网上“数字 Agent 面向知识工作、业务运营、产业级工作流”和“推理、使用工具、从反馈中学习、协调行动”的定位。

## 工作流演示

提问「帮我完成客户准入审核并提交」后，Agent 自动执行：

1. 检索准入政策（RAG / TF-IDF 检索）
2. 读取申请单状态（工具调用）
3. 提交申请 -> 返回缺少字段（反馈）
4. 从企业系统读取缺失资料（get_missing_details）
5. 按反馈补正后重新提交（从反馈中学习）
6. 输出审批编号和完整流程结论

## 数据流

- 政策库（`data/policies.md`）-> 判定标准
- 申请单（`data/application.json`，由 `get_application` 读取）-> 被检查对象
- 企业系统（`data/enterprise_system.json`，由 `get_missing_details` 读取）-> 缺失资料源
- `submit_application` -> 校验器：通过/失败由代码规则判定，不是模型说了算
- DeepSeek -> 决策者：选择工具、解读反馈、串起流程

## 政策 -> 规则（模型提议 + 人工审核）

- `python generate_rules.py`：程序自动读取政策 + 数据文件字段（schema），DeepSeek 根据政策判断哪些字段必填、哪些条件必填，输出 `data/rules.json`
- 打开 `data/rules.json` 人工审核确认
- `agent.py` 运行时只从 `rules.json` 读取必填字段，代码里没有任何人工写死的必填清单
- 这就是“政策即代码”：模型提议规则，人审一次，之后自动执行
- 人工审核门禁：`rules.json` 的 `reviewed=false` 时 `agent.py` 拒绝执行；审核无误后改为 `true` 才生效

## 动态规则示例：境外客户

- `data/policies.md` 新增“境外客户需额外提交境外资金来源证明”。
- 运行 `generate_rules.py` 后，DeepSeek 自己提出新字段 `overseas_funding_proof`，并标注为条件必填（`required_if: {"is_overseas": true}`）。
- 人工审核通过后写入 `data/rules.json`，`agent.py` 运行时就会按 6 个字段检查。
- 申请单里该字段为空 -> 从企业系统补 -> 重提成功。这就是“政策变了，规则由模型提议、人审定稿”。

## 输出与闭环

- `python agent.py` 跑完会生成 `output/application_completed.json`：补全后的申请单 + 审批编号。
- `python eval.py` 跑完会检查该文件，输出 `artifact_check`：补全后的申请单是否满足规则。
- 这样 agent 的产物会被 eval 再校验，不是各跑各的。

## 独立评测（可立即使用）

- 测试集独立成文件：`data/eval_cases.json`（题目 + 答案要点），不藏在代码里。
- LLM 裁判：`python judge.py` 用 DeepSeek 逐题打分，生成 `output/eval_report.json`（含 pass + 原因），供人工复核。
- 说明：`generate_cases.py` 和 `judge.py` 默认用智谱 GLM（和 Agent 的 DeepSeek 不同模型族）；没有智谱 Key 时回退 DeepSeek。生产仍建议独立团队复核。

## 答案要点自动生成（expect 不再手写）

- `python generate_cases.py`：智谱 GLM 读 `data/policies.md`，自动设计测试问题并生成 `expect`（答案关键词）和 `rubric`（评分标准），写入 `data/eval_cases.json`。
- 生成后人工审核一遍，确认关键词和评分标准符合政策。
- 这样考卷来源是“政策原文”，不是人逐题手写；但审核仍需要人。

## 评测与运行数据解耦

- 考卷不写死审批编号：`expect` 只要求“审批编号、提交成功、补齐”这类通用证据。
- `judge.py` 会从本次运行的 `output/application_completed.json` 读取真实审批编号，注入裁判提示词核对。
- 所以换一套数据、换一次运行，评测照样成立。

## 功能

- 企业运营工作流：检索政策 -> 读取申请 -> 提交 -> 失败反馈 -> 读取缺失资料 -> 补正重提。
- Tool calling：Agent 自己决定调用 `search_policy` / `get_application` / `submit_application` / `final_answer`。
- 轻量离线检索：TF-IDF + 余弦相似度，不依赖 embedding API。
- Eval：`eval.py` 跑 5 个任务，输出通过率、平均延迟、工具调用次数。
- Mock 模式：没有 API Key 也能跑通；有 DeepSeek Key 自动切换真实模型。

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# 编辑 .env，填 DEEPSEEK_API_KEY；不填也能用 mock 模式
python agent.py
python eval.py
```

## GitHub 推送

```powershell
git init
git add .
git commit -m "feat: enterprise operations agent demo"
git branch -M main
git remote add origin https://github.com/<你的用户名>/enterprise-operations-agent.git
git push -u origin main
```

## 目录

- `agent.py`：主 Agent + 工具函数
- `eval.py`：评测脚本
- `data/policies.md`：示例企业运营政策
- `EVALUATION.md`：评测记录
- `INTERVIEW_NOTES.md`：30 秒叙述 + 面试问答准备
