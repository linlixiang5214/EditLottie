---
name: glaxnimate
description: 制作、局部修改和检查 Glaxnimate 可编辑的 Lottie JSON 或 .lottie 动画，含角色动作、UI 动效、配色、抽帧、循环衔接和标记修复。
---

在技能目录用 `python3 scripts/ani.py`，文件用绝对路径和新输出名。或用 GenerateAni MCP（相对工作目录）。复用已有摘要，只回传必要信息，避免动画正文、HTML 和长日志。

- 已知层直接 `info 原件 --layer Tail`，可重复 `--layer`。未知先 `info 原件`。多动画包加 `--id`。
- 合并操作，执行 `edit 原件 -o 新件.lottie --ops '[{"layer":"Tail","on":"float","move":"sway","amp":5,"cycles":2}]' --preview 预览.html --check`。核对转轴，按需查[动作与改色](references/edit.md)。
- 新作 `new nova|signal|orbit`（太空猫、音频柱、彗星）同用 `-o --preview --check`。按需查[原创绘制](references/draw.md)、[SVG、标记恢复与验收](references/io.md)。
- `--check` 回读验证，编辑时对照原件。用 `sheet 新件 -o 拼图.png` 看姿势、接触和遮挡，循环用 `seam 新件 --on 动作`。缺 Glaxnimate 时在浏览器检查预览。按需实测目标播放器，交付资源和独立预览，预览不入包。
