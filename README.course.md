# 人工智能系统设计 —— 无人系统（实践课）

面向大三本科生的《人工智能系统设计——无人系统》一学期实践课仓库骨架。
主线平台：**ROS 2 + Gazebo 仿真差速无人车（TurtleBot3 Waffle Pi）**，16 次课从"会动"进阶到"感知→规划→控制"集成的完整 AI 系统。
无人机（PX4 SITL）作为第 14 次课拓展工作坊的可选方向之一（见 `project/大作业题目.md`）。

> **教学安排见 [`docs/教学大纲_16次课.md`](docs/教学大纲_16次课.md)** —— 课程共 **16 次课 × 4 课时 = 64 课时**：第一阶段（第 1–12 次课）为**模块复现**，每次课由教师演示、学生当次复现一个模块；第二阶段（第 13–16 次课）为**系统整合**，围绕"园区自主巡检无人系统"母题完成组装、增强、评估与答辩（里程碑 M1–M4）。下方"学期主线"为 16 次课实验索引。

---

## 仓库结构

```
ai-unmanned-systems-course/
├── README.md                 # 本文件：课程概览与快速开始
├── Dockerfile                # 一键 ROS 2 环境（可选）
├── .gitignore
├── LICENSE                   # MIT
├── docs/                     # 实验手册（按次课编号，授课用）
│   ├── setup.md              # 环境安装（Ubuntu / Docker / VM）
│   └── labs/
│       ├── lab01_env.md            # 第1次课 · 环境搭建与验证
│       ├── lab02_ros2.md           # 第2次课 · ROS 2 通信基础（话题/服务/动作）
│       ├── lab03_sim.md            # 第3次课 · URDF + Gazebo 仿真 + TF
│       ├── lab04_tf_estimate.md    # 第4次课 · TF2 与里程计
│       ├── lab05_slam.md           # 第5次课 · SLAM 建图
│       ├── lab06_localization.md   # 第6次课 · AMCL 定位与地图工程
│       ├── lab07_nav.md            # 第7次课 · Nav2 自主导航
│       ├── lab08_nav_tuning.md     # 第8次课 · 导航调参与评估
│       ├── lab09_vision_basics.md  # 第9次课 · 视觉基础与相机模型
│       ├── lab10_perception.md     # 第10次课 · YOLOv8 目标检测
│       ├── lab11_tracking_eval.md  # 第11次课 · 目标跟踪与感知评估
│       ├── lab12_integration.md    # 第12次课 · 系统集成：FSM 巡逻
│       ├── lab13_bt_decision.md    # 第13次课 · 行为树决策与立项 M1
│       ├── lab14_extension.md      # 第14次课 · 系统增强工作坊 M2
│       ├── lab15_evaluation.md     # 第15次课 · 系统评估与鲁棒性 M3
│       ├── lab16_project.md        # 第16次课 · 答辩交付 M4
│       ├── lab_park_patrol.md      # 园区自主巡检「完整 Demo」使用说明
│       └── verify_world.md         # 场景/话题实测回填表
├── grading/                  # 评分
│   ├── 评分标准.md
│   └── 互评表.md
├── project/                  # 大作业题目
│   └── 大作业题目.md
├── tools/                    # 课程辅助脚本
│   ├── verify_world.sh           # 场景/话题验证（实验室机器）
│   ├── eval_park_patrol.py       # 导航指标评估 → Markdown
│   └── fake_detection.py         # 检测注入器（验证决策→上报链路）
└── src/
    └── course_ugv/           # ROS 2 课程功能包
        ├── package.xml
        ├── setup.py
        ├── resource/course_ugv
        ├── course_ugv/       # Python 节点
        │   ├── __init__.py
        │   ├── perception.py       # 相机 + YOLOv8 目标检测
        │   ├── patrol_system.py    # 有限状态机：巡逻+识别+反应（集成节点）
        │   ├── park_patrol.py      # 园区巡检决策：航点外置 + 上报 + 返航 + 超时保护
        │   ├── report_logger.py    # 订阅 /report 并落 CSV
        │   └── bt_patrol.py        # 行为树示例（py_trees，扩展用）
        ├── launch/           # 6 个 launch 文件
        │   ├── sim.launch.py
        │   ├── slam.launch.py
        │   ├── navigation.launch.py
        │   ├── perception.launch.py
        │   ├── patrol_system.launch.py
        │   └── park_patrol.launch.py   # ★ 园区巡检「完整 Demo」一键启动
        ├── config/
        │   ├── nav2_tuning.yaml    # Nav2 调参参考（非独立参数文件）
        │   └── park_patrol.yaml    # 巡检任务配置（航点/圈数/反应类别/超时）
        ├── rviz/sim.rviz
        └── worlds/
            ├── course_world.sdf    # 可选自定义世界
            └── park_world.sdf      # 园区场景（十字走廊 + 建筑 + 目标物）
```

---

## 开始

### 按照setup.md把系统安装完成

---

## 完整 Demo：园区自主巡检无人系统

一条命令拉起「仿真 + Nav2(含SLAM) + 感知(YOLOv8) + 巡逻决策(FSM) + 上报记录 + RViz」，在 RViz 里定一次初始位姿即可开始自主巡检：

```bash
ros2 launch course_ugv park_patrol.launch.py              # 官方场景（开箱即跑）
ros2 launch course_ugv park_patrol.launch.py world:=park  # 园区场景（首次需验证）
```

验证「检测 → 反应 → 上报」链路（无真实目标时用注入器）：
```bash
python3 tools/fake_detection.py --class-id person --period 8.0   # 另开终端
ros2 topic echo /report                                          # 再开一个终端看上报
```

一键导出量化指标（到达率 / 时延 / 上报统计 → Markdown）：
```bash
python3 tools/eval_park_patrol.py --rounds 3 --out park_eval.md
```

任务参数（航点、圈数、反应类别、超时）全部外置在 `config/park_patrol.yaml`，无需改代码。
完整说明见 **[`docs/labs/lab_park_patrol.md`](docs/labs/lab_park_patrol.md)**。

---

## 学期主线（16 次课 × 4 课时，详见 docs/labs 与教学大纲）

| 次课  | 实验              | 关键产出                 |
| --- | --------------- | -------------------- |
| 1   | Lab 01 环境搭建     | 能跑 `ros2 topic list` |
| 2   | Lab 02 ROS 2 基础 | 话题/服务/动作节点           |
| 3   | Lab 03 建模与仿真    | 遥控 + TF 树解读          |
| 4   | Lab 04 TF2 与里程计 | 漂移误差表 + 滤波曲线         |
| 5   | Lab 05 SLAM 建图  | 保存一张地图               |
| 6   | Lab 06 AMCL 定位  | 定位误差基线               |
| 7   | Lab 07 Nav2 导航  | 多目标自主到达 + 航点量取       |
| 8   | Lab 08 导航调参评估   | 对照实验 + 指标表           |
| 9   | Lab 09 视觉基础     | 颜色分割 + 相机内参          |
| 10  | Lab 10 YOLO 检测  | 检测对比表                |
| 11  | Lab 11 跟踪与感知评估  | 稳定 ID + 感知指标         |
| 12  | Lab 12 系统集成     | 巡逻+识别+上报 FSM         |
| 13  | Lab 13 行为树 + 立项 | **M1** 架构与指标         |
| 14  | Lab 14 增强工作坊    | **M2** 端到端跑通         |
| 15  | Lab 15 评估与鲁棒性   | **M3** 报告与故障记录       |
| 16  | Lab 16 答辩       | **M4** 代码+报告+视频      |

评分见 `grading/评分标准.md`（实验 40% + 项目 20% + 任务完成度 30% + 互评 10%，不设死记硬背考试）。

---

## 备注

- 仿真默认使用 TurtleBot3 官方 world（`turtlebot3_world`），保证开箱即跑；
  想用自定场景见 `worlds/course_world.sdf`、`worlds/park_world.sdf` 与 `docs/labs/lab03_sim.md` 末尾说明。
- 本仓库为"骨架"，节点已可运行但参数为教学默认值；各 lab 要求学生自行调参与扩展。
- 需真实 ROS 2 + Gazebo 环境运行。
- `park_world.sdf` 的加载与园区场景下的机器人 spawn **需在实验室机器上验证**，方法与回填见 `docs/labs/verify_world.md` 与 `docs/labs/lab_park_patrol.md` 第 10 节。
