# Lab 07 — Nav2 自主导航（第 7 次课）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：导航栈分层；全局与局部代价地图；全局与局部规划器；Nav2 的行为树导航与恢复行为。
- **教师演示**：定初始位姿，下发 `Navigation2 Goal`，演示路径生成与实时避障。
- **课堂任务**：连续下发 3–4 个目标，确认都能稳定到达并能绕开墙与障碍。
- **项目挂载**：在项目地图上量取航点坐标，写入骨架的航点配置。

## 目标

让机器人按目标点自主规划路径并避障到达，理解 Nav2 导航栈的分层结构。

## 前置

- 已完成 Lab 05（有地图）与 Lab 06（理解 map ↔ odom ↔ base）。

---

### 步骤 1：启动导航仿真（自带 SLAM，无需预建地图）

```bash
$ ros2 launch course_ugv navigation.launch.py
```
**预期输出**：Gazebo + RViz 打开。RViz 中会出现全局/局部代价地图图层。
终端可能出现短暂 `[WARN] ... waiting for ...`，等 Nav2 起来即消失。

### 步骤 2：在 RViz 中定初始位姿（关键！）

RViz 顶部工具栏点 **2D Pose Estimate**：
1. 在地图上**机器人真实所在位置**点一下。
2. 按住并拖动，画出机器人朝向（绿色箭头）。
> 不做这步，Nav2 不知道自己在哪，目标不会触发。

### 步骤 3：下发导航目标

RViz 顶部工具栏点 **Navigation2 Goal**：
1. 在地图空白处点一下选目标。
2. 拖动定朝向。
**预期现象**：RViz 画出一条全局路径（蓝/绿线），机器人开始移动并实时避障到达。
终端可能打印：
```
[INFO] [bt_navigator]: Begin navigating from <0.0, 0.0> to <1.5, 1.0>.
```
到达后机器人停下。

### 步骤 4（必做）：多目标巡航

重复步骤 3，选 3~4 个不同目标，确认都能稳定到达、能绕开墙与障碍。
记录每个目标的坐标与到达情况（为 Lab 08 的批量实验做铺垫）：

| 目标 | (x, y) | 到达? | 用时 (s) |
|---|---|---|---|
| G1 |  |  |  |
| G2 |  |  |  |
| G3 |  |  |  |
| G4 |  |  |  |

### 步骤 5（必做变式）：用命令行下发目标

不点 RViz，改用动作客户端：
```bash
$ ros2 action list | grep navigate
$ ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
    "{pose: {header: {frame_id: map}, pose: {position: {x: 1.5, y: 1.0}}}}" --feedback
```
**预期**：与 RViz 下发等效，且能看到 `distance remaining` 反馈流。

### 步骤 6（必做变式）：项目航点量取

在自己建的地图（Lab 05 保存的 `map.pgm`）上，按"巡检任务"选 4 个航点：
- 方法：打开 `map.pgm`，用 `map.yaml` 的 `resolution` 与 `origin` 把像素坐标换算为 `map` 坐标（世界坐标 = origin + 像素 × 分辨率，注意 y 轴方向相反）。
- 把 4 个坐标填进上面步骤 4 的表格并在地图上截图标注。

### 步骤 7（选做）：观察恢复行为

把一个目标点放在障碍物内或贴墙处，观察 Nav2 的重规划/原地旋转/清除代价地图等恢复行为；用 `ros2 topic echo /global_costmap/costmap` 观察代价地图更新。

---

## ✅ 检查点（当次课内提交）

1. 机器人自主到达多个目标的录屏。
2. 航点量取表 + 标注截图。
3. 简答：全局规划器与局部规划器各负责什么？恢复行为何时触发？

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–6，检查点 1–3 提交。
- **选做（进阶线）**：步骤 7 恢复行为；在 RViz 中打开 Costmap 各图层并解释 inflation 半径的视觉含义；用 BasicNavigator 写一个 Python 脚本依次走完 4 个航点（下节课批量实验的基础）。

## 🛠 常见问题

- **发了目标但机器人不动** → 没做 2D Pose Estimate；或 RViz 中 Nav2 状态不是 `Active`（左下角 `Startup` 按钮点一下激活）。
- **机器人乱撞/规划失败** → 初始位姿定偏了；重定。
- **`navigate_to_pose` 发送报错** → 确认 `frame_id: map` 且目标坐标不在障碍里。
- **地图抖动** → 场景对称/特征少，SLAM 易丢失；慢速、多转看清特征。
- **想改速度、容差做对照实验** → 属于第 8 次课内容，见 Lab 08。
