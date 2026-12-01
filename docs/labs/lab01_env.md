# Lab 01 — 环境搭建与验证（第 1 次课）

> 适用：Ubuntu 22.04 + ROS 2 Humble（Jazzy 操作一致）。每行命令直接复制运行。
> 约定：`$` 开头=普通终端命令；`#` 开头=注释，不用输入。
> 预期输出为**代表性**内容，具体行号/版本可能略有差异，关注关键信号即可。
> 先按 `docs/setup.md` 装好 ROS 2 + 依赖，并把本仓库放到 `~/ai-unmanned-systems-course`。

## 本课定位

- **知识输入**：什么是"人工智能系统设计"；无人系统的分层结构（感知 / 决策 / 规划 / 控制）；课程地图、两段式安排与考核方式；分组与角色说明。
- **教师演示**：现场跑通 `ros2 topic list`、`colcon build`、基础仿真（Gazebo + RViz）。
- **课堂任务**：按下述步骤复现演示，确认环境可用。
- **项目挂载**：分组并确认角色；克隆仓库、建立 Git 分支约定。

## 目标

拥有可运行的 ROS 2 + Gazebo 环境，能编译课程功能包，跑通基础仿真。

## 前置

- Ubuntu 22.04 已装好，ROS 2 Humble 桌面版已装。
- 已 `pip3 install ultralytics opencv-python py-trees`。

---

### 步骤 1：验证 ROS 2 已安装

```bash
$ printenv ROS_DISTRO
```
**预期输出**
```
humble
```
若为空或报错，说明 ROS 2 没装好或没 `source`，回到 `docs/setup.md` 重做。

```bash
$ ros2 topic list
```
**预期输出**（至少包含这两条）
```
/parameter_events
/rosout
```

### 步骤 2：进入工作区并编译课程包

```bash
$ cd ~/ai-unmanned-systems-course
$ colcon build --symlink-install
```
**预期输出**（末尾）
```
Starting >>> course_ugv
Finished <<< course_ugv [4.21s]
Summary: 1 package finished [4.25s]
```
首次编译可能出现 `ament_cmake`/弃用警告，只要最后 `Summary: 1 package finished` 即可。

### 步骤 3：刷新环境

```bash
$ source install/setup.bash
$ echo "source ok"
```
**预期输出**
```
source ok
```
> 之后**每次新开终端**都要 `source install/setup.bash`（可写进 `~/.bashrc`）。

### 步骤 4：设置机器人型号并启动基础仿真

```bash
$ export TURTLEBOT3_MODEL=waffle_pi
$ ros2 launch course_ugv sim.launch.py
```
**预期输出**：终端打印若干 `[INFO] [launch]` 行，随后弹出 **Gazebo**（含一台 TurtleBot3）和 **RViz** 两个窗口。
```
[INFO] [launch]: All log files can be found below /home/.../.ros/log/...
[INFO] [launch]: Default logging verbosity is set to INFO
[INFO] [turtlebot3_world.launch.py-1]: process started with pid [....]
[INFO] [rviz2-2]: process started with pid [....]
```
> 用 `Ctrl+C` 关闭所有窗口并结束进程。

### 步骤 5：验证机器人话题齐全

另开一个终端，先 `source install/setup.bash` 再：

```bash
$ export TURTLEBOT3_MODEL=waffle_pi
$ ros2 topic list
```
**预期输出**（关键话题应存在）
```
/cmd_vel
/odom
/scan
/camera/image_raw
/robot_description
/tf
/tf_static
...
```

---

## ✅ 检查点（当次课内提交）

1. Gazebo + RViz 正常运行的截图。
2. `ros2 topic list` 输出前 10 行截图。
3. 抽问准备：说出无人系统的四层结构，各层在你将来的巡检系统里对应什么模块。

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5 全部通过，检查点 1、2 提交。
- **选做（进阶线）**：把 `source` 与 `TURTLEBOT3_MODEL` 写入 `~/.bashrc`；试用 Docker 方式运行（见 `docs/setup.md`）；在小组内建好 Git 仓库并完成第一次 commit。

## 🛠 常见问题

- **`TURTLEBOT3_MODEL` 未设置** → 启动报错 `Model name is empty`；确认已 `export TURTLEBOT3_MODEL=waffle_pi`。
- **Gazebo 黑屏/卡在启动** → 关掉重开；虚拟机需开启 3D 加速。
- **`colcon: command not found`** → 没装 `ros-dev-tools`，回到 setup 安装。
- **`package 'course_ugv' not found`** → 忘记 `source install/setup.bash`。
