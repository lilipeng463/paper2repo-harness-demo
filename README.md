# Paper2Repo Harness Demo

输入结构化论文 JSON 或 LaTeX，通过模型完成实现规划、组件分析与代码生成。运行结束后检查生成的 Python 文件语法，并保留各阶段日志和中间产物。

## 环境要求

- Python 3.10+
- OpenAI API 凭据和所选模型的访问权限

## 安装与运行

在仓库根目录用 PowerShell 执行。先在当前会话设置 `OPENAI_API_KEY`，再运行示例。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/run_portfolio.py examples/Transformer.json --model o3-mini --output runs/transformer-001
```

也可输入 `examples/Transformer_cleaned.tex`。PDF 需要先用 [s2orc-doc2json](https://github.com/allenai/s2orc-doc2json) 一类工具转成上游支持的结构化 JSON。每次运行指定一个新输出目录。

## 输出

- `repository/`：生成的源代码与配置。
- `artifacts/`：规划、分析和生成阶段的中间产物。
- `logs/` 和 `运行记录.json`：阶段结果、耗时和错误。出错时先看对应日志。

静态语法检查通过后，仍需核对生成代码、准备论文实验所需的数据和环境，再执行复现。

上游：[Paper2Code](https://github.com/going-doer/Paper2Code/tree/ba9169978043d5799c8d4f4a0963e6b66a24c2e1) · [Apache 2.0](LICENSE)
