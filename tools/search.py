"""命令行检索转场特效库（不用装任何包）。

  python -I -X utf8 tools/search.py 口播 切                    # 关键词搜（空格分开，都要命中）
  python -I -X utf8 tools/search.py --kind 转场 --genre 数字人口播 --position 段落切换
  python -I -X utf8 tools/search.py --mood 科技感 --way "ffmpeg 命令"
  python -I -X utf8 tools/search.py --get tf-cross-dissolve    # 取一条的全部内容（含跑通的 ffmpeg 配方）
  python -I -X utf8 tools/search.py --facets                   # 有哪些分类、各多少条
  python -I -X utf8 tools/search.py --refs 甩                  # 查别的库里已有的转场（运镜库、风格图鉴）
加 --json 输出 JSON。
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = "http://127.0.0.1:8785/site/index.html"


def lib():
    return json.loads((ROOT / "library.json").read_text(encoding="utf-8"))


def refs():
    p = ROOT / "data" / "refs.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _hay(e):
    return json.dumps({k: v for k, v in e.items() if k not in ("preview", "src_file")}, ensure_ascii=False).lower()


def brief(e):
    return {"id": e["id"], "名字": e["name_cn"], "英文": e["name_en"], "大类": e["kind"], "类型": e["type"], "级别": e["level"],
            "长什么样": e["summary"], "什么时候用": e["use_when"], "别用": e["avoid_when"], "片种": e["genres"],
            "位置": e["position"], "建议时长": e["duration"], "怎么做": e["ways"], "看预览": f"{BOARD}#{e['id']}"}


def search(words=(), kind=None, type_=None, genre=None, mood=None, position=None, way=None, limit=20):
    out = []
    for e in lib():
        if kind and e["kind"] != kind: continue
        if type_ and e["type"] != type_: continue
        if genre and genre not in e["genres"]: continue
        if mood and mood not in e.get("mood", []): continue
        if position and position not in e["position"]: continue
        if way and way not in e["ways"]: continue
        h = _hay(e)
        if all(w.lower() in h for w in words): out.append(e)
    return out[:limit]


def get(id):
    k = id.strip().lower()
    for e in lib():
        if k in (e["id"].lower(), e["name_cn"].lower(), e["name_en"].lower()) or k in [a.lower() for a in e.get("aliases") or []]:
            return {**e, "看预览": f"{BOARD}#{e['id']}"}
    return {"错误": f"没有这条：{id}。用 search_fx 搜一下。"}


def find(query="", kind=None, type=None, genre=None, mood=None, position=None, way=None, limit=20):
    r = [brief(e) for e in search(query.split(), kind, type, genre, mood, position, way, limit)]
    return {"共找到": len(r), "列出": r, "下一步": "挑中后用 get_fx(id) 取全文（含跑通的 ffmpeg 配方）；给用户挑时发「看预览」链接（要先开看板 python -I -X utf8 tools/serve.py）。默认硬切，花哨的一条片子两三次以内。"}


def find_refs(query=""):
    r = [x for x in refs() if query.lower() in json.dumps(x, ensure_ascii=False).lower()]
    return {"共找到": len(r), "列出": r[:60]}


def facets():
    L = lib()
    c = lambda key: dict(Counter(x for e in L for x in (e.get(key) if isinstance(e.get(key), list) else [e.get(key)])))
    return {"共": len(L), "大类": c("kind"), "类型": c("type"), "片种": c("genres"), "情绪": c("mood"), "位置": c("position"), "怎么做": c("ways"),
            "别的库里的引用": dict(Counter(r["lib"] for r in refs()))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="*")
    for a in ("kind", "type", "genre", "mood", "position", "way", "get", "refs"): ap.add_argument("--" + a)
    ap.add_argument("--limit", type=int, default=20); ap.add_argument("--facets", action="store_true"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.facets: res = facets()
    elif a.get:
        res = get(a.get)
    elif a.refs is not None:
        res = [r for r in refs() if a.refs.lower() in json.dumps(r, ensure_ascii=False).lower()]
    else:
        res = [brief(e) for e in search(a.words, a.kind, a.type, a.genre, a.mood, a.position, a.way, a.limit)]
    if a.json or not isinstance(res, list): print(json.dumps(res, ensure_ascii=False, indent=1)); return
    for r in res:
        if "名字" in r:
            print(f"{r['id']}｜{r['名字']}（{r['英文']}）｜{r['类型']}｜{'、'.join(r['位置'])}｜{'、'.join(r['怎么做'])}\n    {r['长什么样']}\n    用：{r['什么时候用']}")
        else:
            print(f"{r['id']}｜{r['name_cn']}｜在「{r['lib']}」里查｜{r['url']}")
    print(f"—— {len(res)} 条")


if __name__ == "__main__":
    main()
