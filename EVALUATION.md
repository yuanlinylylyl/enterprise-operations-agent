# 评测记录

运行 `python eval.py` 后的真实结果（DeepSeek 真实模式，2026-08-20）：

- 模式：DeepSeek 真实模型（deepseek-chat），非 mock
- 规则来源：`data/rules.json`（模型提议 + 人工审核）
- 必填规则：5 个基础必填 + 1 个条件必填（境外客户才需要境外资金来源证明）
- 任务数：7
- 通过数：7
- 通过率：100%
- 平均延迟（秒）：4.51（DeepSeek 真实模式，2026-08-20 最新）
- 平均工具调用次数：1.7
- 失败案例及原因：无
- 条件必填：`overseas_funding_proof` 仅当 `is_overseas=true` 时必填
- artifact_check：通过（`agent.py` 生成的补全申请单会被 `eval.py` 复检）
- LLM 裁判（`judge.py`）：智谱 GLM 独立判卷 7/7；考卷由智谱自动生成 + 人工审核修正
- 下一步：政策库扩到 15-30 条，评测集扩到 15-20 条，记录每次调用的 token 成本
