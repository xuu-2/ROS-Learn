# Lab 05 — SLAM 建图（第 5 次课）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：SLAM 问题的定义；贝叶斯滤波与图优化两条技术路线；占据栅格地图；闭环检测与漂移校正。
- **教师演示**：启动建图仿真，在 RViz 中观察地图逐渐生成，边走边讲"为什么会重影"。
- **课堂任务**：慢速遥控建出干净地图并保存。
- **项目挂载**：把项目场景的地图存入骨架（存入小组仓库 `maps/` 目录）。

## 目标

用 SLAM Toolbox 在线建图，理解"定位 + 建图"闭环，得到一张可复用的地图。

## 前置

- 已完成 Lab 03（会遥控）与 Lab 04（理解里程计漂移）。

---

### 步骤 1：启动建图仿真

```bash
$ ros2 launch course_ugv slam.launch.py
```
**预期输出**：Gazebo + RViz 打开，RViz 中暂无地图（灰色）。

### 步骤 2：在 RViz 中添加 Map 显示

RViz 顶部 `Add` → 选 `Map` → `OK`。
- Topic 设为 `/map`。
此时地图为空属正常。

### 步骤 3：键盘遥控走遍场景

```bash
$ ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
一边按 `w/a/d` 控制机器人绕场走一圈，一边看 RViz 中**地图逐渐显现**（白色=已探明，灰色=未知，黑色=障碍）。

> 建议：慢速、转大弯，避免打滑导致地图重影。

### 步骤 4（必做变式）：观察"回环"

走回起点后再绕一圈，对比地图边缘是否对齐。体会闭环检测的作用，并在检查点中用一句话回答。

### 步骤 5：保存地图

满意后，新终端：
```bash
$ ros2 run nav2_map_server map_saver_cli -f ~/map
```
**预期输出**
```
[INFO] [map_saver]: Saving map to /home/yourname/map with name /home/yourname/map
[INFO] [map_saver]: Map saved.
```
验证文件：
```bash
$ ls ~/map*
```
**预期输出**
```
/home/yourname/map.pgm  /home/yourname/map.yaml
```
- `map.pgm`：地图图像（可用图片查看器打开）。
- `map.yaml`：地图元数据（分辨率、原点等）。

### 步骤 6（选做）：给项目场景建图

把 `world:=park` 的园区场景地图也建一张存入小组仓库，供第 7、8、12 次课复用（园区场景的启动与验证见 `docs/labs/lab_park_patrol.md` 第 10 节）。

---

## ✅ 检查点（当次课内提交）

1. 保存的 `map.pgm` / `map.yaml`。
2. 完成的地图截图。
3. 简答：为何需要"闭环"？里程计漂移会带来什么问题？

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5（含回环观察）通过，检查点 1–3 提交。
- **选做（进阶线）**：步骤 6 园区场景建图；故意快速建一张"坏地图"与好地图对比，写出 3 条建图操作规范；用 `map_saver_cli --occ 0.65` 等参数调整栅格阈值再保存对比。

## 🛠 常见问题

- **地图一片灰** → 没 Add Map，或 Topic 没选 `/map`。
- **地图重影/错位** → 速度太快或打滑；重新慢速建图。
- **map_saver 报错 "map not found"** → 先确认 `/map` 话题有数据（`ros2 topic echo /map`）。
- **`map_saver_cli: command not found`** → 没装 `ros-humble-nav2-map-server`（在 nav2_bringup 依赖里）。
