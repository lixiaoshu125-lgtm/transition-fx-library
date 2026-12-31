"""合库：data/entries/*.json → library.json + site/library.js，并检查字段。
用法：python -I -X utf8 tools/build.py
还会合进：data/recipes.json（本机跑通的 ffmpeg 配方 → how.ffmpeg.filter）、data/refs.json（别的库里已有的条目，只留引用）、
data/sources.json（来源和许可证）、data/user_notes.json（用户意见，按卡号挂）、data/merge.json（重复的卡并进主卡）、data/tested.json（验过没 / 拿走这个 / 考出来的别用，按卡号挂）。
"""
import datetime, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sou  # noqa: E402  总表：通用名、片种（原件在 repos\\ziyuanku-zongbiao，2026-12-31）

ROOT = Path(__file__).resolve().parents[1]
KINDS = ["转场", "特效"]
TYPES = {"转场": ["剪切", "叠化与淡变", "推移与擦除", "缩放与模糊", "风格化转场"],
         "特效": ["速度与时间", "镜头动感", "光效与质感", "调色", "版式", "强调标注", "文字动效"]}
LEVELS = ["基础", "进阶"]
GENRES = ["宣传广告", "产品发布片", "数字人口播", "科普竖屏"]
MOODS = ["稳定克制", "柔和抒情", "轻快活泼", "紧张冲击", "科技感", "复古怀旧"]
POSITIONS = ["开头", "段内", "段落切换", "高潮", "结尾"]
WAYS = ["ffmpeg 命令", "代码框架零件", "剪辑软件里做", "提示词交给视频模型"]
REQUIRED = ["id", "name_cn", "name_en", "aliases", "kind", "type", "level", "summary", "feel", "use_when", "avoid_when",
            "genres", "position", "duration", "pitfalls", "how", "sources"]


def load(name, default):
    p = ROOT / "data" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    recipes, notes, refs, sources = load("recipes.json", {}), load("user_notes.json", {}), load("refs.json", []), load("sources.json", {})
    glrec, articles = load("gl_recipes.json", {}), load("articles.json", {})
    tested = load("tested.json", {})
    src_keys = {s["key"] for s in sources.get("收", [])}
    items, seen, problems = [], {}, []
    for f in sorted((ROOT / "data" / "entries").glob("*.json")):
        try:
            arr = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            problems.append(f"{f.name}: 不是合法 JSON（{e}）"); continue
        for e in arr:
            i = e.get("id")
            if not i: continue
            if i in seen:
                problems.append(f"{i}: 卡号重复（{seen[i]} 和 {f.name}），后一个没收"); continue
            seen[i] = f.name
            for k in REQUIRED:
                if e.get(k) in (None, "", [], {}) and k != "aliases":
                    problems.append(f"{i}: 缺 {k}")
            if e.get("kind") not in KINDS: problems.append(f"{i}: kind 只能是 转场 / 特效")
            elif e.get("type") not in TYPES[e["kind"]]: problems.append(f"{i}: type 不在「{e['kind']}」的列表里：{e.get('type')}")
            if e.get("level") not in LEVELS: problems.append(f"{i}: level 不在列表里")
            for k, allowed in (("genres", GENRES), ("mood", MOODS), ("position", POSITIONS)):
                bad = [x for x in e.get(k) or [] if x not in allowed]
                if bad: problems.append(f"{i}: {k} 里有列表外的值 {bad}")
            for s in e.get("sources") or []:
                if s.get("key") not in src_keys: problems.append(f"{i}: sources 里的 {s.get('key')} 不在 data/sources.json 的「收」里")
            how = e.setdefault("how", {})
            # 本机跑通的 ffmpeg 配方：预览就是照它渲的
            r = recipes.get(i)
            if r and r.get("export", True):
                ff = how.setdefault("ffmpeg", {})
                ff["filter"] = r["filter"]; ff["inputs"] = r["in"]; ff["tested"] = True
            # gl-transitions 的预览是用本机 Chrome 的 WebGL 渲的（tools/render_gl.py）
            if i in glrec:
                how["gl_tested"] = glrec[i]["glsl"]
            e["read_more"] = articles.get(i, [])
            # 预览
            if (ROOT / "site" / "media" / f"{i}.mp4").is_file():
                e["preview"] = {"video": f"media/{i}.mp4", "poster": f"media/{i}.jpg", **(e.get("preview") or {})}
            else:
                problems.append(f"{i}: 没有预览片 site/media/{i}.mp4（跑 tools/render_previews.py）")
            ways = []
            if how.get("ffmpeg"): ways.append(WAYS[0])
            if how.get("gl") or how.get("remotion") or how.get("hyperframes"): ways.append(WAYS[1])
            if how.get("editor"): ways.append(WAYS[2])
            if how.get("prompt"): ways.append(WAYS[3])
            if not ways: problems.append(f"{i}: how 里一种做法都没有")
            e["ways"] = ways
            e.setdefault("mood", []); e.setdefault("related", []); e.setdefault("see_also", []); e.setdefault("sound", "")
            e["user_notes"] = list(dict.fromkeys((e.get("user_notes") or []) + notes.get(i, [])))
            tk = tested.get(i, {})  # 验过没：没有记录的一律写「没验过」
            e["take"] = tk.get("take", []); e["tested"] = tk.get("tested", []); e["tested_brief"] = tk.get("brief") or "没验过"
            if tk.get("avoid") and tk["avoid"] not in e["avoid_when"]: e["avoid_when"] = e["avoid_when"].rstrip() + " " + tk["avoid"]
            e["src_file"] = f.name
            items.append(e)
    # 合并：同一个效果出现两次的并成一张（data/merge.json），被并的留在主卡的 variants 里当另一种做法（2026-12-31）
    by, redirect = {e["id"]: e for e in items}, {}
    for head, cfg in load("merge.json", {}).items():
        if head.startswith("_"): continue
        c = by.get(head)
        if not c: problems.append(f"merge.json: 没有主卡 {head}"); continue
        for m in cfg["merge"]:
            v = by.get(m)
            if not v or m in redirect or m == head: problems.append(f"merge.json: {head} 要并的 {m} 不存在或已被并"); continue
            redirect[m] = head
            c.setdefault("variants", []).append({"why": cfg.get("why", ""), **{k: v[k] for k in ("id", "name_cn", "name_en", "summary", "use_when", "avoid_when", "duration", "pitfalls", "how", "ways", "sound", "preview") if v.get(k)}})
            c["aliases"] = list(dict.fromkeys((c.get("aliases") or []) + [v["name_cn"], v["name_en"], *(v.get("aliases") or [])]))
            for k in ("genres", "mood", "position", "sources", "see_also", "related", "read_more", "take", "tested", "user_notes"):
                c[k] = c[k] + [x for x in v.get(k) or [] if x not in c[k]]
            c["ways"] = [w for w in WAYS if w in c["ways"] + v["ways"]]
    items = [e for e in items if e["id"] not in redirect]
    for e in items:
        e["related"] = [r for r in dict.fromkeys(redirect.get(r, r) for r in e["related"]) if r != e["id"]]
    ids = {e["id"] for e in items}
    ref_ids = {r["id"] for r in refs}
    for e in items:
        for r in e["related"]:
            if r not in ids: problems.append(f"{e['id']}: related 里的 {r} 不存在")
        for s in e["see_also"]:
            if s.get("id") not in ref_ids: problems.append(f"{e['id']}: see_also 里的 {s.get('id')} 不在 data/refs.json")
    for r in refs:
        if r["id"] in ids: problems.append(f"{r['id']}: 引用条目和本库条目卡号撞了")
    items.sort(key=lambda e: (KINDS.index(e["kind"]) if e["kind"] in KINDS else 9,
                              TYPES.get(e["kind"], []).index(e["type"]) if e["type"] in TYPES.get(e["kind"], []) else 9,
                              LEVELS.index(e["level"]) if e["level"] in LEVELS else 9))
    problems += sou.unify("转场", items)
    meta = {"total": len(items), "kinds": KINDS, "types": TYPES, "genres": list(dict.fromkeys(map(sou.genre, GENRES))), "moods": MOODS, "positions": POSITIONS,
            "ways": WAYS, "levels": LEVELS, "redirect": redirect, "built": datetime.date.today().isoformat()}
    (ROOT / "library.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "site" / "library.js").write_text(
        "window.LIB=" + json.dumps(items, ensure_ascii=False) + ";\nwindow.REFS=" + json.dumps(refs, ensure_ascii=False)
        + ";\nwindow.SOURCES=" + json.dumps(sources, ensure_ascii=False) + ";\nwindow.META=" + json.dumps(meta, ensure_ascii=False) + ";\n",
        encoding="utf-8")
    # 在线版给 AI 读的文件：整库 JSON、别的库的引用、来源许可证、llms.txt
    B = "https://lixiaoshu125-lgtm.github.io/transition-fx-library/"
    (ROOT / "site" / "library.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    (ROOT / "site" / "refs.json").write_text(json.dumps(refs, ensure_ascii=False), encoding="utf-8")
    (ROOT / "site" / "sources.json").write_text(json.dumps(sources, ensure_ascii=False), encoding="utf-8")
    (ROOT / "site" / "redirect.json").write_text(json.dumps(redirect, ensure_ascii=False), encoding="utf-8")
    kc = Counter(e["kind"] for e in items)
    idx = "\n".join(f"- {e['id']}｜{e['name_cn']}（{e['name_en']}）｜{e['kind']} / {e['type']}｜{e['summary'].split('预览：')[0].strip()}｜验过没：{e['tested_brief']}" for e in items)
    (ROOT / "site" / "llms.txt").write_text(
        f"# 转场特效库（transition-fx-library）\n\n{len(items)} 条（转场 {kc.get('转场', 0)}、特效 {kc.get('特效', 0)}）：做片到剪辑、包装那一步，两个镜头之间怎么接、要不要加效果。"
        f"每条有中英名、别名、几秒预览、什么时候用 / 别用、新手翻车点、建议时长、怎么做（本机跑通的 ffmpeg filter、gl-transitions / Remotion / HyperFrames 的名字、剪辑软件里在哪、提示词）、配什么声音、出处许可证。"
        f"按宣传广告片、产品发布片、数字人口播挑的。更新于 {meta['built']}。\n\n"
        f"## 怎么读（AI 直接抓下面的地址）\n- 全部条目（JSON 数组）：{B}library.json\n- 别的库里已有的转场（运镜库、视频风格图鉴，只给名字和去哪查）：{B}refs.json\n"
        f"- 来源和许可证、哪些没收和为什么：{B}sources.json\n- 某一条的网页：{B}#卡号\n- 预览片：{B}media/卡号.mp4\n"
        f"- 字段说明：https://github.com/lixiaoshu125-lgtm/transition-fx-library/blob/main/data/SCHEMA.md\n\n"
        f"## 用法\n- 默认硬切；花哨的转场 / 特效一条片子两三次以内。\n- how.ffmpeg.tested 为真的 filter 在本机 ffmpeg 9 上跑通过（640x360、24 帧的示例片段，换素材要改秒数和尺寸）。\n"
        f"- 提示词都没在视频模型上试过；剪辑软件里的位置标了「位置未核实」的是凭经验写的。\n- 剪映 / CapCut 自带特效转场不要默认能商用，见 sources.json 的「不收」。\n\n## 全部条目\n{idx}\n",
        encoding="utf-8")
    (ROOT / "data" / "build-problems.txt").write_text("\n".join(problems), encoding="utf-8")
    print(f"共 {len(items)} 条：", dict(Counter(e["kind"] for e in items)), f"；另有 {len(redirect)} 条重复的并进了主卡；别的库的引用 {len(refs)} 条")
    print(f"问题 {len(problems)} 条" + ("（见 data/build-problems.txt）" if problems else ""))
    for p in problems[:30]: print("  -", p)


if __name__ == "__main__":
    main()
