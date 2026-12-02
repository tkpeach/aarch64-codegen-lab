"""Serve checkpoint forms locally and save answers into their HTML files."""
import argparse
from html import escape
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
CHECKPOINTS = ROOT / "learning/checkpoints"
LESSON = re.compile(r"/learning/checkpoints/([A-Za-z0-9_-]+\.html)")

PORTAL_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AArch64 CodeGen Lab · 课程与检查点导航</title>
  <style>
    :root { color-scheme: light dark; font: 16px/1.6 system-ui, sans-serif; }
    body { margin: 0; background: color-mix(in srgb, CanvasText 2%, Canvas); }
    main { max-width: 48rem; margin: auto; padding: 2.5rem 1.25rem 4rem; }
    h1 { margin-bottom: .25rem; font-size: 1.85rem; }
    .subtitle { color: color-mix(in srgb, CanvasText 70%, Canvas); margin-bottom: 2rem; }
    .unit-card {
      background: Canvas;
      border: 1px solid color-mix(in srgb, CanvasText 15%, transparent);
      border-radius: .55rem;
      padding: 1.25rem 1.5rem;
      margin-bottom: 1.25rem;
      box-shadow: 0 1px 3px rgba(0,0,0,.04);
      transition: border-color .15s ease;
    }
    .unit-card:hover { border-color: color-mix(in srgb, CanvasText 40%, transparent); }
    .unit-badge {
      display: inline-block;
      font-size: .8rem;
      font-weight: 600;
      padding: .2rem .55rem;
      border-radius: .25rem;
      background: color-mix(in srgb, CanvasText 10%, Canvas);
      margin-bottom: .5rem;
    }
    .unit-title { margin: 0 0 .5rem; font-size: 1.25rem; }
    .unit-title a { color: inherit; text-decoration: none; }
    .unit-title a:hover { text-decoration: underline; }
    .unit-desc { margin: 0 0 .75rem; color: color-mix(in srgb, CanvasText 80%, Canvas); font-size: .95rem; }
    .meta-bar { font-size: .85rem; color: color-mix(in srgb, CanvasText 60%, Canvas); }
    .legacy-section { margin-top: 2.5rem; }
    details { border: 1px solid color-mix(in srgb, CanvasText 12%, transparent); border-radius: .4rem; padding: .75rem 1rem; }
    summary { font-weight: 600; cursor: pointer; }
    ul { margin: .5rem 0 0; padding-left: 1.25rem; }
    li { margin-bottom: .3rem; }
    code { font-family: ui-monospace, monospace; font-size: .9em; }
  </style>
</head>
<body>
<main>
  <h1>AArch64 CodeGen Lab</h1>
  <div class="subtitle">LLVM AArch64 代码生成与指令选择实验台 · 交互式答题门户</div>

  <div class="unit-card">
    <span class="unit-badge" style="background:#0284c7;color:#fff;">基础专题 · 先修</span>
    <h2 class="unit-title"><a href="/learning/checkpoints/Unit-4.html">ARM64 主要指令与实例：读懂一个数组循环</a></h2>
    <p class="unit-desc">从寄存器视图（X/W）、访存模式（LDR/STR）、条件标志（NZCV）与调用约定恢复一段 A64 程序的行为，为深入指令选择建立汇编基线。</p>
    <div class="meta-bar">约 90–120 分钟 · 建议在专题 1 之前学习</div>
  </div>

  <div class="unit-card">
    <span class="unit-badge" style="background:#2563eb;color:#fff;">核心专题 1</span>
    <h2 class="unit-title"><a href="/learning/checkpoints/Unit-1.html">同一表达式如何穿过两条选择路径</a></h2>
    <p class="unit-desc">以 a + (b &lt;&lt; 3) 为基线，对比 SelectionDAG 与 GlobalISel 的表示、匹配和阶段折叠，追踪位宽扩展、右移方向与运行时变量对指令选择的影响。</p>
    <div class="meta-bar">约 2–3 小时 · SelectionDAG 与 GlobalISel 对照</div>
  </div>

  <div class="unit-card">
    <span class="unit-badge" style="background:#7c3aed;color:#fff;">核心专题 2</span>
    <h2 class="unit-title"><a href="/learning/checkpoints/Unit-2.html">一个加数可以怎样编码</a></h2>
    <p class="unit-desc">用少量受控输入将寄存器移位、ADD-immediate 编码约束（imm12 与 shift=0/12）、位宽及常量准备拆解清楚，构建可证伪的反例集。</p>
    <div class="meta-bar">约 90–120 分钟 · AArch64 立即数编码与边界</div>
  </div>

  <div class="unit-card">
    <span class="unit-badge" style="background:#059669;color:#fff;">核心专题 3</span>
    <h2 class="unit-title"><a href="/learning/checkpoints/Unit-3.html">从陌生算式定位首次改写并交接</a></h2>
    <p class="unit-desc">看到最终汇编中的复合运算（如乘加融合 MADD），如何从消费者反推并在逐 pass 日志中定位首次出现的截点，产出可被独立复验的技术短报告。</p>
    <div class="meta-bar">约 2 小时 · 阶段定位与可交接报告</div>
  </div>

  <div class="legacy-section">
    <details>
      <summary>回看按天划分的历史日课 (Day 1 ~ Day 7)</summary>
      <ul>
        <li><a href="/learning/checkpoints/P1-C1.html">Day 1 (P1-C1) · SelectionDAG 基线</a></li>
        <li><a href="/learning/checkpoints/P1-C2.html">Day 2 (P1-C2) · 相邻输入盲预测</a></li>
        <li><a href="/learning/checkpoints/P2-C1.html">Day 3 (P2-C1) · GlobalISel 对照</a></li>
        <li><a href="/learning/checkpoints/P2-C2.html">Day 4 (P2-C2) · 加法立即数的受控变体</a></li>
        <li><a href="/learning/checkpoints/P2-C3.html">Day 5 (P2-C3) · 对齐与容量的边界反例</a></li>
        <li><a href="/learning/checkpoints/P3-C1.html">Day 6 (P3-C1) · 乘积消费者的迁移练习</a></li>
        <li><a href="/learning/checkpoints/P3-C2.html">Day 7 (P3-C2) · 复验、短报告与交接</a></li>
      </ul>
    </details>
  </div>
</main>
</body>
</html>
"""


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)

        # Portal index route
        if path in {"", "/", "/index.html", "/learning", "/learning/", "/learning/checkpoints", "/learning/checkpoints/"}:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            content = PORTAL_HTML.encode("utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        target_file = (ROOT / path.lstrip("/")).resolve()
        if not target_file.is_relative_to(ROOT):
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        allowed = (
            LESSON.fullmatch(path)
            or re.fullmatch(r"/learning/checkpoints/[A-Za-z0-9_-]+\.md", path)
            or path == "/learning/answers.js"
            or re.fullmatch(r"/experiments/[A-Za-z0-9_.-]+\.(ll|td|s|sh)", path)
            or (path.startswith("/evidence/") and target_file.is_file() and target_file.is_relative_to(ROOT / "evidence"))
        )

        if not allowed or not target_file.exists():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        match = LESSON.fullmatch(self.path)
        allowed_hosts = {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        allowed_origins = {f"http://{h}" for h in allowed_hosts}

        if (
            not match
            or host not in allowed_hosts
            or (origin is not None and origin not in allowed_origins)
            or self.headers.get_content_type() != "application/json"
        ):
            self.send_error(HTTPStatus.FORBIDDEN)
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 * 1024:
                raise ValueError("Invalid request size")
            answers = json.loads(self.rfile.read(size))
            if not isinstance(answers, dict) or not answers:
                raise ValueError("Expected answers")
            lesson = CHECKPOINTS / match[1]
            if lesson.is_symlink():
                raise ValueError("Expected a local lesson file")
            source = lesson.read_text(encoding="utf-8")
            for name, value in answers.items():
                if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or not isinstance(value, str):
                    raise ValueError("Invalid answer field")
                pattern = rf'(<textarea\b[^>]*\bname="{name}"[^>]*>).*?(</textarea>)'
                source, count = re.subn(
                    pattern, lambda m: m[1] + "\n" + escape(value) + m[2], source, flags=re.S
                )
                if count != 1:
                    raise ValueError("Unknown or duplicate answer field")
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=CHECKPOINTS, delete=False
            ) as output:
                temporary = Path(output.name)
                try:
                    output.write(source)
                    output.flush()
                    os.chmod(temporary, lesson.stat().st_mode & 0o777)
                    os.replace(temporary, lesson)
                finally:
                    temporary.unlink(missing_ok=True)
        except ValueError:
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        except OSError:
            self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Server ready at http://127.0.0.1:{server.server_port}/ (or http://localhost:{server.server_port}/)", flush=True)
        print(f"Portal index:  http://127.0.0.1:{server.server_port}/", flush=True)
        print(f"Unit 1 direct: http://127.0.0.1:{server.server_port}/learning/checkpoints/Unit-1.html", flush=True)
        server.serve_forever()
