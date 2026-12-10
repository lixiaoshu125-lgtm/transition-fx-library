"""照 data/recipes.json 用 ffmpeg 渲每条的预览片（不花钱，素材是本机的开放电影片段）。
用法：python -I -X utf8 tools/render_previews.py [--force] [卡号 ...]
要有：ffmpeg；素材片段在 research/src/clips/（不进 git，怎么来的见 进度.md 和 data/sources.json 的「预览素材」）。
出：site/media/<卡号>.mp4（640x360，无声）和 <卡号>.jpg（封面）。渲完跑 tools/build.py。
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "research" / "src" / "clips"
MEDIA = ROOT / "site" / "media"
FONT = r"'C\:/Windows/Fonts/msyh.ttc'"   # drawtext 不给字体文件会崩；路径里的冒号要转义
LABEL = "drawtext=fontfile=FONT:text='{t}':x={x}:y=12:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=6"


def graph(r):
    """把配方拼成完整的 filter_complex，输出 [final]。原片另作最后一路输入，给 split / seq 对比用。"""
    f, mode, n = r["filter"], r.get("mode", "plain"), len(r["in"])
    if r.get("deco"):
        f += ";" + r["deco"]
    elif mode == "split":   # 左半原片，右半效果
        f += (f";[{n}:v]crop=320:360:0:0[L];[out]crop=320:360:320:0[R];[L][R]hstack=inputs=2,"
              "drawbox=x=319:y=0:w=2:h=360:color=white:t=fill,"
              + LABEL.format(t="原片", x=12) + "," + LABEL.format(t="加效果", x=332) + "[final]")
    elif mode == "seq":     # 前半原片，后半效果
        f += (f";[{n}:v]trim=0:1.25,setpts=PTS-STARTPTS[L];[out]trim=1.25:2.5,setpts=PTS-STARTPTS[R];[L][R]concat=n=2:v=1:a=0,"
              + LABEL.format(t="原片", x=12) + ":enable='lt(t,1.25)'," + LABEL.format(t="加效果", x=12) + ":enable='gte(t,1.25)'[final]")
    else:
        f += ";[out]null[final]"
    return f.replace("FONT", FONT)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    force = "--force" in sys.argv
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    rec = {k: v for k, v in json.loads((ROOT / "data" / "recipes.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    MEDIA.mkdir(parents=True, exist_ok=True)
    bad = []
    for sid in want or rec:
        r, out = rec[sid], MEDIA / f"{sid}.mp4"
        if out.exists() and not force:
            continue
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        for name in r["in"] + [r["in"][0]]:
            cmd += ["-i", str(CLIPS / f"{name}.mp4")]
        cmd += ["-filter_complex", graph(r), "-map", "[final]", "-an", "-r", "24", "-pix_fmt", "yuv420p", "-c:v", "libx264",
                "-crf", str(r.get("crf", 25)), "-preset", "slow", "-movflags", "+faststart", str(out)]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode:
            bad.append(sid); print(f"× {sid}: {p.stderr.strip()[-400:]}"); out.unlink(missing_ok=True); continue
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                                   capture_output=True, text=True).stdout.strip() or 0)
        t = r.get("poster_t", dur * 0.72)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out), "-frames:v", "1",
                        "-q:v", "4", str(MEDIA / f"{sid}.jpg")], check=True)
        print(f"✓ {sid}  {dur:.1f}s  {out.stat().st_size // 1024} KB")
    print(f"失败 {len(bad)} 条：{bad}" if bad else "全部渲完")


if __name__ == "__main__":
    main()
