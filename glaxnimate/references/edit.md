# 动作与改色

`--ops` 或 `--plan 文件.json` 接受 1–64 条操作，依次执行。重试从原件或已确认版本开始，避免重复叠加。

```json
[
  {"layer":14,"move":"wave","on":[105,170],"pivot":[405,284],"amp":10},
  {"layer":[10,11],"move":"float","amp":2},
  {"layer":["Nova","Tail"],"color":"#ffb64f","to":"#F7984D"}
]
```

- `layer` 用顶层 ind、唯一层名或数组。动作只适用于同父级的 2D 层，脚本新增共享父层，保留原关键帧。嵌套合成另处理。
- 旋转和缩放的 `pivot` 用父级坐标。单层默认取静态位置 p，若为原点或平移量，显式指定关节。
- `on` 用唯一动作名或 [起始帧,结束帧)，结束时恢复原姿势。省略覆盖全片。标记摘要为 [名称,起始帧,时长]。循环次数 `cycles` 为 1–64。缓动 `ease` 可选 smooth、soft、in、out、linear。
- `amp` 单位按动作确定。float、bounce、drift 用像素，正值分别先上浮、起跳、右移。sway、wave、nod、spin 用度，正值顺时针，spin 须整圈。breathe、blink 纵向缩放，pulse、pop 整体缩放，按百分比增减，闭眼可用 -92。
- 自定义 `{"layer":9,"move":"custom","axis":"r","keys":[[0,0],[0.4,15],[1,0]]}`。轴用 x/y/r/s/sx/sy，进度递增，首尾零偏移，amp 默认乘数 1。
- 改色可跨父级，省略 layer 作用于所有顶层形状层。仅精确匹配静态纯色填充和描边，保留透明度。
