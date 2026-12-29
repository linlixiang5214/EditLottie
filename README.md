# GenerateAni

本地制作、修改和检查 Lottie 动画。**先用浏览器打开 [四个离线示例](examples/preview.html)**，在顶部切换太空猫、纸飞机、彗星和音频柱。可以按动作播放、拖动时间轴、切换背景或用方向键逐帧检查。示例在断网时也能播放。

## 选一种入口即可

| 入口 | 适用情况 | 准备 |
| --- | --- | --- |
| Codex Skill | 省上下文的日常创作和修改 | 从解压目录运行 `python3 install.py` |
| 本地命令 | 无需安装，批量生成和回归 | Python 3.9 或更新版本 |
| stdio MCP | 让支持 MCP 的客户端访问指定素材目录 | 按下文注册三个工具 |

这三个入口共用本地脚本，Python 仅用标准库。无需 API Key、npm、pip 或联网服务。AI 客户端自身的计费、数据传输和授权规则仍适用。导入 SVG、原生抽帧和接缝检查需要另装 [Glaxnimate](https://glaxnimate.org/)。脚本会查找 PATH 和常见安装路径，也可将环境变量 `GLAXNIMATE_BIN` 指向可执行文件。

### 使用 Skill

在解压出的 GenerateAni 目录打开终端。运行 `python3 install.py` 会在 `~/.agents/skills/glaxnimate` 建立链接，保留原目录。需要挪动或删除原目录时可先选择 `python3 install.py --copy` 独立安装。已有同名技能时脚本会停止。Windows 可用 `py -3 install.py --copy`。如果没有立即显示技能，重启 Codex。参见 [Codex Skills](https://developers.openai.com/codex/skills/)。

也可以直接指定 [glaxnimate/SKILL.md](glaxnimate/SKILL.md) 的完整路径，让 Codex 按文件执行。示例提示词如下。

> 用 $glaxnimate 把这个 .lottie 角色的尾巴在待机时轻轻摆两次。保留原有招手和所有动作标记，检查循环接缝，输出新版资源和离线 HTML 预览。

> 用 $glaxnimate 给分组 SVG 加一段 3 秒循环。纸飞机轻微浮动，尾迹延迟跟随，星点呼吸。输出透明 Lottie 和一张关键帧拼图。

### 本地命令

在本目录执行。所有输出都用新文件名，重复执行请换名。路径包含空格时用引号括住。

```sh
python3 glaxnimate/scripts/ani.py doctor
python3 glaxnimate/scripts/ani.py info examples/nova.lottie --layer Tail

python3 glaxnimate/scripts/ani.py edit examples/nova.lottie \
  --ops '[{"layer":"Tail","on":"float","move":"sway","amp":5,"cycles":2}]' \
  -o work/take.lottie --preview work/take.html --check

python3 glaxnimate/scripts/ani.py new orbit --accent '#FF794C' \
  -o work/orbit.json --preview work/orbit.html --check
```

已知目标层时直接用 `info 原件 --layer Tail`。同时查多层可重复参数，如 `--layer Tail --layer 14`，最多 32 层，共享尺寸和标记，详情按请求顺序列在 `details`。不确定名称时先用 `info 原件` 查索引，按 `nextOffset` 传 `--offset` 翻页。多动画包用 `--id` 指定动画。

`new`、`svg` 和 `edit` 可加 `--check`，写出后回读验证，结果在 `check` 字段。编辑会同时对照原件，相当于单独执行 `check 新件 --against 原件`。已有文件仍可单独检查。

安装 Glaxnimate 后可以直接把有名称的 SVG 部件转为可编辑动画。查看 [纸飞机原稿](examples/launch.svg) 和 [4 条动作指令](examples/launch.ops.json)。

```sh
python3 glaxnimate/scripts/ani.py svg examples/launch.svg \
  --plan examples/launch.ops.json -o work/launch.lottie --preview work/launch.html --check
python3 glaxnimate/scripts/ani.py sheet work/take.lottie --on float -o work/poses.png
python3 glaxnimate/scripts/ani.py seam work/take.lottie --on wave --into float
```

`sheet` 默认输出 8 帧，返回从左到右、从上到下对应的帧号和空白帧列表。传 `--frames 12` 可导出单张原尺寸 PNG。`seam` 比较切换点及前后两步的像素变化，提示需要复看的跳变。仍需看实际节奏、遮挡和动作接触点。

### 可选 MCP

从本目录在 macOS 或 Linux 终端运行以下命令，可把 Codex 的工具访问范围设到专门的 work 目录。创建后将待处理的素材复制到 work。其他客户端使用同样的 Python 命令与参数，选择 stdio。参见 [Codex MCP](https://developers.openai.com/codex/mcp/)。

```sh
mkdir -p work
codex mcp add generateani -- python3 "$PWD/glaxnimate/scripts/server.py" --root "$PWD/work"
```

| 工具 | 参数示例 |
| --- | --- |
| `ani_build` | `{"template":"nova","out":"cat.lottie","preview":"cat.html"}` |
| `ani_info` | `{"source":"cat.lottie","layer":["Tail",14]}` |
| `ani_build` | `{"source":"cat.lottie","ops":[{"layer":"Tail","move":"sway","on":"float","amp":5}],"out":"v2.lottie","check":true}` |
| `ani_review` | `{"source":"v2.lottie","mode":"check","against":"cat.lottie"}` |

工具只接受相对工作目录的文件路径，不开放命令执行。review 支持 check、preview、sheet、seam。MCP 返回简短 JSON 和产物路径，不把图片编码或动画正文传回模型。SVG 导入、Glaxnimate 往返和自由编程用命令行。选择专用的本地目录，只处理可信输入。

## 节省上下文与保证质量

- 复用已知的图层信息，只查缺少的部分。操作数组在本地展开为稀疏关键帧。避免整份动画、base64、逐帧截图或大段调试输出进入对话。样例 nova 的动画 JSON 约 61 KB，首轮索引约 408 字节。字节差异不等于实际 token 或费用变化。
- [局部编辑](glaxnimate/references/edit.md) 说明预设、自定义曲线、转轴和改色。[导入与往返](glaxnimate/references/io.md) 说明 SVG 分层、标记恢复和验收。[原创绘制](glaxnimate/references/draw.md) 提供可运行的分层绘制例子。改动作优先保留原造型，已有动作用独立父层叠加。
- `check` 检查基础结构、关键帧时间、父子引用和标记范围。`--against` 再比对画布、帧率、时间轴与标记。原件和新件同为 dotLottie 时还比对其他条目的内容。Glaxnimate 另存 JSON 可能丢标记，使用 `restore` 可从原件恢复。不会自动复原被导出器改写的路径。
- 支持 Lottie JSON 和常用 dotLottie 的 `animations/`、`a/` 目录。多动画包用 `--id` 选择。输入和解包限制 64 MiB。局部动作面向顶层 2D 图层，改色仅处理静态纯色。导出单独 JSON 不会携带归档中的其他资源。
- 离线预览基于 lottie-web light 5.13.0，面向自包含矢量动画。外部素材、表达式、特殊效果和状态机需另行核实。目标平台为 iOS、Android 或 Web 时，以目标播放器验收。运行 `python3 -B -m unittest discover -s tests` 可复测，未装 Glaxnimate 会跳过原生项。
- 分享时发送整个压缩包即可。保留 [lottie-web MIT 许可](glaxnimate/assets/lottie-web-LICENSE.md)。

可选的离线 token 测试使用 Node.js 和本机 VS Code Copilot 随附的分词器，运行 `node tests/token_budget.cjs`。默认查找 macOS 标准安装位置，其他位置可将包含 `tikTokenizerWorker.js` 和 `o200k_base.tiktoken` 的可信本地 dist 目录作为参数。它检查主说明、编辑指南和样例回执的文本预算及多层查询收益，不估算账单。技能和 Python 测试无需安装这些工具。
# EditLottie
