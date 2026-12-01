# Lab 12 — 系统集成与决策：FSM 巡逻（第 12 次课）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：系统架构复述（感知—决策—规划/控制）；ROS 2 解耦的工程收益（故障隔离、可替换、并行开发）；有限状态机的设计方法。
- **教师演示**：一键启动整套系统，现场在机器人视野里放目标，演示 `[PATROL]` 与 `[REACT]` 的状态切换。
- **课堂任务**：跑通完整管线；航点外置；在 `REACT` 分支实现 `/report` 上报；加类别过滤。
- **项目挂载**：骨架此时已具备全部零件，第一阶段结束。

## 目标

把前 11 次课的模块**组合成完整 AI 系统**：感知 → 决策 → 规划/控制，体现"AI 系统设计"。

## 架构

```
相机 --> perception 节点 --> /detections
                              |
                       patrol_system 节点（决策：有限状态机 PATROL/REACT）
                              |                        |
                       Nav2 (BasicNavigator)       /report 上报
                              |
                            机器人运动
```
- 感知层：Lab 10 的 YOLOv8 检测
- 决策层：`patrol_system.py` 有限状态机（PATROL / REACT）
- 规划控制层：Nav2（复用 Lab 07）

## 前置

- 已完成 Lab 07（会定初始位姿 + 下发目标）与 Lab 10（检测可用）。
- **参考实现**：`docs/labs/lab_park_patrol.md` 的 `park_patrol` 完整 demo——它是本课所有任务的"标准答案"，先看再写。

> **实测备注（待回填）**：本系统集成依赖 `sim.launch.py` 提供的机器人话题；其真实话题清单与自定义 world 的验证见 `docs/labs/verify_world.md`。
> ⚠️ 文中「预期输出」为代表性文本，非本机实跑，请以实验室机器实测为准。

---

### 步骤 1（必做）：一键启动整套系统

```bash
$ ros2 launch course_ugv patrol_system.launch.py
```
**预期输出**（终端）
```
[INFO] [perception]: YOLOv8 loaded: yolov8n.pt
[INFO] [patrol_system]: 等待 Nav2 激活...
[INFO] [patrol_system]: 巡逻系统启动
[INFO] [patrol_system]: [PATROL] 前往航点 1/4
```

### 步骤 2：在 RViz 定初始位姿

和 Lab 07 一样：点 **2D Pose Estimate**，在地图点机器人位置并拖出朝向。
**之后**状态机才会真正开始巡逻（Nav2 激活后 `isTaskComplete` 才推进）。

### 步骤 3（必做）：观察巡逻与反应

机器人按 `patrol_system.py` 里 `WAYPOINTS` 依次移动。终端：
```
[INFO] [patrol_system]: [PATROL] 前往航点 1/4
[INFO] [patrol_system]: [PATROL] 前往航点 2/4
...
```
在机器人视野里放 COCO 物体（如人形），当相机检测到目标时：
```
[INFO] [patrol_system]: 检测到目标: ['person']
[INFO] [patrol_system]: [REACT] 暂停 3.0s 并上报
[INFO] [patrol_system]: [PATROL] 前往航点 3/4
```

### 任务 A（必做）：航点外置

把 `patrol_system.py` 顶部硬编码的 `WAYPOINTS` 改为从 ROS 参数读取（`declare_parameter` + `get_parameter`），并仿照骨架配置 `config/park_patrol.yaml` 的写法，把航点写进一个 YAML，通过 launch 加载。
验收：**改航点只需改 YAML，不改代码、不重编译**。

### 任务 B（必做）：REACT 不只暂停——实现 /report 上报

在 `patrol_system.py` 的 `REACT` 分支里，向新话题 `/report` 发布一条上报消息（含类别 + 坐标 + 时间戳）：

```python
from std_msgs.msg import String
self.report_pub = self.nav.create_publisher(String, '/report', 10)
# REACT 中：
m = String()
m.data = f'detected {names} @ ({self.robot_x:.2f}, {self.robot_y:.2f}) t={time.time():.1f}'
self.report_pub.publish(m)
```
验证：
```bash
$ ros2 topic echo /report
```

### 任务 C（必做）：条件反应

只对指定类别反应，其他类别忽略（在 `_on_detect` 里加类别过滤；类别清单同样做成参数，参照 `park_patrol.yaml` 的 `target_classes` 写法）。

### 任务 D（选做）：对照参考实现

运行 `park_patrol.launch.py`（完整 demo，含上报落盘与指标脚本），与自己的 `patrol_system` 实现逐项对比：航点配置、上报格式、超时保护、返航策略。把差异写成 3 条"我学到的设计点"。

---

## ✅ 检查点（当次课内提交）

1. 系统运行录屏（含 `[PATROL]`/`[REACT]` 状态切换日志）。
2. 改造后的 `patrol_system.py` + 航点 YAML + `/report` 输出截图。
3. 架构框图（标出每个话题与节点）。
4. 讨论：为何用 ROS 2 节点解耦各层？（故障隔离、可替换、团队协作）

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–3 + 任务 A/B/C，检查点 1–4 提交。
- **选做（进阶线）**：任务 D 对照参考实现；给状态机加 `RETURN`（返航）与超时跳过（参照 `park_patrol.py` 的 FSM）；把系统在园区场景 `world:=park` 下跑一遍。

## 🛠 常见问题

- **一直 `[PATROL] 前往航点 1/4` 不动** → 没在 RViz 做 2D Pose Estimate；或 Nav2 未 Active。
- **检测到目标但不切 REACT** → 确认 `/detections` 有内容（`ros2 topic echo /detections`）；YOLOv8 未加载看终端报错。
- **机器人撞墙** → 航点坐标越界/在墙里；重测坐标（参照 Lab 07 步骤 6 的换算方法）。
- **`/report` 没消息** → 确认在 REACT 分支里真的 `publish` 了且话题名一致。
