from pathlib import Path


def list_material_files() -> list[str]:
    """列出项目 materials 目录中的 UTF-8 文本资料。"""
    project_dir = Path(__file__).parent
    materials_dir = project_dir / "materials"
    return [
        path.relative_to(project_dir).as_posix()
        for path in sorted(materials_dir.glob("*.txt"))
    ]


def read_text_file(file_path: str) -> str:
    """读取 UTF-8 文本文件，作为生成学习计划的参考资料。"""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"找不到资料文件：{path}")
    return path.read_text(encoding="utf-8")
