# 给 AI 用：转场特效库

> **往后只收两种（2026-12-28 定）**：**经典**（值得借鉴的真广告、真片子）和**元素**（拆干净、换字换颜色就能和别的拼的零件）。旧的条目照用，不再大改；自家练手片的画面不再往里收。

写给 Claude（或别的 AI 助手）。本机 `C:\Users\langh\repos\transition-fx-library`，在线版见下面第 0 条。做片到「剪辑、包装」那一步时查：两个镜头之间怎么接、要不要加效果、加了怎么用代码或剪辑软件做出来。

## 怎么读
1. **读文件**：`library.json`（全部条目）；字段含义见 `data/SCHEMA.md`；来源和许可证见 `data/sources.json`；别的库里已有的转场见 `data/refs.json`。
2. **命令行**：
   - `python -I -X utf8 tools/search.py 口播 切`（关键词，空格分开都要命中）
   - `python -I -X utf8 tools/search.py --kind 转场 --genre 数字人口播 --position 段落切换`
   - `python -I -X utf8 tools/search.py --mood 科技感`、`--way "ffmpeg 命令"`、`--type 光效与质感`
   - `python -I -X utf8 tools/search.py --get tf-cross-dissolve`（取一条全文，含跑通的 ffmpeg 配方）
   - `python -I -X utf8 tools/search.py --facets`（有哪些分类）、`--refs 甩`（查别的库里的）
0. **在线版**（任何能联网的 AI 都能抓，推 main 后自动更新）：https://lixiaoshu125-lgtm.github.io/transition-fx-library/ ，说明和全部条目索引 `https://lixiaoshu125-lgtm.github.io/transition-fx-library/llms.txt`，全部条目 `https://lixiaoshu125-lgtm.github.io/transition-fx-library/library.json`，别的库的引用 `refs.json`，来源许可证 `sources.json`。
3. **MCP**（已注册到用户级，名字 transition-fx-library）：search_fx、get_fx、search_refs、list_facets，和命令行是同一套。
4. **看板**：`python -I -X utf8 tools/serve.py`，然后 `http://127.0.0.1:8785/site/index.html#卡号`。给用户挑时发这个链接让他看预览，不要只给文字描述。

## 怎么挑
1. **默认硬切**（`tf-hard-cut`）。一条片子九成以上的衔接都是硬切；只有要让观众感到「换话题了 / 时间过去了 / 这里是重点」才加别的。先问这一下切换要表达什么，再去搜。
2. 按片种、位置搜：`--genre 产品发布片 --position 段落切换`（片种：宣传广告、产品发布片、数字人口播为主；科普竖屏只是可选标签）。看 `use_when` 和 `avoid_when`，两条都要读。
3. 一条片子里花哨的转场（故障、缩放穿越、甩镜、漏光）加起来两三次以内，同一种不要连着用；并列的内容用同一种、同一个方向。
4. 口播和数字人片先看这几条：`tf-jump-cut`、`tf-cutaway`、`tf-l-cut`、`tf-j-cut`、`fx-pip`、`fx-split-screen`、`fx-zoom-callout`。
5. 素材来源杂（不同模型、实拍混 AI）想统一质感：`fx-color-grade`、`fx-film-grain`，全片统一加在最后一步。
5b. 文字怎么动：本库只有 4 张用 ffmpeg 做的（`--type 文字动效`：打字机、遮罩上滑入场、扫光、文字镂空）；其余 30 多种文字动效是视频风格图鉴里的代码零件，用 `--refs 文字` 或 `--refs 发光` 查卡号再去图鉴取。发光描边看 `fx-outline-glow`（要先有抠好的主体）和 `fx-edge-glow`（整张画面描线）；翻页看 `tf-page-curl`、`tf-book-flip`；用灰度图或形状做擦除看 `tf-luma-wipe`、`tf-shape-reveal`。
6. 要「拍出来的转场」（甩镜、遮挡、穿越）让视频模型生成：去运镜库查（条目的 `see_also` 写了卡号），那里有提示词和各模型写法。要 HyperFrames 的转场零件：去视频风格图鉴查（`how.hyperframes` 里的卡号）。

## 怎么做出来
- `how.ffmpeg.filter`（`tested: true`）是在本机 ffmpeg 9.0.2 上跑通的 filter_complex，预览片就是它渲的。里面的数字是按 640x360、每段 2.5 秒写的：换成自己的素材要改 offset（= 第一段时长 − 转场时长）、分辨率、时间点。`how.ffmpeg.note` 写了哪些数字要改。
- xfade 两段输入的分辨率、帧率、像素比例要一致，不一致先 `scale`、`fps`、`setsar=1`。xfade 自带转场都是匀速的，要缓动看 `xfade-easing`（本机没试过）。
- `how.gl` 的名字核过 gl-transitions 仓库里有；有 `how.gl_tested` 的 12 条是本机 Chrome 里渲过的，其余没渲过。翻页用的 InvertedPageCurl 是 BSD 3 Clause，分发时要留文件头的版权声明（见 `data/sources.json`）。`how.remotion` 的名字来自 Remotion 源码目录，本机没跑过；公司用 Remotion 前先看许可证门槛（`data/sources.json`）。
- `how.editor`（剪映 / PR 里在哪）大多是凭经验写的，标了「未核实」的没有对着软件或官方页核过。2026-12-27 对着官方帮助页核过一轮：句子后面写了「剪映官网功能页……2026-12-27 查」或「CapCut 官方页……」的是官方页上有的（蒙版、曲线变速、智能抠像描边、智能剪口播、CapCut 的转场分类和画布模糊等）；CapCut 是国际版，和剪映中国版的叫法不一定一样。PR 的位置一条都没核到（Adobe 帮助页对抓取返回 403）。摘录在 `research/editor_check/`，还剩多少条跑 `python -I -X utf8 tools/count_unverified.py`。
- `how.prompt` 的提示词都**没有在视频模型上试过**。
- 转场和特效大多数应该在后期用代码或剪辑软件做，不要交给视频模型。
- 声音：`sound` 字段写了配什么声音，具体素材到声音库 `C:\Users\langh\repos\sound-library` 找。带声音的做法（J 剪、L 剪、猛切）本机没验过声音。

## 规矩
- 「什么时候用 / 别用 / 翻车点」是按通行剪辑经验写的，没有经过用户逐条认可，也没在用户的片子里验证过。和用户的意见（`user_notes`）冲突时以用户的为准。
- 预览素材是 Blender 开放电影（CC BY 3.0）的片段，只用来看效果怎么动，不是成片样子。预览无声。
- 生成任何视频之前（包括小样）先说哪几段、怎么做、多少钱，等用户明确同意。这个库的预览全是本机 ffmpeg 渲的，没花钱。

## 卡号不能换（2026-12-13 用户定）
别的库（组合效果库、以后的分镜模板库）和做过的片子都按卡号引用这里的卡，卡号一换，那边就全断了。
- **卡号只增不改**：改名、改内容、重新分类、改数据结构，都不动已有卡号。
- **合并重复**：留下的那张用原卡号；被并掉的旧卡号要还能查到，并指向留下的那张。
- **不要了的卡**：在条目上标停用（写原因和替代卡号），不从数据里删；看板可以不显示，但按卡号还要查得到。
- **大调整前后对一遍**：动手前存一份全部卡号清单，改完逐个查，旧卡号全都还查得到才算改完。
- 用户原话：「把分镜资源库的卡号对应上原本的资源库……原本的资源库在进行大规模的调整的时候，不要把卡号全部都换了。」

## 加条目 / 改条目
见 README.md「继续加条目」。改完跑 `python -I -X utf8 tools/build.py`，看到「问题 0 条」再提交。

## 用剪映 / CapCut 自带特效转场前
CapCut（国际版）素材协议写明自带特效、滤镜、贴纸多为非商用或只许有限商用，音乐库仅限个人非商用；给客户做的片子以每个素材自带的标记为准，优先用本库里能用 ffmpeg / 代码做的办法。剪映中国版的协议没查到。详见 `data/sources.json` 的「不收」。

## 验过没（2026-12-28 加）
- 搜索结果每一行末尾带「验过没」：这张卡有没有进过「有卡对没卡」的考试、几比几、谁判的；或者自家片子里用过几镜、有没有因它被点过问题。绝大多数卡是「没验过」，意思是照着做出来好不好没人量过，不是说它不好。
- 「考过，输 / 没赢」的卡看它的「别用」（在 `avoid_when` 的末尾）：那是考出来的翻车情况。
- `take`（拿走这个）只给考试里没输的卡加，现在全库都是空的。别因为卡上有数就当它验过。
- 查出来的卡只交一两张最对口的；不对口就不交。全摆出来考过，会拖后腿。
