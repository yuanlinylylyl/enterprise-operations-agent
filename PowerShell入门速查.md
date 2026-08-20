# PowerShell 入门速查（从零开始）

## 第 0 步：在这个文件夹里打开 PowerShell

打开文件夹：
`C:\Users\xiaolin\Desktop\投递公司\语用科技\项目\financial-agent-demo`

在文件夹顶部的“地址栏”里输入 `powershell`，按回车。这样 PowerShell 一打开就在项目目录里。

## 第 1 步：复制 .env 模板

```powershell
Copy-Item .env.example .env
```

作用：把 `.env.example` 复制成 `.env`。
为什么：`.env` 是真正存放 API Key 的文件，`.gitignore` 已把它排除，不会上传到 GitHub；`.env.example` 是模板，没有你的 Key。

## 第 2 步：编辑 .env

```powershell
notepad .env
```

作用：用记事本打开 `.env`。
为什么：`.env` 不是双击就能编辑的普通文件，用记事本最稳。
操作：把 `DEEPSEEK_API_KEY=` 后面改成你的 Key，例如 `DEEPSEEK_API_KEY=sk-xxxxxxxx`，按 `Ctrl+S` 保存，关闭。

## 第 3 步：进入虚拟环境

```powershell
.\.venv\Scripts\Activate.ps1
```

作用：启用这个项目专属的 Python 环境。
为什么：项目依赖（openai、numpy 等）只装在这个 `.venv` 里；激活后，你打 `python` 用的就是它，而不是电脑上的其他 Python。
提示：`.\` 表示“当前文件夹”，所以这一行意思是“运行当前文件夹里的 Activate.ps1”。

如果提示“禁止运行脚本”，先执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

再重新激活。作用：只对当前这个 PowerShell 窗口放开脚本权限，不改系统设置。

## 第 4 步：运行 demo

```powershell
python agent.py
```

作用：运行企业运营 Agent 的演示，执行客户准入审核工作流。
为什么：你会看到 `search_policy`（检索政策）、`get_application`（读取申请）、`submit_application`（提交并收到缺失反馈）、补正重提、最终结论。
判断是否用了真实模型：输出里有 `"mock": false` 就是真 DeepSeek；有 `fallback_reason` 说明 Key 没生效，回退到了 mock。

## 第 5 步：运行评测

```powershell
python eval.py
```

作用：跑 5 个任务，输出通过率、平均延迟、平均工具调用次数。
为什么：这些真实数字要填进 `EVALUATION.md` 和简历，是“用证据说话”的关键。

## 常见问题

- 输入命令没反应：确认先按了回车，且复制内容不包含 `>` 提示符。
- 提示找不到文件：先确认你打开的 PowerShell 就在项目文件夹里；不对就执行
  ```powershell
  cd "C:\Users\xiaolin\Desktop\投递公司\语用科技\项目\financial-agent-demo"
  ```
- 中文路径乱码：命令里有中文时，用英文双引号把整个路径包起来。
