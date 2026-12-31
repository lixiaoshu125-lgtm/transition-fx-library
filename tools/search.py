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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sou  # noqa: E402  搜索词怎么配、搜不到怎么说（七个库共用的做法，2026-12-22）
sou.LIB = "转场"

ROOT = Path(__file__).resolve().parents[1]
ONLINE = "https://lixiaoshu125-lgtm.github.io/transition-fx-library/"  # 在线版，不用开本机服务，#卡号 直接跳到那张卡


def lib():
    return json.loads((ROOT / "library.json").read_text(encoding="utf-8"))


def refs():
    p = ROOT / "data" / "refs.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _hay(e):  # 「别用」（avoid_when）不参与匹配：写着「数字人口播别用」的卡不该在搜「数字人」时出来（2026-12-22）
    return json.dumps({k: v for k, v in e.items() if k not in ("preview", "src_file", "avoid_when")}, ensure_ascii=False).lower()


def _short(e):  # 单个字只在这里找：名字、别名
    return " ".join([e["name_cn"], e["name_en"], *(e.get("aliases") or [])]).lower()


def brief(e):
    return {"id": e["id"], "名字": e["name_cn"], "英文": e["name_en"], "大类": e["kind"], "类型": e["type"], "级别": e["level"],
            "长什么样": e["summary"], "什么时候用": e["use_when"], "别用": e["avoid_when"], "片种": e["genres"],
            "位置": e["position"], "建议时长": e["duration"], "怎么做": e["ways"],
            **({"拿走这个": e["take"][0]["文"]} if e.get("take") else {}), "验过没": e.get("tested_brief") or "没验过", "看预览": f"{ONLINE}#{e['id']}"}


FILTERS = (("kind", "kind", "eq"), ("type", "type", "eq"), ("genre", "genres", "eq"), ("mood", "mood", "eq"), ("position", "position", "eq"), ("way", "ways", "eq"))


def _keep(e, f):
    for arg, key, _ in FILTERS:
        v = f.get(arg)
        if not v:
            continue
        x = e.get(key)
        if (v not in x) if isinstance(x, list) else (x != v):
            return False
    return True


def run(query="", kind=None, type=None, genre=None, mood=None, position=None, way=None):
    """返回完整结果：命中的条目（带「中了」）、总数、说明。命令行和插件都用它。"""
    L = lib()
    genre = sou.fit(genre, L, lambda e: e.get("genres"))
    f = {"kind": kind, "type": type, "genre": genre, "mood": mood, "position": position, "way": way}
    for arg, key, mode in FILTERS:  # 筛选词填错：列出能填的
        bad = sou.check_filter(arg, f.get(arg), L, lambda e, k=key: e.get(k), mode)
        if bad:
            return {"rows": [], "info": bad}
    ws = sou.words(query)
    if not ws and not any(f.values()):
        return {"rows": [], "info": sou.nothing(ws, len(L))}
    items = [e for e in L if _keep(e, f)]
    fdesc = "、".join(f"{k}={v}" for k, v in f.items() if v)
    info = {}
    if not items:  # 每个条件单独都对得上，叠在一起没有
        info["没找到"] = f"筛选条件（{fdesc}）叠在一起一条都没有；每个单独剩：" + "，".join(f"{k}={v} {sum(1 for e in L if _keep(e, {k: v}))} 条" for k, v in f.items() if v)
        return {"rows": [], "info": info}
    if not ws:
        info["说明"] = f"没填搜索词，下面是筛选条件（{fdesc}）留下的全部，按库里顺序，不是匹配排序。"
        return {"rows": [(e, [], "") for e in items], "info": info}
    rows, per = sou.rank(items, ws, _hay, _short)
    rows, all_hit = sou.pick(rows, ws)
    tiers = lambda e: [_short(e), " ".join([e["summary"], e["use_when"], e["type"], e.get("feel") or ""])]
    rows = sou.order(rows, tiers)  # 名字里中的在前，再是长什么样 / 什么时候用
    shown = lambda e: [_short(e), " ".join([e["summary"], e["use_when"], e["avoid_when"], e["type"], " ".join(e["genres"]), " ".join(e["position"])])]  # 返回里看得到的字段
    rows = [(e, got, sou.snip(sou.flat({k: v for k, v in e.items() if k not in ("preview", "src_file", "avoid_when")}), got, shown(e))) for e, got in rows]
    info.update(sou.notes(ws, per, all_hit, len(rows), len(items), f"筛选（{fdesc}）留下的" if fdesc else "转场特效库"))
    if not rows:
        info["没找到"] = "没有命中：这个库里没有和这些词相关的转场特效，不要硬套。" + ("（去掉筛选条件再搜试试）" if fdesc else "")
    return {"rows": rows, "info": info}


def search(words=(), kind=None, type_=None, genre=None, mood=None, position=None, way=None, limit=20):
    """旧接口：只返回条目列表（命令行用）。"""
    return [r[0] for r in run(" ".join(words), kind, type_, genre, mood, position, way)["rows"]][:limit]


def get(id):
    k = id.strip().lower()
    for e in lib():
        if k in (e["id"].lower(), e["name_cn"].lower(), e["name_en"].lower()) or k in [a.lower() for a in e.get("aliases") or []]:
            return {**e, "看预览": f"{ONLINE}#{e['id']}"}
    for e in lib():  # 被并进主卡的旧卡号
        if any(k == v["id"].lower() for v in e.get("variants") or []):
            return {"旧卡号": f"{id} 已并进 {e['id']}，它那份做法在 variants 里", **e, "看预览": f"{ONLINE}#{e['id']}"}
    return {"错误": f"没有这条：{id}。用 search_fx 搜一下。"}


def find(query="", kind=None, type=None, genre=None, mood=None, position=None, way=None, limit=20):
    r = run(query, kind, type, genre, mood, position, way)
    limit = max(1, min(int(limit or 20), 80))
    rows = r["rows"]
    out = {"共找到": len(rows), "总数说明": sou.total_line(len(rows), min(limit, len(rows))) if rows else "0 条", **r["info"],
           "列出": [{**brief(e), **({"中了": got} if got and r["info"].get("注意") else {}), **({"在哪中的": wh} if wh else {})} for e, got, wh in rows[:limit]]}
    out["下一步"] = ("挑中后用 get_fx(id) 取全文（含跑通的 ffmpeg 配方）；给用户挑时发「看预览」链接（在线版，不用开本机服务）。默认硬切，花哨的一条片子两三次以内。"
                  if rows else "库里没有就照实告诉用户没有，别拿不相干的卡顶；可以 search_refs 查别的库，或 list_facets 看有哪些分类。")
    return out


def find_refs(query=""):
    ws = sou.words(query)
    R = refs()
    if not ws:
        return {"共找到": len(R), "说明": f"没填词，列出前 60 条（{sou.total_line(len(R), min(60, len(R)))}）", "列出": R[:60]}
    rows, per = sou.rank(R, ws, lambda x: json.dumps(x, ensure_ascii=False), lambda x: str(x.get("name_cn") or ""))
    rows, all_hit = sou.pick(rows, ws)
    out = {"共找到": len(rows), "总数说明": sou.total_line(len(rows), min(60, len(rows))) if rows else "0 条", **sou.notes(ws, per, all_hit, len(rows), len(R), "别的库的引用"),
           "列出": [x for x, _ in rows[:60]]}
    if not rows:
        out["没找到"] = "别的库里也没有登记这个转场。"
    return out


def facets():
    L = lib()
    c = lambda key: dict(Counter(x for e in L for x in (e.get(key) if isinstance(e.get(key), list) else [e.get(key)])))
    return {"共": len(L), "大类": c("kind"), "类型": c("type"), "片种": c("genres"), "情绪": c("mood"), "位置": c("position"), "怎么做": c("ways"),
            "别的库里的引用": dict(Counter(r["lib"] for r in refs())), "在线看": ONLINE}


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
        res = find_refs(a.refs)
        res = res["列出"] if res["列出"] and not a.json else res
    else:
        res = find(" ".join(a.words), a.kind, a.type, a.genre, a.mood, a.position, a.way, a.limit)
        if res["列出"] and not a.json:
            print("；".join(f"{k}：{v}" for k, v in res.items() if k not in ("列出", "下一步", "共找到")))
            res = res["列出"]
    if a.json or not isinstance(res, list): print(json.dumps(res, ensure_ascii=False, indent=1)); return
    for r in res:
        if "名字" in r:
            print(f"{r['id']}｜{r['名字']}（{r['英文']}）｜{r['类型']}｜{'、'.join(r['位置'])}｜{'、'.join(r['怎么做'])}\n    {r['长什么样']}\n    用：{r['什么时候用']}\n    别用：{r['别用']}" + (f"\n    拿走这个：{r['拿走这个']}" if r.get('拿走这个') else '') + f"\n    验过没：{r['验过没']}")
        else:
            print(f"{r['id']}｜{r['name_cn']}｜在「{r['lib']}」里查｜{r['url']}")
    print(f"—— {len(res)} 条")


if __name__ == "__main__":
    main()
