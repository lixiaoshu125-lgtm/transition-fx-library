"""打开看板：只给本机看的网页服务，浏览器开 http://127.0.0.1:8785/site/index.html
用法：python -I -X utf8 tools/serve.py        （加 --no-open 不自动开浏览器）
"""
import functools, http.server, sys, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 8785
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
print(f"看板：http://127.0.0.1:{PORT}/site/index.html  （Ctrl+C 停）")
if "--no-open" not in sys.argv:
    try:
        webbrowser.open(f"http://127.0.0.1:{PORT}/site/index.html")
    except Exception:
        pass
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
