# Lab 10 — 深度学习目标检测：YOLO（第 10 次课）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。
> 已 `pip3 install ultralytics opencv-python`。首次运行会自动下载 `yolov8n.pt`（需联网）。

## 本课定位

- **知识输入**：卷积网络基础；检测范式（两阶段与单阶段）；YOLO 结构直觉；评价指标 IoU / Precision / Recall / mAP；置信度阈值的作用。
- **教师演示**：启动感知节点，用 `rqt_image_view` 看检测框，现场调 `conf` 阈值。
- **课堂任务**：跑通检测节点并看到 `/detections`；对比阈值与模型的影响。
- **项目挂载**：把检测节点接入骨架，在项目场景下跑一遍。

## 目标

接入相机与深度学习感知，理解"感知模块"如何作为 ROS 2 节点融入系统，并初步建立阈值/模型对比实验的意识。

## 前置

- 已完成 Lab 03（相机话题可用）、Lab 09（理解图像流处理节点）。

---

### 步骤 1：启动感知仿真

```bash
$ ros2 launch course_ugv perception.launch.py model:=yolov8n.pt
```
**首次运行预期输出**（自动下载权重）
```
[INFO] [ultralytics]: Downloading https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n.pt ...
[INFO] [perception]: YOLOv8 loaded: yolov8n.pt
[INFO] [perception]: 订阅图像话题: /camera/image_raw
```
之后运行不会再下载。

### 步骤 2：看检测图

新终端：
```bash
$ rqt_image_view /detections_image
```
**预期现象**：弹出窗口显示相机画面，检测到目标时会画**绿色框**并标注类别与置信度（如 `person 0.87`）。
> 场景里放些 COCO 常见物体（人形、椅子、瓶子、杯子等）更易看到检测。

### 步骤 3：看检测消息

```bash
$ ros2 topic echo /detections
```
**预期输出**（有目标时）
```
header:
  stamp:
    sec: ...
  frame_id: camera_link
detections:
- header:
    frame_id: camera_link
  bbox:
    center:
      x: 320.5
      y: 240.0
    size_x: 80.0
    size_y: 160.0
  results:
  - hypothesis:
      class_id: person
      score: 0.87
```
无目标时输出空 `detections: []`。

### 步骤 4（必做）：看检测频率

```bash
$ ros2 topic hz /detections
```
**预期输出**（示例，取决于机器）
```
average rate: 12.3
  min: 0.06s max: 0.09s std dev: 0.01s
```

### 步骤 5（必做变式）：置信度阈值对比

在 `perception.launch.py` 的 `parameters` 里把 `'conf': 0.5` 分别改为 `0.3` 与 `0.7`，各跑一次并记录：

| 阈值 | 检出目标数 | 明显误检? | 漏检? |
|---|---|---|---|
| 0.3 |  |  |  |
| 0.5 |  |  |  |
| 0.7 |  |  |  |

> 结论方向：低阈值高召回但多误检，高阈值保守但易漏检——巡检任务你会选哪个，取决于"漏报"与"误报"哪个代价更高。

### 步骤 6（必做变式）：模型对比

```bash
$ ros2 launch course_ugv perception.launch.py model:=yolov8s.pt
```
**预期**：精度更高、框更稳，但帧率更低（对比步骤 4 的 `hz`）。填入对比表（阈值 0.5 固定）。

### 步骤 7（选做）：接入项目场景

在园区场景（见 `docs/labs/lab_park_patrol.md`）中运行感知节点，对 `worlds/park_world.sdf` 里的彩色目标柱观察检测行为，并记录：COCO 类别直接用在自建目标上会遇到什么问题？（引出第 11 次课的迁移学习。）

---

## ✅ 检查点（当次课内提交）

1. `/detections_image` 检测截图（有框）。
2. 阈值对比表 + 模型对比表。
3. 简答：为何感知要与控制解耦为独立节点？

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–6，检查点 1–3 提交。
- **选做（进阶线）**：步骤 7 项目场景接入；用 `ros2 topic hz` 同时对比 `yolov8n` 与 `yolov8s` 的 CPU/GPU 占用（`htop`/`nvidia-smi`）；数一下 1 分钟内对同一静止目标的框面积波动，为"检测稳定性"建立直观。

## 🛠 常见问题

- **一直卡在 Downloading** → 网络问题；手动下 `yolov8n.pt` 放到运行目录再跑。
- **`/detections_image` 无画面** → 确认 `/camera/image_raw` 存在（`ros2 topic list | grep camera`）；Waffle Pi 才有相机。
- **`ImportError: ultralytics`** → `pip3 install ultralytics`。
- **没检测框** → 场景里没有 COCO 类别物体；或 `conf` 设太高；或图像 topic 名不符（节点默认 `/camera/image_raw`）。
