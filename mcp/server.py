"""转场特效库 MCP 插件（不依赖第三方包，标准输入输出 JSON-RPC）。检索逻辑和 tools/search.py 是同一套。

注册（Claude Code / Claude 桌面版 Code 页；2026-12-09 还没注册，等用户定）：
  claude mcp add --scope user transition-fx-library -- python -I -X utf8 C:\\Users\\langh\\repos\\transition-fx-library\\mcp\\server.py
"""
import io, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import search as S  # noqa: E402

sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", newline="\n")

INSTRUCTIONS = ("转场特效库：做片到剪辑、包装那一步时用——两个镜头之间怎么接、要不要加效果、怎么用 ffmpeg / 代码 / 剪辑软件做出来。"
                "先 search_fx 按片种、位置、情绪挑候选，再 get_fx 取什么时候用 / 别用、翻车点和跑通的 ffmpeg 配方。默认硬切，花哨的转场一条片子两三次以内。"
                "拍出来的转场（甩镜、遮挡、穿越）和 HyperFrames 转场零件在别的库，用 search_refs 查去哪找。提示词都没在视频模型上试过；生成任何视频前先报价等用户同意。")
STR = {"type": "string"}
TOOLS = [
    {"name": "search_fx", "description": "搜转场和特效。query 是关键词（中文名、英文名、别名、用途，空格分开，先要都命中）；其余是筛选，都可不填。单个字只在名字、别名、标签里找；没有全中的会给部分命中的并标「中了」；词只在不显眼的字段里中时给「在哪中的」；什么都不填不返回结果；筛选词填错会列出能填的词；返回真实总数和在线链接（不用开本机服务）。",
     "inputSchema": {"type": "object", "properties": {
         "query": STR, "kind": {**STR, "description": "转场 / 特效"},
         "type": {**STR, "description": "转场：剪切、叠化与淡变、推移与擦除、缩放与模糊、风格化转场；特效：速度与时间、镜头动感、光效与质感、调色、版式、强调标注、文字动效"},
         "genre": {**STR, "description": "片种：宣传广告、产品发布片、数字人口播、科普竖屏"},
         "mood": {**STR, "description": "稳定克制 / 柔和抒情 / 轻快活泼 / 紧张冲击 / 科技感 / 复古怀旧"},
         "position": {**STR, "description": "用在片子哪：开头 / 段内 / 段落切换 / 高潮 / 结尾"},
         "way": {**STR, "description": "怎么做出来：ffmpeg 命令 / 代码框架零件 / 剪辑软件里做 / 提示词交给视频模型"},
         "limit": {"type": "integer"}}}},
    {"name": "get_fx", "description": "按卡号（或准确的中文名 / 英文名 / 别名）取一条的全部内容：长什么样、什么时候用 / 别用、翻车点、建议时长、怎么做（跑通的 ffmpeg filter、gl-transitions / Remotion / HyperFrames 的名字、剪辑软件里在哪、提示词）、配什么声音、出处许可证。",
     "inputSchema": {"type": "object", "properties": {"id": STR}, "required": ["id"]}},
    {"name": "search_refs", "description": "查别的库里已有的转场（运镜库的转场式运镜、视频风格图鉴的 HyperFrames 转场零件）：只给名字和去哪查，不重复内容。query 不填列出前 60 条。",
     "inputSchema": {"type": "object", "properties": {"query": STR}}},
    {"name": "list_facets", "description": "转场特效库有哪些分类、各多少条。", "inputSchema": {"type": "object", "properties": {}}},
]
CALL = {"search_fx": S.find, "get_fx": S.get, "search_refs": S.find_refs, "list_facets": S.facets}


def handle(req):
    m, p = req.get("method"), req.get("params") or {}
    if m == "initialize":
        return {"protocolVersion": p.get("protocolVersion", "2024-11-05"), "capabilities": {"tools": {}},
                "serverInfo": {"name": "transition-fx-library", "version": "1.0"}, "instructions": INSTRUCTIONS}
    if m == "tools/list":
        return {"tools": TOOLS}
    if m == "tools/call":
        try:
            a = p.get("arguments") or {}
            r = CALL[p["name"]](**a)
            if p["name"] == "search_fx": r = S.sou.finish(r, a.get("query", ""))
            return {"content": [{"type": "text", "text": S.sou.dump(r)}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"出错：{e!r}"}], "isError": True}
    if m == "ping":
        return {}
    return None


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        req = json.loads(line)
    except Exception:
        continue
    if "id" not in req:
        continue
    res = handle(req)
    out = {"jsonrpc": "2.0", "id": req["id"]}
    out.update({"result": res} if res is not None else {"error": {"code": -32601, "message": "method not found"}})
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.stdout.flush()
