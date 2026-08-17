import json
from pathlib import Path
from time import perf_counter

from app import build_study_plan


TEST_CASES = [
    {
        "topic": "计算机网络",
        "keyword": "计算机网络",
        "use_materials": True,
        "expected_tools": ["list_material_files", "read_text_file"],
    },
    {
        "topic": "Python 异常处理",
        "keyword": "Python",
        "use_materials": True,
        "expected_tools": ["list_material_files", "read_text_file"],
    },
    {
        "topic": "操作系统",
        "keyword": "操作系统",
        "use_materials": True,
        "expected_tools": ["list_material_files"],
    },
    {
        "topic": "线性代数",
        "keyword": "线性代数",
        "use_materials": True,
        "expected_tools": ["list_material_files"],
    },
    {
        "topic": "数据结构",
        "keyword": "数据结构",
        "use_materials": False,
        "expected_tools": [],
    },
]


def has_required_structure(plan: str) -> bool:
    """检查学习计划是否包含约定的基本 Markdown 结构。"""
    required_sections = ["学习目标", "最小练习", "知识卡片"]
    return (
        plan.lstrip().startswith("# ")
        and all(section in plan for section in required_sections)
        and plan.count("### ") >= 4
    )


def main() -> None:
    passed = 0
    results: list[dict[str, object]] = []

    for case in TEST_CASES:
        tool_trace: list[str] = []
        run_stats: dict[str, int] = {}
        print(f"\n正在评测：{case['topic']}")

        started_at = perf_counter()
        try:
            plan = build_study_plan(
                case["topic"],
                case["use_materials"],
                tool_trace,
                run_stats,
            )
            elapsed_seconds = perf_counter() - started_at
        except Exception as error:
            elapsed_seconds = perf_counter() - started_at
            print(f"FAIL：运行出错：{error}")
            results.append(
                {
                    "topic": case["topic"],
                    "passed": False,
                    "error": str(error),
                    "elapsed_seconds": round(elapsed_seconds, 2),
                    "tool_trace": tool_trace,
                    **run_stats,
                }
            )
            continue

        tools_correct = tool_trace == case["expected_tools"]
        topic_correct = case["keyword"].lower() in plan.lower()
        structure_correct = has_required_structure(plan)

        case_passed = tools_correct and topic_correct and structure_correct
        if case_passed:
            print("PASS")
            passed += 1
        else:
            print("FAIL")
            print(f"预期工具：{case['expected_tools']}")
            print(f"实际工具：{tool_trace}")
            print(f"答案包含主题关键词：{topic_correct}")
            print(f"答案结构完整：{structure_correct}")

        print(
            f"指标：{elapsed_seconds:.2f} 秒，"
            f"{run_stats['api_calls']} 次模型请求，"
            f"{run_stats['total_tokens']} Tokens"
        )
        results.append(
            {
                "topic": case["topic"],
                "use_materials": case["use_materials"],
                "passed": case_passed,
                "tools_correct": tools_correct,
                "topic_correct": topic_correct,
                "structure_correct": structure_correct,
                "expected_tools": case["expected_tools"],
                "tool_trace": tool_trace,
                "elapsed_seconds": round(elapsed_seconds, 2),
                **run_stats,
            }
        )

    print(f"\n评测结果：{passed}/{len(TEST_CASES)} 通过")
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(exist_ok=True)
    report_path = output_dir / "eval_report.json"
    report = {
        "summary": {
            "passed": passed,
            "total": len(TEST_CASES),
            "pass_rate": passed / len(TEST_CASES),
        },
        "cases": results,
    }
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"评测报告已保存到：{report_path}")

    if passed != len(TEST_CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
