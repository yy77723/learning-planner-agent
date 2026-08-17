import json
import os
from pathlib import Path

from openai import OpenAI, OpenAIError

from tools import list_material_files, read_text_file

MATERIALS_DIR = (Path(__file__).parent / "materials").resolve()
MAX_AGENT_STEPS = 3

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_material_files",
            "description": "列出项目 materials 目录中可供参考的文本资料。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_text_file",
            "description": "读取 list_material_files 返回的某个文本资料。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "用户提供的资料文件路径。",
                    }
                },
                "required": ["file_path"],
            },
        },
    }
]


def clean_markdown(content: str) -> str:
    """移除模型偶尔添加在整篇回答外层的 Markdown 代码围栏。"""
    cleaned = content.strip()
    if cleaned.startswith("```markdown") and cleaned.endswith("```"):
        cleaned = cleaned[len("```markdown") : -len("```")].strip()
    return cleaned + "\n"


def execute_tool(tool_name: str, arguments_json: str) -> str:
    """执行模型请求的工具，但只允许访问 materials 目录。"""
    arguments = json.loads(arguments_json)

    if tool_name == "list_material_files":
        return json.dumps(list_material_files(), ensure_ascii=False)

    if tool_name != "read_text_file":
        raise RuntimeError(f"不支持的工具：{tool_name}")

    file_path = arguments["file_path"]
    requested_path = (Path(__file__).parent / file_path).resolve()
    if not requested_path.is_relative_to(MATERIALS_DIR):
        raise RuntimeError("模型只能读取 materials 目录中的资料。")
    return read_text_file(str(requested_path))


def build_study_plan(
    topic: str,
    use_materials: bool,
    tool_trace: list[str] | None = None,
    run_stats: dict[str, int] | None = None,
) -> str:
    """调用 DeepSeek，根据学习主题生成 Markdown 学习计划。"""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("没有找到 DEEPSEEK_API_KEY，请先配置环境变量。")

    if run_stats is not None:
        run_stats.update(
            {
                "api_calls": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            }
        )

    request = (
        f"请为“{topic}”生成一份适合初学者的 Markdown 学习计划。"
        "用户使用 Windows 系统，所有命令示例必须适用于 Windows。"
        "计划必须包含学习目标、四个学习步骤、一个最小练习，"
        "以及一张知识卡片。直接输出 Markdown 正文，"
        "不要用 Markdown 代码围栏包裹整篇内容。"
    )
    if use_materials:
        request += (
            "\n\n用户允许参考项目中的本地资料。请先调用 list_material_files，"
            "只有文件名与学习主题明显相关时，才调用 read_text_file；"
            "文件名明显无关时不要读取，直接生成计划。"
        )
    else:
        request += "\n\n用户不允许使用本地资料，请不要调用工具，直接生成学习计划。"

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    messages = [
        {
            "role": "system",
            "content": "你是一名学习规划助手，请使用清晰、简洁的中文回答。",
        },
        {
            "role": "user",
            "content": request,
        },
    ]
    for _ in range(MAX_AGENT_STEPS):
        response = client.chat.completions.create(
            model="deepseek-v4-flash", messages=messages, tools=TOOLS
        )
        if run_stats is not None:
            run_stats["api_calls"] += 1
            if response.usage:
                run_stats["prompt_tokens"] += response.usage.prompt_tokens
                run_stats["completion_tokens"] += response.usage.completion_tokens
                run_stats["total_tokens"] += response.usage.total_tokens

        message = response.choices[0].message

        if not message.tool_calls:
            content = message.content
            break

        messages.append(message)
        for tool_call in message.tool_calls:
            if tool_trace is not None:
                tool_trace.append(tool_call.function.name)
            print(f"模型请求调用工具：{tool_call.function.name}")
            tool_result = execute_tool(
                tool_call.function.name,
                tool_call.function.arguments,
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                }
            )
            print("工具执行完成，正在把结果返回给模型……")
    else:
        raise RuntimeError("Agent 工具调用次数过多，已停止运行。")

    if not content:
        raise RuntimeError("DeepSeek 返回了空内容，请稍后重试。")
    return clean_markdown(content)


def save_plan(content: str) -> Path:
    """把学习计划保存到 outputs 目录，并返回文件路径。"""
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "study_plan.md"
    output_path.write_text(content, encoding="utf-8")
    return output_path


def main() -> None:
    topic = input("请输入你想学习的主题：").strip()
    if not topic:
        print("学习主题不能为空。")
        return

    answer = input("是否允许 Agent 使用 materials 目录中的资料？[Y/n]：")
    use_materials = answer.strip().lower() not in {"n", "no"}
    try:
        plan = build_study_plan(topic, use_materials)
    except (RuntimeError, OpenAIError, OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"生成失败：{error}")
        return

    output_path = save_plan(plan)
    print(f"学习计划已保存到：{output_path}")


if __name__ == "__main__":
    main()
