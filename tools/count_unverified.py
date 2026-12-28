"""数 how.editor 里剪映 / PR 位置还标着「未核实」的条目数（按条目数，不按出现次数）。
用法：python -I -X utf8 tools/count_unverified.py [--list]
数法：读 library.json；每条的 how.editor 按句号切句，句首写了哪个软件（剪映 / CapCut / PR / 剪辑软件）就算哪个软件的句子，
「剪映 / PR：」两边都算，没写软件名的句子跟上一句；句子里有「未核实 / 没核实 / 没查到」就算这条在那个软件上未核实。
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLAG = re.compile("未核实|没核实|没查到")


def split(ed):
    """返回 {'剪映': [句...], 'PR': [句...]}"""
    out, cur = {"剪映": [], "PR": []}, []
    for s in re.split(r"(?<=。)", ed):
        s = s.strip()
        if not s:
            continue
        head = re.match(r"^[^：:，。]{0,24}[：:]", s)
        h = head.group(0) if head else ""
        tags = []
        if re.search("剪映|CapCut|剪辑软件", h): tags.append("剪映")
        if re.search("PR|剪辑软件", h): tags.append("PR")
        if not head and re.match("^(所有)?剪辑软件", s): tags = ["剪映", "PR"]
        if tags: cur = tags
        elif head and re.search("达芬奇|AE|After", h): cur = []
        for t in cur: out[t].append(s)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lib = json.loads((ROOT / "library.json").read_text(encoding="utf-8"))
    any_, jy, pr, rows = 0, 0, 0, []
    for e in lib:
        ed = e["how"].get("editor") or ""
        sp = split(ed)
        a = bool(FLAG.search(ed)); j = any(FLAG.search(s) for s in sp["剪映"]); p = any(FLAG.search(s) for s in sp["PR"])
        any_ += a; jy += j; pr += p
        rows.append((e["id"], "剪映" if j else "", "PR" if p else "", "其它" if a and not j and not p else ""))
    print(f"共 {len(lib)} 条；editor 里任何地方标未核实的 {any_} 条；剪映位置未核实 {jy} 条；PR 位置未核实 {pr} 条")
    if "--list" in sys.argv:
        for r in rows: print("  ", *r)


if __name__ == "__main__":
    main()
