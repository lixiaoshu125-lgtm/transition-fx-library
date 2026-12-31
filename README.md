# 转场特效库

给 AI 做片（剪辑、包装那一步）时查，也给人看着学剪辑。每条不只是名字，而是：长什么样（几秒预览）、什么时候用、什么时候别用、新手翻车点、怎么做出来（ffmpeg 命令 / gl-transitions / Remotion / HyperFrames / 剪映和 PR 里在哪 / 提示词）、出处和许可证。

现在 86 条：转场 48（2026-12-31 把重复的「窗格切换」并进「百叶窗划像」）、特效 38（12-09 两批 74 条，12-14 收 video-shotcraft 3 条，12-27 补发光描边、文字动效、亮度划像和形状镂空、翻页四类 10 条），按宣传广告片、产品发布片、数字人口播最常用的挑（2026-12-09 用户说不做之前那种简单科普片了，「科普竖屏」只留作可选标签）。另有 127 条指向别的库的引用（运镜库的转场式运镜、风格图鉴的 HyperFrames 转场零件、文字动效零件、发光描边零件），不重复抄。

GitHub 公开仓库 + 在线版（见下面「在线版」）。做到哪、哪些没核实，看 `进度.md`。

## 看
```
python -I -X utf8 tools/serve.py
```
浏览器开 http://127.0.0.1:8785/site/index.html 。左边按类型、片种、用在片子哪、情绪、怎么做筛；点卡片看全文和可复制的命令。

## 给 AI 查
看 `给AI用.md`。命令行：`python -I -X utf8 tools/search.py 口播 切`、`--get 卡号`、`--facets`。

## 目录
| 路径 | 是什么 |
|---|---|
| `data/entries/*.json` | 条目（手写）。`a-transitions.json` 转场，`b-effects.json` 特效，`c-` `d-` 第二批，`e-shotcraft.json`，`f-pack4.json` 12-27 补的四类 |
| `data/recipes.json` | 每条在本机跑通的 ffmpeg filter，预览照它渲，build 合进条目 |
| `data/refs.json` | 别的库里已有的条目，只留名字和去哪查 |
| `data/sources.json` | 来源、许可证、不收的来源和原因、预览素材的署名 |
| `data/SCHEMA.md` | 字段说明和可选值 |
| `tools/build.py` | 合库并检查 → `library.json`、`site/library.js`、`data/build-problems.txt` |
| `tools/render_previews.py` | 照配方渲预览 → `site/media/<卡号>.mp4`、`.jpg` |
| `tools/search.py`、`tools/serve.py` | 命令行检索、本地看板（端口 8785） |
| `tools/count_unverified.py` | 数剪映 / PR 位置还标着「未核实」的条目数（`--list` 列出是哪些） |
| `research/editor_check/` | 剪映 / CapCut 官方帮助页的摘录（哪天查的、哪页、原话） |
| `site/` | 看板页面和预览片 |
| `research/show/` | 给用户看的看板截图、录屏、一览视频 |
| `research/src/`、`research/check/` | 预览素材原片和检查用的抽帧图，不进 git |

## 继续加条目
1. 在 `data/entries/` 里加一条（格式见 `data/SCHEMA.md`）。卡号：转场 `tf-`，特效 `fx-`。
2. 能用 ffmpeg 做的：在 `data/recipes.json` 加配方，跑 `python -I -X utf8 tools/render_previews.py 卡号`（素材片段要在 `research/src/clips/`，没有就照 `进度.md` 里写的重新切）。渲完自己抽帧看一眼效果对不对。
3. 别的库里已经有的，不写条目，在 `data/refs.json` 加一行引用。
4. 来源许可证不清楚的不收，原因记进 `data/sources.json` 的「不收」。
5. `python -I -X utf8 tools/build.py`，「问题 0 条」后提交。

## 在线版
https://lixiaoshu125-lgtm.github.io/transition-fx-library/ （GitHub 公开仓库 https://github.com/lixiaoshu125-lgtm/transition-fx-library ，推 main 后 `.github/workflows/pages.yml` 把 `site/` 发布上去）。AI 直接抓 `llms.txt` / `library.json`。

## 另外几样
- gl-transitions 的预览：`tools/gl/*.glsl`（原样下载的着色器，文件头留着作者和许可证）+ `data/gl_recipes.json`，用 `python -X utf8 tools/render_gl.py` 在本机 Chrome 里逐帧渲（要装 playwright）。
- 手法的讲解文章链接在 `data/articles.json`，build 时挂到条目的 `read_more`。
- MCP 插件 `mcp/server.py`（search_fx、get_fx、search_refs、list_facets），已注册到 Claude 用户级（2026-12-27 用 `claude mcp list` 核过在列表里）。

## 许可
- 预览片里的画面来自 Tears of Steel 和 Big Buck Bunny，(CC) Blender Foundation，CC BY 3.0。
- 各来源的许可证见 `data/sources.json`。
