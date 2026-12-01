# 园区自主巡检无人系统 —— 完整 Demo 使用说明

> 这是本课程「完整系统」的参考实现：**一条命令**拉起 仿真 + Nav2 + 感知 + 决策 + 上报记录 + RViz，
> 在 RViz 里定一次初始位姿即可开始自主巡检，并可一键导出量化指标。
>
> 对应教学大纲：第一阶段第 12 次课（系统集成与决策）、第二阶段第 13–15 次课（整合 / 增强 / 评估）。

---

## 1. 系统组成

```
相机 ──> perception 节点 ──> /detections ──┐
                                          │
                                    park_patrol 节点（决策：有限状态机）
                                      PATROL → REACT → RETURN → DONE
                                          │                    │
                                    Nav2 (BasicNavigator)      └──> /report ──> park_patrol_report
                                          │                                        （落 CSV）
                                    机器人运动
```

| 文件 | 作用 |
|---|---|
| `launch/park_patrol.launch.py` | **一键启动**（demo 入口） |
| `course_ugv/park_patrol.py` | 决策节点：巡逻状态机 + 检测反应 + 上报 + 返航 |
| `course_ugv/report_logger.py` | 上报记录节点：订阅 `/report`，追加写入 CSV |
| `course_ugv/perception.py` | 感知节点：YOLOv8 检测（原有） |
| `config/park_patrol.yaml` | **任务配置**：航点、圈数、反应类别、超时 |
| `worlds/park_world.sdf` | 园区场景：十字走廊 + 四栋建筑 + 障碍 + 彩色目标物 |
| `tools/eval_park_patrol.py` | 评估脚本：到达率 / 时延 / 上报统计 → Markdown |
| `tools/fake_detection.py` | 检测注入器：无真实目标时验证「决策→上报」链路 |

---

## 2. 前置

- 已完成环境搭建，`colcon build --symlink-install` 通过；
- 已装 `ultralytics`（感知用；未装则感知节点降级为空检测，系统仍可跑通决策链路）。

```bash
cd ~/ai-unmanned-systems-course
colcon build --symlink-install
source install/setup.bash
export TURTLEBOT3_MODEL=waffle_pi
```

---

## 3. 一键启动

```bash
# 推荐先跑官方场景，验证系统是否跑通（开箱即跑）
ros2 launch course_ugv park_patrol.launch.py
```

**预期输出**（终端会依次出现）
```
[perception]: YOLOv8 loaded: yolov8n.pt
[park_patrol]: 任务配置：4 个航点 × 2 圈；反应类别=['person']；上报话题=/report；返航=True
[park_patrol]: 等待 Nav2 激活（请在 RViz 中先用 2D Pose Estimate 定初始位姿）...
[park_patrol_report]: 上报记录已就绪：订阅 /report，写入 /home/<你>/park_patrol_reports.csv
```
同时弹出 Gazebo 与 RViz 两个窗口。

### 3.1 切换到园区场景

```bash
ros2 launch course_ugv park_patrol.launch.py world:=park
```

> ⚠️ 园区场景走的是「`gz sim` 加载 `park_world.sdf` + spawn TurtleBot3」这条路，
> 与官方 `turtlebot3_world.launch.py` 的加载方式不同，**首次使用需在实验室机器上验证**（见第 10 节）。
> 若加载失败，先用默认官方场景把系统跑通，再调园区场景。

---

## 4. 定初始位姿（关键，不做这一步机器人不会动）

在 RViz 顶部工具栏点 **2D Pose Estimate**：
1. 在地图上机器人**真实所在位置**点一下；
2. 按住并拖动，画出机器人朝向（绿色箭头）。

Nav2 激活后，`park_patrol` 会自动开始巡逻。

---

## 5. 观察巡逻与上报

终端应循环出现：
```
[park_patrol]: [PATROL] 第 1/2 圈 · 前往航点 1/4 (0.0, 6.0, 0.00)
[park_patrol]: [PATROL] 第 1/2 圈 · 前往航点 2/4 (6.0, 0.0, -1.57)
...
[park_patrol]: [RETURN] 巡逻结束，返回起始航点
[park_patrol]: [DONE] 任务完成：巡逻 2 圈，上报 0 次，跳过航点 0 个
```

---

## 6. 触发一次「检测 → 反应 → 上报」

有两种方式，任选其一。

### 方式 A：注入伪造检测（最稳，推荐先做）

另开终端：
```bash
python3 tools/fake_detection.py --class-id person --period 8.0
```
**预期现象** —— `park_patrol` 终端：
```
[park_patrol]: 检测到目标: ['person']
[park_patrol]: [REACT] 暂停 3.0s 并上报
[park_patrol]: [REPORT] {"stamp": 1759..., "classes": ["person"], "scores": [0.87],
                          "robot_x": 3.21, "robot_y": 1.04, "robot_yaw": -0.78,
                          "loop": 0, "waypoint_index": 1}
```
`park_patrol_report` 终端：
```
[park_patrol_report]: #1 上报已记录：类别=['person'] 位置=(3.21, 1.04) -> /home/<你>/park_patrol_reports.csv
```

### 方式 B：真实 YOLOv8 检测

在机器人视野里放 COCO 常见物体（人形、椅子、瓶子等）。TurtleBot3 Waffle Pi 的相机朝前，把物体放在车头正前方 0.5–2 m 处最容易看到：
```bash
rqt_image_view /detections_image      # 看到绿色检测框即说明感知正常
```
若用了**园区场景**，还可以利用 `park_world.sdf` 里的彩色目标物（红/黄/蓝/绿方块），配合颜色分割做检测（见第 9 次课）。

---

## 7. 查看与统计上报

```bash
# 实时看上报表
ros2 topic echo /report

# 查看落盘文件
cat ~/park_patrol_reports.csv
```
CSV 列：`stamp, classes, scores, robot_x, robot_y, robot_yaw, loop, waypoint_index`

---

## 8. 一键评估（导出量化指标）

**前提**：Nav2 已激活、初始位姿已定好，且**不要**同时运行 `park_patrol` 决策节点（两者会争抢 Nav2 目标）。

```bash
# 停掉决策节点（在 launch 的终端按 Ctrl+C 后，只重启仿真与 Nav2；或直接用 --nav 0 只看上报）
python3 tools/eval_park_patrol.py --rounds 3 --out park_eval.md

# 只想统计上报（不跑导航）
python3 tools/eval_park_patrol.py --nav 0 --reports ~/park_patrol_reports.csv
```

**输出示例**（同时写入 `park_eval.md`）
```
## 导航指标

| 指标 | 数值 |
|---|---|
| 到达率 | 91.7%（11/12） |
| 单点平均时延 | 18.42 s |
| P95 时延 | 27.10 s |
| 最长时延 | 31.55 s |
```
这份表格可直接粘进技术报告的「实验结果」一节。

---

## 9. 自定义任务（不改代码）

编辑 `config/park_patrol.yaml`：

```yaml
/park_patrol:
  ros__parameters:
    waypoints: [0.0, 6.0, 0.0,  6.0, 0.0, -1.5708,
                0.0, -6.0, 3.1416,  -6.0, 0.0, 1.5708]   # x, y, yaw 循环
    loops: 2                    # 0 = 无限循环
    react_seconds: 3.0          # 检测后的反应时长
    target_classes: ['person']  # 只对这些类别反应；[] = 全部类别
    return_home: true           # 巡逻结束返回首个航点
    waypoint_timeout: 90.0      # 单点超时（秒），超时跳过，避免卡死
```
改完重新 `ros2 launch` 即可生效（参数无需重新 colcon build）。

---

## 10. 园区场景验证（首次必做）

在实验室机器上确认 `park_world.sdf` 能被加载：

```bash
gz sim "$(ros2 pkg prefix course_ugv)/share/course_ugv/worlds/park_world.sdf" -r -s
# 另开终端
gz topic -l        # 成功信号：出现 /world/park_world/... 且终端无 ERROR
```

确认 spawn 机器人成功（用 `world:=park` 启动后）：
```bash
ros2 topic list                                  # 应含 /cmd_vel /odom /scan /camera/image_raw /tf
ros2 run tf2_tools view_frames                   # TF 树应连通 map→odom→base_link
```
若失败，把真实输出回填到 `docs/labs/verify_world.md` 的表格，并按第 10.1 节排查。

### 10.1 常见问题

| 现象 | 排查 |
|---|---|
| Gazebo 里没有机器人 | spawn 用的是 `-topic robot_description`，确认 `robot_state_publisher` 已启动并发布了该话题：`ros2 topic echo /robot_description --once` |
| 有机器人但不动 / Nav2 报无里程计 | 检查 `/odom`、`/scan` 是否存在；园区场景依赖 gz↔ROS 桥接，确认 `ros_gz_bridge` 相关话题已通 |
| 一直停在「等待 Nav2 激活」 | 未在 RViz 做 2D Pose Estimate；或 Nav2 未 Active（RViz 左下角 `Startup`） |
| 检测到目标但不切 REACT | 类别不在 `target_classes` 白名单；或 `/detections` 无数据（`ros2 topic hz /detections`） |
| 航点反复超时被跳过 | 航点在墙里/建筑里；用 RViz 量取新坐标改 `config/park_patrol.yaml` |
| `park_patrol` 报 `No module named nav2_simple_commander` | 未装 `ros-humble-nav2-simple-commander` |

---

## 11. 与课程的关系

| 次课 | 用到的部分 |
|---|---|
| 5–8 | 用本 demo 的仿真与 Nav2 跑建图、定位、导航与调参 |
| 9–11 | 感知节点替换为自己实现的检测/跟踪；用彩色目标物做颜色检测 |
| 12 | 读懂 `park_patrol.py` 的 FSM，完成 `/report` 上报与类别过滤 |
| 13 | 把 FSM 改写为行为树；在 `config/park_patrol.yaml` 上做任务编排 |
| 14 | 在 demo 上叠加拓展模块（多机 / VLM / 无人机） |
| 15 | 用 `tools/eval_park_patrol.py` 跑对照实验，产出指标表 |
