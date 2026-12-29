# SVG 导入与 Glaxnimate 往返

## 分层 SVG

仅用可信静态 SVG。把独立部件放在根级 `<g id="Wing">`，用唯一英文名。文字转轮廓，展开符号、样式、遮罩和外部引用，使用基本图形、路径、内联填充和描边。

```sh
python3 scripts/ani.py svg art.svg -o base.json --fps 30 --frames 120 --check
python3 scripts/ani.py info base.json
```

需 Glaxnimate，输出带 loop 标记。核对层名、顺序和关节。可加 `--plan moves.json --preview view.html`，旋转或缩放显式给 pivot。抽帧检查渐变和复杂变换。

## 恢复标记

```sh
python3 scripts/ani.py convert original.lottie -o open.json
# 在 Glaxnimate 中编辑，另存为 edited.json
python3 scripts/ani.py restore original.lottie edited.json -o fixed.lottie
python3 scripts/ani.py check fixed.lottie --against original.lottie
```

restore 要求画布和时间轴一致，从原件恢复全部标记并保留其他归档条目。改变剪辑点后须重新确认标记。导出器可能改写路径、图层编号和曲线，需对照渲染。

## 验收

`doctor` 查环境。`sheet 新件 -o 拼图.png` 可选 `--on 动作` 或 `--frames 0,12,36`。`seam 新件 --on 动作 --into 目标动作` 比较切换前、切换时和切换后相邻帧的全画布像素差异。留意 reviewJump、blankPair 和小范围跳变。无原生渲染时用 `preview 新件 -o 预览.html` 检查。目标播放器可能与预览不同。
