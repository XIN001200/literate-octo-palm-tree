# -*- coding: utf-8 -*-
"""本地 Web 服务：页面负责输入与展示，真正的查找逻辑交给 finder.py 执行。

启动: python server.py [--port 8765]
访问: http://127.0.0.1:8765
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINDER = os.path.join(BASE_DIR, "finder.py")
EXTRACT = os.path.join(BASE_DIR, "extract.py")
INDEX = os.path.join(BASE_DIR, "index.html")
MARKER = "<<<JSON>>>"
MAX_LEN = 20000
MODES = {"text", "number", "time", "place", "all"}


def run_python(text, keyword, mode="text"):
    """通过标准输入把用户数据交给真正的 Python 脚本执行，并收集其输出。"""
    if mode not in MODES:
        raise ValueError("不支持的信息类型: " + str(mode))
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    if mode == "text":
        script, args, payload = FINDER, ["--json"], text + "\n" + keyword + "\n"
    else:
        script, args, payload = EXTRACT, ["--json", mode], text + "\n"
    started = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, script] + args,
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=15,
    )
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)

    if proc.returncode != 0:
        raise RuntimeError("Python 脚本执行出错: " + (proc.stderr.strip() or f"exit {proc.returncode}"))

    stdout = proc.stdout
    if MARKER not in stdout:
        raise RuntimeError("Python 脚本未返回结构化结果: " + stdout[:300])

    console, json_text = stdout.rsplit(MARKER, 1)
    result = json.loads(json_text.strip())
    result["console"] = console
    result["elapsed_ms"] = elapsed_ms
    result["python_version"] = platform.python_version()
    result["mode"] = mode
    script_name = "finder.py" if mode == "text" else "extract.py"
    result["script"] = script_name
    result["engine"] = f"{script_name} (Python {platform.python_version()})"
    return result


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            with open(INDEX, "r", encoding="utf-8") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/api/health":
            self._send(200, json.dumps({
                "ok": True,
                "python": platform.python_version(),
                "script": "finder.py + extract.py",
                "modes": sorted(MODES),
            }, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"ok": False, "error": "Not Found"}, ensure_ascii=False))

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            self._send(404, json.dumps({"ok": False, "error": "Not Found"}, ensure_ascii=False))
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_LEN * 4:
                raise ValueError("请求体过大")
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            text = str(data.get("text", ""))
            keyword = str(data.get("keyword", ""))
            mode = str(data.get("mode", "text"))
            if len(text) > MAX_LEN or len(keyword) > MAX_LEN:
                raise ValueError("输入内容过长，请控制在 20000 字符以内")
            result = run_python(text, keyword, mode)
            result["ok"] = True
            self._send(200, json.dumps(result, ensure_ascii=False))
        except Exception as exc:
            self._send(500, json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))

    def log_message(self, fmt, *args):
        sys.stderr.write("[server] " + (fmt % args) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="服务就绪后自动打开浏览器")
    args = parser.parse_args()

    # 端口被占用时顺延，避免双击启动时报 Address already in use
    server = None
    for port in range(args.port, args.port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if server is None:
        print(f"端口 {args.port}~{args.port + 19} 均被占用，请用 --port 指定其它端口。", flush=True)
        return

    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}"
    print(f"Python 查找面板已启动: {url}  (Python {platform.python_version()})", flush=True)
    print("保持本窗口开启即可使用；关闭窗口或按 Ctrl+C 停止服务。", flush=True)
    if args.open:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
