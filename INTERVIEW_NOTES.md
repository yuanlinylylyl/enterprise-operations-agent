# 面试叙述与问答准备

## 30 秒版本

> 我在毕马威做了三年金融和企业客户的数据治理与 AI 系统需求设计，独立负责部分业务部门的需求和客户对接。最近我搭了一个企业运营数字 Agent，让它完整跑通「客户准入审核」工作流：检索政策、读取申请单、提交校验、收到缺失字段反馈、从企业系统补资料、补正重提，最后输出审批结论。接 DeepSeek 真实模型后，5 个评测任务 100% 通过，平均 3.8 次工具调用。我既能拆企业流程，也能自己验证 Agent 能不能真的把活干完。

## 大白话版：这两个程序是做什么的

- `agent.py` 是“会干活的数字员工”：它先查制度（检索政策），再读申请单，试着提交；提交失败就看看缺什么，从企业系统补资料，再提交一次，直到干完，最后给你一份结果说明。
- `eval.py` 是“考官”：拿 5 个固定任务考它，检查答案里有没有关键信息，统计通过率、用时、工具调用次数。
- 为什么两个都要：只有 agent.py 说明“我搭了个东西”；加上 eval.py 才能证明“这个东西真的能稳定干活”，这就是对应 Pragmatik 说的评测器。

## 项目数据流（三输入 + 判定器 + 决策者）

- 输入 1：公司制度（`data/policies.md`）——判定标准：要哪些材料、缺了怎么办、高风险要尽调、证照要有效。
- 输入 2：申请单（`get_application`）——被检查对象：里面可能有字段没填。
- 输入 3：企业系统（`get_missing_details`）——资料源：申请单缺的字段从这里补。
- 判定器：`submit_application`——按必需字段列表校验：字段齐 -> success + 审批编号；缺字段 -> failed + 错误列表。“通过”是代码规则给的，不是模型说了算。
- 决策者：DeepSeek——看懂反馈、决定调用哪个工具、把整个流程串起来。

一句话：制度定标准，申请单是被审对象，企业系统补资料，判定器给结论，模型负责干活。

## 整个项目怎么干（一张图）

一句话：让 Agent 按公司制度，自动完成「客户准入审核并提交」整个流程，再用评测证明它能稳定干完。

输入文件：

- `data/policies.md`：公司制度/规则（判定标准）
- `data/application.json`：申请单（被检查对象）
- `data/enterprise_system.json`：企业系统资料（补缺资料源）
- `.env`：DeepSeek API Key（配置，不是业务数据）

程序：

- `agent.py`：数字员工，负责检索、工具调用、反馈循环
- `eval.py`：考官，跑 5 个任务输出通过率、延迟、工具调用次数

输出：

- 屏幕输出 trace（每一步）+ answer（最终结论，含审批编号）
- `EVALUATION.md`：评测记录
- GitHub 仓库：可展示的项目

规则来源：

- `data/policies.md` 定义标准
- `agent.py` 里的必需字段清单把标准落成代码校验

完整流程：

检索政策 -> 读取申请单 -> 提交校验 -> 收到失败反馈 -> 从企业系统补资料 -> 补正重提 -> 输出审批结论

## 政策是怎么被“读懂”的（逐步版）

政策文件本身不认识字，真正读懂的是 DeepSeek 大模型。程序只做两件事：把最相关的政策捞出来，再把结果交给模型，最后用代码校验兜底。

1. 读取：`data/policies.md` 被按空行切成 5 段文字。
2. 检索：用户问题拆成字和双字组合，和每段政策算相似度，选出最像的 3 段（这不是语义理解，是字面相似度打分）。
3. 交给模型：这 3 段政策文本作为工具结果塞回给 DeepSeek，同时系统提示词要求它必须调用工具。
4. 模型理解：DeepSeek 读政策文字，知道“要营业执照、法人、受益所有人、合同；缺字段会退回”。
5. 行动：模型调用 `get_application` 读申请单，调用 `submit_application` 提交。
6. 校验兜底：通过/失败由代码判定，模型不能自己宣布“通过”。

一句话：程序负责“找到政策”，模型负责“读懂政策”，代码负责“判定结果”。

## 代码在哪（检索部分）

- `agent.py` 里的 `tokenize`：把文字拆成字和双字（装词的袋子）。
- `agent.py` 里的 `build_index`：把 5 段政策做成词袋向量（TF-IDF）。
- `agent.py` 里的 `retrieve`：算余弦相似度，返回最像的前 3 段。
- `agent.py` 里的 `search_policy`：把前 3 段转成 JSON 返回给模型。
- `agent.py` 里的 `call_tool`：模型说“调用 search_policy”时，真正执行它的入口。

一句话版：模型 -> call_tool -> search_policy -> retrieve -> build_index/tokenize。

## 我要理解到什么程度（分层）

这个项目的架构是行业标准：RAG 检索 + 工具调用循环 + 评测器，LangChain / LangGraph / OpenAI Agents SDK 都是同一套思路，所以面试时可以放心说“这是主流 Agent 架构”。

必须理解（面试会问）：

- 每个块的输入输出：检索（问题 -> 最像的 3 段政策）、工具（读申请单/补资料/提交）、反馈循环（失败 -> 修正 -> 重试）、评测（任务集 -> 通过率）
- 数据流：制度定标准、申请单被检查、企业系统补资料、代码校验给结论、模型负责决策
- 设计原因：为什么校验在代码里、为什么数据独立成文件、为什么需要评测

可以当“封箱”理解（不背）：

- tokenize 怎么拆词、余弦公式怎么算、JSON 怎么解析、numpy 内部细节

一句话：理解“块”和“数据流”，不背“行”和“公式”。

## 为什么检索只取 3 段

- 取太少（1 段）：一个问题可能关联多条政策，缺上下文。
- 取太多（5 段全给）：浪费 token、增加成本，噪音也会干扰模型。
- 3 段是平衡点：上下文够用、成本可控，评测 5/5 通过证明够用。
- `k=3` 是可调参数，不是写死的真理；生产环境会拿 k=1/3/5 跑评测对比，选通过率最高、成本最低的那个。

## 写死的规则在哪（核心代码）

`agent.py` 第 19 行，政策翻译成的机器规则：

```python
REQUIRED_FIELDS = ["company_name", "license_no", "legal_rep", "beneficial_owner", "contract_no"]
```

`agent.py` 第 173-184 行，用规则做最终校验的函数：

```python
def submit_application(application: dict) -> str:
    missing = [f for f in REQUIRED_FIELDS if not str(application.get(f, "")).strip()]
    if missing:
        return json.dumps({"status": "failed", "errors": ["缺少字段: " + ", ".join(missing)]})
    return json.dumps({"status": "success", "approval_id": "APV-2026-0818-001"})
```

DeepSeek 的用处：它不定义规则，而是运行时“看懂政策文字、决定调哪个工具、解读失败反馈、串联整个流程、写最终总结”。代码校验负责“能不能过”，DeepSeek 负责“怎么干活”。

一句话：政策 ->（开发期，人和 AI 写代码）-> 机器规则；DeepSeek 是执行者，不是规则的制定者。

## 真正有意义的方向：政策 -> 规则（人审后生效）

- 升级版：`generate_rules.py` 让 DeepSeek 读 `policies.md`，生成 `data/rules.json`（必填字段 + 中文名），人工审核后，`agent.py` 运行时读取校验。
- 这就是行业里的 policy as code：模型提议规则 -> 人审一次 -> 规则入库 -> 自动执行。
- 回答“这有什么意义”：小 demo 没有工程增益；真实价值在政策规模大、变化频繁时，业务改政策文档，模型重新生成规则，人审一次，系统自动按新规则执行。
- 参考工具：JSON Schema、Open Policy Agent、Drools 等规则引擎。
- 诚实说明：早期版本字段确实是人为写死的；升级后，政策新增“境外客户需提交境外资金来源证明”，DeepSeek 自己提出 `overseas_funding_proof` 新字段，人审通过后系统按新规则检查。机器制定规则是真实发生的，但必须有人审。
- 最新版：`generate_rules.py` 自动读取政策 + 数据文件字段（schema），必填字段完全由 DeepSeek 根据政策判断；代码和提示词里没有任何人工写死的必填清单，人只做审核。
- 条件必填：模型还能输出 `conditional_fields`，例如“境外客户才需要境外资金来源证明” -> `{"field": "overseas_funding_proof", "required_if": {"is_overseas": true}}`；校验时按条件判断，不是一刀切。
- 人工审核门禁：`rules.json` 的 `reviewed` 是签字位，`false` 时 `agent.py` 拒绝执行，`true` 才生效——机器生成、人审签字、代码执行。

## 自然语言 -> 机器规则（内部机制，最值钱的一步）

程序发给 DeepSeek 的输入是两部分拼接：政策原文 + 数据文件里自动读出的可用字段（schema）。

模型内部实际做四种判断（不是代码规则，是语言理解 + 指令跟随）：

1. 必填判断：认出“需提交”“关键字段缺失将导致流程退回”这类要求性语言 -> 写入 required_fields。
2. 条件必填判断：认出“境外客户……需额外提交” -> 条件主体“境外客户”映射到 schema 字段 is_overseas=true，写入 conditional_fields。
3. 非必填判断：政策没提到的字段 -> 不进任何清单。
4. 字段映射：把政策里的“营业执照”映射到 schema 的 license_no，“法定代表人”映射到 legal_rep；找不到对应字段就在 note 里提示 need_schema_update（真实输出里它就建议过 legal_rep_id_card）。

输出是一份 JSON（required_fields + conditional_fields + field_labels + note），这就是“机器语言”。

代码只做三件事：json.loads 解析 -> 读取 required_fields/conditional_fields -> missing_fields 按条件做确定性校验。

一句话：模型的功劳是“读懂政策并给出结构化结论”，代码的功劳是“只执行结论，不自己拍板”。

## schema 在哪

没有单独的 schema 文件。`generate_rules.py` 第 43 行的 `load_schema()` 运行时自动读取：

- `data/application.json`（申请单字段和示例值）
- `data/enterprise_system.json`（企业系统字段和示例值）

把两者合并成字段名 + 示例值的字典，再拼进发给 DeepSeek 的提示词。示例值很重要：`overseas_funding_proof` 的值是“境外资金来源证明-附件.pdf”，模型看到值就懂字段含义。

## eval.py 的数字是怎么算的

三个数字都是循环 6 个任务累加出来的：

- 通过率：每个任务预先写好期望关键词（expect），跑完把回答 + 全程 trace 去掉空格后检查是否包含关键词；包含就算通过。passed / 总数 = 通过率。
- 平均延迟：每个任务开始前记 `start = time.time()`，跑完算 `time.time() - start`，6 个求和再除以 6。
- 平均工具调用次数：每个任务的 `tool_calls = len(out["trace"])`（trace 里每执行一个工具就记一条），6 个求和再除以 6。

真实结果（2026-08-19 DeepSeek 模式）：6/6、100%、8.61 秒、3.8 次。

诚实边界：这是“关键词命中”的简易评测；生产会用更严的评分规则或人工复核，但作为 demo 已经能证明“不是碰运气”。

闭环：`agent.py` 跑完保存补全后的申请单到 `output/application_completed.json`；`eval.py` 会读取它并再做一次规则校验（`artifact_check`），生成物和规则对得上才算完整。

条件判断对照客户属性：`missing_fields` 用申请单基础记录（`BASE_APPLICATION`）合并提交载荷来判条件，`is_overseas` 以客户档案为准；即使模型提交载荷里没带 `is_overseas`，境外客户仍按境外规则校验。

补全申请单保留完整客户档案：`final_application` 由 `BASE_APPLICATION`（含 `is_overseas` 等客户属性）合并提交字段生成，不会因为模型没提交属性就丢失它们。

## eval.py 到底怎么考（拿第 1 题举例）

考卷 `TASKS` 里第 1 题：

- 题目：`客户准入审核需要哪些材料？`
- 答案要点：`["营业执照", "法定代表人", "受益所有人", "合同"]`

老师（eval.py）对每题做 5 步：

1. 按秒表：`start = time.time()`
2. 让 Agent 做题：`out = run_agent(题目)`（和 agent.py 是同一个函数）
3. 停表：`latency = time.time() - start`
4. 数工具调用：`tool_calls = len(out["trace"])`
5. 对答案：把最终回答 + 全部中间过程拼起来、去掉空格，检查答案要点有没有出现，出现任一关键词就算 pass

6 题跑完后汇总：`passed / total` = 通过率；6 个延迟求平均；6 个工具调用数求平均；再读 `output/application_completed.json` 用 `missing_fields` 复检，输出 `artifact_check`。

真实成绩单（2026-08-19）：6/6、100%、8.55 秒、3.7 次工具调用、`artifact_check: true`。

## 参赛员和裁判是不是同一个人？

是同一个“参赛者”，但不是同一个“裁判”：

- 参赛者：`agent.py` 和 `eval.py` 都调用同一个 `run_agent()`，Agent 自己不知道考卷答案。
- 裁判：打分逻辑是独立的另一段代码（`eval.py` 的 TASKS、计时、关键词判定、汇总），Agent 不能给自己判分。

但你的直觉对了一半：考卷和答案要点确实是我们自己写的，不是完全独立的裁判。这是 demo 的局限。

生产环境的独立做法：

- 独立测试集：用例由不同团队/真实业务沉淀，Agent 开发期看不到。
- 人工或 LLM 裁判：对输出做逐条复核，不只看关键词。
- 独立评测服务：评测代码和 Agent 代码分开部署，防止“自己改自己考卷”。

面试口径：坦诚说明“评测标准是我们定义的，所以我会说这是受控演示，不是独立第三方评测；生产会用独立测试集和人工复核”。

已落地的独立化改进：测试集独立成 `data/eval_cases.json`；`judge.py` 用 DeepSeek 当 LLM 裁判逐题打分并生成 `output/eval_report.json`（pass + 原因），供人工复核。

答案要点也自动化了：`generate_cases.py` 让智谱 GLM 读 `data/policies.md`，自动设计测试问题并生成每题 `expect`（关键词）和 `rubric`（评分标准），写入 `data/eval_cases.json`；人只做审核。考卷来源从“人手写”变成“政策原文 + 模型生成 + 人审”。

独立性边界：出题/裁判默认用智谱 GLM，Agent 用 DeepSeek，模型族已分离；生产上仍建议独立团队复核。

评测与数据解耦：考卷不写死审批编号，`judge.py` 从本次运行的 `application_completed.json` 实时读取审批编号核对；换数据也能跑，不会因 ID 不同而误判。

## 真实故事：人审抓到了模型的错

- 第一次运行 `generate_rules.py`，DeepSeek 给出的字段名是 business_license、legal_rep_id、beneficial_owner_info、business_contract。
- 但申请单和企业系统里的字段名是 license_no、legal_rep、beneficial_owner、contract_no，对不上，直接跑会永远校验失败。
- 人工审核时发现并修正为系统字段名，`reviewed` 置 true，流程立刻跑通。
- 这正是“模型提议 + 人审 + 规则入库”的意义：模型提得快，人保准确；合规场景绝不能模型说了算。

## 生成规则的代码在哪（人审前）

`generate_rules.py` 第 49 行的 `main()` 是入口，核心三步：

1. 读政策：`text = POLICIES_FILE.read_text(encoding="utf-8")`
2. 调 DeepSeek：`client.chat.completions.create(model="deepseek-chat", messages=[{"role": "user", "content": PROMPT.replace("{text}", text)}])`
3. 解析并落盘：`json.loads(raw)` 后写入 `data/rules.json`，并标记 `"reviewed": false`

所以人审前的规则 = DeepSeek 解读政策生成的 JSON；人审修正后把 `reviewed` 置 true，才被 `agent.py` 使用。

## 为什么觉得“多此一举”是正常的

5 条政策、5 个字段时，硬编码确实更简单，两条路径结果一样。检索+模型的价值只在“政策规模大、变化频繁”时才显现。

例子：新政策要求“境外客户额外提交资金来源证明”。

- 硬编码版：业务把需求给开发 -> 改 REQUIRED_FIELDS -> 改校验 -> 测试 -> 发版。每次政策变更都是一次发版，50 条政策时很痛苦。
- 检索+模型版：业务直接把新政策写进 policies.md，系统下次运行检索到新段落，模型按新政策执行，不用改代码、不用发版。

减掉的不是“规则定义”的工作，而是：

- 改代码、测试、发版的工作
- 人工逐单核对几千张申请单的执行工作

不减的工作：把政策判断成规则，仍然需要业务专家（这正是我的角色）。

## 机器人 + 规则书（修正版）

想象一个机器人检查申请表：

1. 规则书（policies.md）用自然语言写着：要营业执照、法人、受益所有人、合同。
2. 人（开发期）看完规则书，把“必须有哪些字段”写进机器人脑子里的硬清单：REQUIRED_FIELDS。
3. 机器人检查前会翻规则书（检索政策），把相关页读进脑子——这是为了“解释出处”，不是自己生成清单。
4. 机器人照硬清单检查申请单（submit_application 代码校验），缺什么去资料库补，最后提交。
5. 你问它“为什么补法人”，它能翻到规则书那页说“因为规则书写了要法人”——这是解释，不是它定的规则。

所以：必填字段是**人**定的；机器人翻规则书只是执行 + 解释。

一句话：字段还是人定的，检索政策只是给模型“看规则原文 + 有出处”，不是让系统更聪明。

## 8 个高频问题

1. 什么是 RAG？
   -> 先把政策文档切片建索引，提问时先检索最相关片段，再让模型基于片段回答，减少编造。

2. Agent 和普通对话模型有什么区别？
   -> 对话模型只生成文字；Agent 可以调用工具、拿到执行结果、根据结果决定下一步，形成闭环。

3. 工具调用失败怎么办？
   -> demo 里 submit_application 返回缺少字段，Agent 先用 get_missing_details 从企业系统读缺失资料，补正后重提；系统里也没有时才向用户提问，最多重试 N 次防止死循环。

4. 你用什么检索方式？
   -> 轻量 TF-IDF 特征 + 余弦相似度，离线可跑；生产环境可以换向量库和 embedding 模型。

5. 你怎么评测？
   -> 固定任务集，看通过率、平均延迟、工具调用次数；失败案例逐个分析原因。

6. 为什么企业运营适合 Agent？
   -> 流程固定、字段明确、错误可反馈、结果可校验，适合“检索 + 逐步行动 + 可追溯”。

7. 你 demo 的局限？
   -> 政策库很小、申请单是模拟的、没有接真实企业系统；下一步扩政策库和接真实接口。

8. 你比纯业务或纯技术的人强在哪？
   -> 我懂企业客户流程，也愿意自己动手验证；能把流程翻译成需求，也能把需求变成可运行的原型。

## 红线

- 不伪造 commit 时间、不虚构指标、不说自己在大厂做过 Agent。
- 面试时主动说：这是 48 小时个人实战项目，局限是什么。
