# 新造型与动作

将技能的 scripts 目录加入 Python 搜索路径，在工作区运行。先定轮廓、关节和遮挡，再加主动作和跟随。

```python
from draw import Scene, path, oval, rect, star

s = Scene("Pendulum", width=320, height=320, frames=96, fps=30)
s.marker("loop", 0, 96)
arm = s.layer("Arm",
    path("M160 52 L160 230", stroke="#15465B", width=9),
    oval(160,230,34,34,"#16A690","#15465B",6),
    star(160,230,17,"#FFFFFF"), pivot=(160,52))
s.layer("Pin", rect(160,52,42,18,9,"#15465B"), oval(160,52,5,5,"#FEC362"))
s.track(arm, "r", [(0,-25),(48,25),(96,-25)])
s.save("pendulum.lottie")
```

- 静止时统一用画布像素，层和形状都从后向前传入。椭圆用中心和两条半径，矩形用中心、宽、高、圆角半径。填充可省略，描边用 stroke、width，alpha 为 0–100。
- path 每次一个轮廓，每段显式写绝对 M/L/Q/C/Z。圆滑节点两侧切线共线。按关节拆层，子层传 `parent=父层返回值`。可用 `s.layer("Rig",pivot=(x,y))` 同时驱动手和道具。
- track 仅覆盖指定轨道。p 是位移 [dx,dy]，s 是百分比或 [sx,sy]，o 为 0–100，r 为顺时针度数。第四参数为缓动，匀速用 "linear"。
- 稀疏关键帧表现预备、发力、过冲、回稳。重心先动，末端滞后。检查脚底接地。循环在 op 放与 ip 同姿态的边界键，末帧为 op−1。摆动只在极值缓入缓出。
- 改编模板可用 `d=templates.create("nova", "#f8a251")`、`motion.apply(d, ops)`、`project.Project(d).save("take.lottie")`。按需查看 scripts/templates.py 对应函数。
