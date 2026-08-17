# 学习资料整理 Agent

一个使用 Python 和 DeepSeek 构建的入门级 AI Agent。用户输入学习主题后，Agent 可以自主查看本地资料列表、判断资料是否相关、读取相关资料，并生成结构化的 Markdown 学习计划。

## 核心能力

- 使用 DeepSeek Tool Calls 自主选择工具
- 支持列出和读取本地 UTF-8 文本资料
- 通过最多三轮的 Agent Loop 完成“模型 → 工具 → 模型”流程
- 只允许访问 `materials` 目录，并尊重用户是否允许使用资料的选择
- 自动清理模型偶尔添加的外层 Markdown 代码围栏
- 评测工具选择、主题相关性、输出结构、耗时和 Token 用量

## 工作流程

```text
用户输入主题
    ↓
DeepSeek 判断是否需要工具
    ↓
list_material_files 列出资料
    ↓
DeepSeek 判断资料相关性
    ↓
read_text_file 读取相关资料（可选）
    ↓
DeepSeek 生成学习计划
    ↓
保存到 outputs/study_plan.md
```

## 项目结构

```text
ai-agent/
├── app.py                 # Agent 主流程、工具注册和调用循环
├── tools.py               # 本地资料工具
├── eval_agent.py          # 自动评测与指标统计
├── materials/             # Agent 可访问的文本资料
├── outputs/               # 运行结果和评测报告
├── requirements.txt       # Python 依赖
└── README.md
```

## 安装与配置

需要 Python 3.10 或更高版本。

```powershell
python -m pip install -r requirements.txt
```

运行前设置环境变量：

```powershell
$env:DEEPSEEK_API_KEY="你的 DeepSeek API Key"
```

在 PyCharm 中也可以把 `DEEPSEEK_API_KEY` 添加到运行配置的“环境变量”中。不要把真实密钥写入代码或提交到 GitHub。

## 运行 Agent

```powershell
python app.py
```

输入学习主题，并选择是否允许 Agent 使用 `materials` 目录中的资料。生成结果保存到 `outputs/study_plan.md`。

## 运行评测

```powershell
python eval_agent.py
```

评测覆盖相关资料、无关资料和禁止使用资料三种分支。它会真实调用 DeepSeek，完整测试预计产生 11 次模型请求。结果保存到 `outputs/eval_report.json`。

### 当前基线

模型：`deepseek-v4-flash`。以下为 2026-08-17 的单次运行结果：

| 指标 | 结果 |
|---|---:|
| 测试案例 | 5 |
| 通过率 | 100%（5/5） |
| 模型请求总数 | 11 |
| Token 总数 | 15,416 |
| 总耗时 | 68.90 秒 |
| 平均耗时 | 13.78 秒/任务 |

单次小样本结果不能代表长期稳定性，模型决策也可能存在随机波动。

## 当前限制

- 只支持 UTF-8 `.txt` 资料
- 主要根据文件名判断资料相关性
- 当前评测集只有 5 个案例
- 尚未提供网页界面、流式输出和历史任务管理
