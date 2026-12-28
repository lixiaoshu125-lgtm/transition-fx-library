# 条目格式（data/entries/*.json）

每个文件是一个 JSON 数组，每个元素一条转场或特效。`tools/build.py` 把所有文件合成 `library.json` 和 `site/library.js`，并检查字段，问题写进 `data/build-problems.txt`。

```jsonc
{
  "id": "tf-cross-dissolve",       // 转场用 tf- 开头，特效用 fx- 开头，小写英文加连字符
  "name_cn": "叠化",
  "name_en": "Cross dissolve",
  "aliases": ["交叉溶解", "crossfade"],   // 中英别名、行话、剪映 / PR 里的叫法，搜索靠它
  "kind": "转场",                  // 转场 / 特效
  "type": "叠化与淡变",            // 见下面「类型」，要和 kind 对应
  "level": "基础",                 // 基础 / 进阶
  "summary": "……",                // 长什么样（给没见过的人讲清楚画面上发生了什么）
  "feel": "……",                   // 观众什么感觉
  "use_when": "……",               // 什么时候用：片种、内容、节奏位置都写具体
  "avoid_when": "……",             // 什么时候别用
  "genres": ["宣传广告", "产品发布片"],   // 从「片种」里选
  "mood": ["柔和抒情"],            // 从「情绪」里选（可空）
  "position": ["段落切换", "结尾"], // 用在片子哪：从「位置」里选
  "duration": "常规 0.5–1 秒……",   // 建议时长，带帧数
  "pitfalls": "……",               // 新手常见翻车点
  "how": {                         // 怎么做出来，至少写一种
    "ffmpeg": {"xfade": "fade", "note": "参数怎么改"},   // xfade = 官方转场名（只写本机 ffmpeg -h filter=xfade 里有的）；
                                   // 跑通的整段 filter 不写在这，写在 data/recipes.json，build 自动合进来（filter / inputs / tested）
    "gl": ["Fade"],                // gl-transitions 的文件名（只写核过仓库里有的）
    "remotion": "……",             // @remotion/transitions 怎么用
    "hyperframes": ["hf-transitions-dissolve"],   // 风格图鉴里的卡号，必须在 data/refs.json 里
    "editor": "剪映：…… PR：……",  // 剪辑软件里在哪找；没核实的写「位置未核实」
    "prompt": {"cn": "……", "en": "……", "note": "有没有在模型上试过"}   // 能交给视频模型时才写
  },
  "sound": "配什么声音（可空）",
  "preview": {"note": "对预览的补充说明"},   // 可不写；video / poster 由 build 按 site/media/<卡号>.mp4 自动挂
  "sources": [{"key": "ffmpeg"}],  // key 必须在 data/sources.json 的「收」里，许可证写在那边
  "related": ["tf-dip-to-black"],  // 本库里相近的卡号
  "see_also": [{"id": "cm-whip-transition", "why": "为什么去看它"}],   // 别的库里的卡，id 必须在 data/refs.json 里
  "user_notes": []                 // 用户对这条提过的意见，带日期和原话；也可以写在 data/user_notes.json（卡号 → 数组）
}
```

必填：id、name_cn、name_en、aliases、kind、type、level、summary、feel、use_when、avoid_when、genres、position、duration、pitfalls、how、sources。

## 类型（type）
- 转场：剪切｜叠化与淡变｜推移与擦除｜缩放与模糊｜风格化转场
- 特效：速度与时间｜镜头动感｜光效与质感｜调色｜版式｜强调标注｜文字动效（2026-12-27 加：打字机、遮罩入场、扫光、文字镂空这类偏特效的文字做法；别的文字动效在视频风格图鉴，只在 refs.json 放引用）

## 片种（genres）
宣传广告｜产品发布片｜数字人口播｜科普竖屏

（2026-12-09 用户说现在不做之前那种简单的科普片了：挑条目、写「什么时候用」以宣传广告 / 产品发布片 / 数字人口播为主；「科普竖屏」只是一个可选标签，不专门为它写用法。）

## 情绪（mood）
稳定克制｜柔和抒情｜轻快活泼｜紧张冲击｜科技感｜复古怀旧

## 位置（position）
开头｜段内｜段落切换｜高潮｜结尾

## 配方（data/recipes.json）
卡号 → `{"in": ["a", "b"], "filter": "……[out]", "mode": "plain / split / seq", "deco": "只给预览加的图层", "export": false, "crf": 31}`。
- `in`：输入片段名，对应 `research/src/clips/<名字>.mp4`（640x360、24 帧；不进 git，怎么切的见 进度.md）。
- `filter`：ffmpeg 的 filter_complex，最后输出 `[out]`。`tools/render_previews.py` 照它渲预览，build 把它合进条目的 `how.ffmpeg.filter`，所以文档里写的命令就是跑通过的。
- `mode`：plain 直接出；split 左半原片右半效果；seq 前半原片后半效果（对比必带原片）。
- `deco`：预览专用的说明图层（比如 J 剪的音轨示意），不进条目。`export: false` 表示这段 filter 只是示意，不当做法。
- 坑：drawtext 必须给 fontfile；drawbox 里的 `t` 是线宽不是时间，会动的色块用 color 源 + overlay；concat 前裁切缩放过的要加 setsar=1；滤色混合前两路都转 format=gbrp。

## 引用（data/refs.json）
别的库里已有的条目，只留名字和去哪查：`{"id", "name_cn", "name_en", "lib", "group", "where", "url"}`。运镜库的 16 条转场式运镜、几条重合的后期手法，风格图鉴的 HyperFrames 转场 / 特效零件。不抄内容。

## build 自动加的字段
- `ways`：怎么做出来的几种路子（ffmpeg 命令 / 代码框架零件 / 剪辑软件里做 / 提示词交给视频模型），看板和命令行按它筛。
- `preview.video`、`preview.poster`、`how.ffmpeg.filter`、`how.ffmpeg.inputs`、`how.ffmpeg.tested`、`src_file`。
- `how.gl_tested`：这条的预览是用哪个 gl-transitions 着色器渲的（来自 `data/gl_recipes.json`：`{卡号: {glsl, duration}}`，渲染脚本 `tools/render_gl.py`）。条目自己写 `how.gl`（文件名列表）和 `how.gl_note`（怎么用）。
- `read_more`：讲这个手法的文章 `[{site, title, url}]`，来自 `data/articles.json`。

## 验过没、拿走这个（2026-12-28 加，build 自动合进每张卡）

源文件是 `data/tested.json`（卡号 → `take`、`tested`、`brief`、`avoid`），不写在 entries 里。它由 `jiqiren-jiqun\流程\资源库十轮_第5轮考题\改库\加栏.py` 生成（考试的数手写在同目录 `手写.json`，片子里用过的数读 `流程\数据\卡战绩.csv`）；也可以直接手改 `data/tested.json`，改完跑 `tools/build.py`。

- `tested`：验过没。每条 `{"考": 哪次考试哪道题 / 自家片子里用过, "数": 有卡对没卡几比几 / 用过几镜被点几次, "谁判": "AI" 或 "人"}`。没有记录的卡是空数组。**不把「用户没点」写成「验过」。**
- `tested_brief`：搜索结果那一行用的一句话；没有记录的卡是「没验过」。
- `take`：拿走这个。每条 `{"样": "数 / 顺序 / 整句 / 代码 / 文件 / 别这么做", "给": "代码 / 提示词 / 剪辑", "文": "…", "出自": "…"}`。**只给在「有卡对没卡」的考试里没输的卡加**；现在全库都是空的（考过的几张都没赢）。代码要写明是哪种渲染办法的（网页 / Pillow / Blender / ffmpeg）。
- `avoid`：考出来的「别用」，build 时接在 `avoid_when` 后面。
- 这个库是公开的：这几栏里不写片名、不写用户原话，只写数。
