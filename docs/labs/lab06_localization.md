# Lab 06 — 定位与地图工程：AMCL（第 6 次课 · 新增）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：AMCL（蒙特卡洛定位）原理与粒子数的影响；建图与定位分离的意义；地图分辨率与坐标系（`map ↔ odom ↔ base`）；定位精度如何量化。
- **教师演示**：载入预建地图启动 AMCL，用 `2D Pose Estimate` 观察粒子收敛；故意给错初始位姿演示重定位。
- **课堂任务**：完成一次定位 + 一次重定位实验；统计定位误差。
- **项目挂载**：把定位模块封装进骨架，记录项目的定位精度基线。

## 目标

用已有地图运行 AMCL 定位，理解粒子滤波的收敛过程，并能用真值参照量化定位误差。

## 前置

- 已完成 Lab 05（有一张自己的 `map.yaml` / `map.pgm`）。

---

### 步骤 1：以"定位模式"启动导航栈（不复用 SLAM）

```bash
$ ros2 launch nav2_bringup bringup_launch.py \
    use_sim_time:=True autostart:=True \
    map:=$HOME/map.yaml
```
**预期输出**：Gazebo 与 RViz 打开，RViz 显示你保存的地图；终端出现
```
[INFO] [map_server]: Configuring
[INFO] [amcl]: Configuring
[INFO] [amcl]: Setting pose (...): ...
```
> 与 Lab 05 的区别：`map_server` 加载静态地图，`amcl` 负责在地图上定位——**建图与定位分离**，这是所有无人系统部署的标准形态。

### 步骤 2：定初始位姿并观察粒子收敛

RViz 工具栏 **2D Pose Estimate** 在机器人真实位置点击并拖出朝向。
添加显示：`Add` → `PoseArray`，Topic 选 `/particle_cloud`。

**预期现象**：初始时粒子云很分散 → 机器人走动后粒子云迅速收缩到机器人附近 → 收敛后整团粒子紧贴真实位姿。

### 步骤 3（必做变式）：错误初始位姿与重定位

1. 故意在**远离真实位置**的地方给初始位姿。
2. 让机器人原地转 2–3 圈或走一小段。
3. 观察 `/particle_cloud`：粒子可能分裂成两团（多峰假设），继续运动后重新收敛。

记录现象，回答：AMCL 靠什么信息（哪种传感器更新）把错误的粒子"淘汰"掉？

### 步骤 4（必做）：量化定位误差

以 Gazebo 中机器人真实位置为真值（从 Gazebo 界面读，或用 `gz topic -e /model/turtlebot3_waffle_pi/pose` 看真值话题），同时读取 AMCL 估计位姿：

```bash
$ ros2 topic echo /amcl_pose
```

选 5 个已知位置（先在 Gazebo 里量好坐标），遥控过去并记录两个位姿，填表：

| 采样点 | 真值 (x, y, yaw) | AMCL 估计 | 位置误差 (m) | 朝向误差 (°) |
|---|---|---|---|---|
| P1 |  |  |  |  |
| P2 |  |  |  |  |
| P3 |  |  |  |  |
| P4 |  |  |  |  |
| P5 |  |  |  |  |

由表计算：**误差均值**与**95 分位误差**（5 个点取最差者近似），写入检查点。这就是后续所有实验的"定位精度基线"。

### 步骤 5（必做变式）：粒子数的影响

改 AMCL 粒子数重试（`/etc` 无需改文件，直接带参数启动）：

```bash
$ ros2 launch nav2_bringup bringup_launch.py use_sim_time:=True autostart:=True \
    map:=$HOME/map.yaml
# 在另一个终端动态调整：
$ ros2 param set /amcl max_particles 5000
$ ros2 param set /amcl min_particles 500
```
对比：粒子多→更稳但更耗 CPU；粒子少→可能发散。各跑一轮步骤 4，把两行结果追加到误差表。

### 步骤 6（选做）：地图工程

- 用图像工具打开 `map.pgm`，手动修掉一处噪点（黑斑/白洞），再启动定位验证系统更稳。
- 理解 `map.yaml` 中 `resolution`、`origin` 的含义，并回答：地图原点对应 `map` 坐标系的哪个点？

---

## ✅ 检查点（当次课内提交）

1. 定位误差表（含均值与 95 分位）。
2. 粒子收敛截图（初始分散 / 收敛后两态各一张）。
3. 简答：AMCL 靠什么把错误粒子淘汰？粒子数如何影响精度与算力？

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5，检查点 1–3 提交。
- **选做（进阶线）**：步骤 6 地图工程；故意绑架机器人（Gazebo 里拖走模型）测试重定位极限；用 `ros2 bag` 录制一段定位数据供报告引用。

## 🛠 常见问题

- **RViz 无地图** → `map:=$HOME/map.yaml` 路径写错；确认文件存在。
- **粒子不收敛** → 初始位姿离真实位置太远；先在真实位置附近重给一次 `2D Pose Estimate`。
- **`/particle_cloud` 在 RViz 找不到** → Topic 名为 `/particle_cloud`；未加 PoseArray 显示。
- **误差全部为 0** → 又把 AMCL 估计当真值了；真值必须来自 Gazebo（仿真器），不是 RViz/AMCL。
