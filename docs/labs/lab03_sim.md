# Lab 03 — 机器人建模与仿真：URDF / Gazebo / TF（第 3 次课）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：URDF/xacro 与 link/joint；Gazebo 与仿真插件；TF 树与坐标系；里程计的来源与含义。
- **教师演示**：启动仿真、键盘遥控，边动边看 `/cmd_vel`、`/odom`、`/scan`、`/camera/image_raw`、`/tf`。
- **课堂任务**：跑通仿真并遥控，读懂机器人模型，打印并解释 TF 树。
- **项目挂载**：把项目场景（园区 world）加入骨架并确认能 spawn。

## 目标

让机器人在仿真里动起来，理解机器人模型、仿真桥接与里程计来源。

## 前置

- 已完成 Lab 01。

---

### 步骤 1：启动仿真

```bash
$ ros2 launch course_ugv sim.launch.py
```
**预期输出**：终端打印 launch 信息，弹出 Gazebo（一台 TurtleBot3）+ RViz。
确认 RViz 左侧 Displays 中有 `RobotModel`、`Map` 等项。

### 步骤 2：键盘遥控

新终端：
```bash
$ ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
**预期输出**（终端显示控制说明）
```
This node takes keypresses from the keyboard and publishes them
as Twist messages. ...
Reading from the keyboard  and Publishing to Twist!
---------------------------
For TB3:
w/x : forward/backward ...
a/d : left/right ...
space key, k : force stop
currently:	linear x= 0.0 y= 0.0 z= 0.0 ...	angular z= 0.0
```
按 `w` 前进、`a`/`d` 转向，观察 Gazebo 中机器人移动。按 `空格` 急停。

### 步骤 3：查看关键话题

```bash
$ ros2 topic list | grep -E "cmd_vel|odom|scan|camera|tf"
```
**预期输出**
```
/cmd_vel
/odom
/scan
/camera/image_raw
/tf
/tf_static
```
- `/cmd_vel`：遥控节点发出的速度指令（你按的键）。
- `/odom`：里程计（机器人"觉得自己"走了多少）。
- `/scan`：激光雷达。
- `/camera/image_raw`：相机图像。

### 步骤 4：看里程计内容

```bash
$ ros2 topic echo /odom
```
**预期输出**（按 `w` 移动后应看到非零速度）
```
header:
  stamp:
    sec: ...
  frame_id: odom
child_frame_id: base_footprint
pose:
  pose:
    position:
      x: 0.05
      y: 0.0
      z: 0.0
    orientation:
      z: 0.0
      w: 1.0
twist:
  twist:
    linear:
      x: 0.18
    angular:
      z: 0.0
```

### 步骤 5（必做变式）：打印并解释 TF 树

```bash
$ ros2 run tf2_tools view_frames
```
**预期输出**：生成 `frames.pdf`，打开后应能看到
```
map → odom → base_footprint → base_link → base_scan / camera_link ...
```
变式要求：在 PDF 上标出两个坐标系链，并用一句话回答——`odom` 坐标系和 `base_link` 坐标系分别"钉"在哪里？

### 步骤 6：理解 URDF 在哪

```bash
$ ls /opt/ros/humble/share/turtlebot3_description/urdf/
```
**预期输出**（含 xacro）
```
turtlebot3_waffle_pi.urdf.xacro
turtlebot3_waffle.urdf.xacro
...
```
课程用 **Waffle Pi**（含激光 + 相机）。

### 步骤 7（选做）：自定义世界

仓库提供带墙与障碍的 `worlds/course_world.sdf`（内联地面，完全离线，断网机房也能加载）。

```bash
$ ros2 launch ros_gz_sim gz_sim.launch.py \
    world:=$(ros2 pkg prefix course_ugv)/share/course_ugv/worlds/course_world.sdf
```
再用 `turtlebot3_gazebo` 文档方法把 TurtleBot3 spawn 进去即可。

> **实测备注（待回填）**：自定义 world 的加载验证、以及机器人话题（`/cmd_vel /odom /scan /camera/image_raw /tf`）的真实输出，见 `docs/labs/verify_world.md`。
> 在实验室机器跑 `bash tools/verify_world.sh`，把真实结果贴回该页表格与本步骤。
> ⚠️ 本教程其余「预期输出」为代表性文本，非本机实跑；请以 `verify_world.md` 的实测为准。

---

## ✅ 检查点（当次课内提交）

1. 键盘驱动机器人移动的截图/录屏。
2. 标注过的 TF 树截图（`frames.pdf`）。
3. 简答：`/cmd_vel` 与 `/odom` 分别代表什么？里程计数据来自仿真器还是真实传感器？

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5（含 TF 树变式）通过，检查点 1–3 提交。
- **选做（进阶线）**：步骤 7 自定义世界；用 xacro 给机器人"加"一个虚拟传感器坐标系并重新生成 TF 树；阅读 `worlds/park_world.sdf`（园区场景）找出它的模型组成。

## 🛠 常见问题

- **遥控无反应** → 确认 `teleop` 终端是活动窗口（点一下它再按键）；`cmd_vel` 话题存在与否用 `ros2 topic list` 查。
- **RViz 无机器人模型** → Displays 里 `RobotModel` 的 `Description Topic` 应为 `/robot_description`。
- **`/camera/image_raw` 不存在** → 确认 `TURTLEBOT3_MODEL=waffle_pi`（burger 无相机）。
- **`view_frames` 卡住** → TF 树在持续变化（仿真刚启动），等几秒重试。
