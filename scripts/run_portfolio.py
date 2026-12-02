"""运行 PaperCoder 上游阶段，并记录每次运行的产物与日志。"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tokenize


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper", type=Path, help="上游支持的结构化 JSON 或单文件 LaTeX")
    parser.add_argument("--model", default="o3-mini")
    parser.add_argument("--output", required=True, type=Path, help="本次运行的新目录")
    args = parser.parse_args()
    paper = args.paper.resolve()
    output = args.output.resolve()
    if not paper.is_file() or paper.suffix.lower() not in {".json", ".tex"}:
        parser.error("请提供现有的 .json 或 .tex 文件")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        parser.error("请先设置 OPENAI_API_KEY")
    if output.exists():
        parser.error("请为本次运行指定一个新目录")
    logs = output / "logs"
    work = output / "artifacts"
    repo = output / "repository"
    for folder in (logs, work, repo):
        folder.mkdir(parents=True)
    manifest = {"论文": paper.name, "模型": args.model, "阶段": []}
    manifest_path = output / "运行记录.json"

    def run(name, action):
        started = time.monotonic()
        record = {"名称": name, "状态": "失败"}
        manifest["阶段"].append(record)
        try:
            action()
            record["状态"] = "完成"
        except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError) as exc:
            record["错误"] = str(exc)
            raise
        finally:
            record["耗时秒"] = round(time.monotonic() - started, 2)
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    def upstream(stage, script, *options):
        log = logs / f"{stage}.log"
        with log.open("wb") as handle:
            subprocess.run(
                [sys.executable, "-X", "utf8", str(ROOT / "codes" / script), *options],
                cwd=ROOT,
                stdout=handle,
                stderr=subprocess.STDOUT,
                check=True,
            )

    def verify():
        files = sorted(repo.rglob("*.py"))
        if not files:
            raise ValueError("生成目录中没有 Python 源文件")
        for file in files:
            if not file.resolve().is_relative_to(repo):
                raise ValueError(f"源文件位于生成目录之外：{file}")
            with tokenize.open(file) as source:
                compile(source.read(), str(file.relative_to(repo)), "exec")
        manifest["已检查的 Python 文件"] = [file.relative_to(repo).as_posix() for file in files]

    shared = ("--paper_name", paper.stem, "--gpt_version", args.model, "--output_dir", str(work))
    try:
        if paper.suffix.lower() == ".json":
            clean = work / "cleaned.json"
            run("预处理", lambda: upstream("preprocess", "0_pdf_process.py",
                "--input_json_path", str(paper), "--output_json_path", str(clean)))
            paper_options = ("--pdf_json_path", str(clean))
        else:
            paper_options = ("--pdf_latex_path", str(paper), "--paper_format", "LaTeX")
        run("实现规划", lambda: upstream("planning", "1_planning.py", *shared, *paper_options))
        run("提取配置", lambda: upstream("config", "1.1_extract_config.py",
            "--paper_name", paper.stem, "--output_dir", str(work)))
        run("保存配置", lambda: shutil.copy2(work / "planning_config.yaml", repo / "config.yaml"))
        run("组件分析", lambda: upstream("analysis", "2_analyzing.py", *shared, *paper_options))
        run("生成代码", lambda: upstream("coding", "3_coding.py", *shared, *paper_options,
            "--output_repo_dir", str(repo)))
        run("检查语法", verify)
    except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError):
        print(f"运行中止，请检查 {manifest_path} 和 {logs}", file=sys.stderr)
        return 1
    print(f"生成与语法检查完成：{repo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
