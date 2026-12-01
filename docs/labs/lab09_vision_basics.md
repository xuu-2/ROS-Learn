# Lab 09 — 视觉基础与相机模型（第 9 次课 · 新增）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`，已 `pip3 install opencv-python numpy`。

## 本课定位

- **知识输入**：图像表示与色彩空间；相机内参与畸变模型；相机标定；常用图像处理（滤波、阈值、颜色分割、边缘、轮廓）。
- **教师演示**：订阅 `/camera/image_raw`，现场做 HSV 颜色分割并画出目标轮廓。
- **课堂任务**：完成颜色分割与轮廓检测；完成一次相机标定并得到内参。
- **项目挂载**：根据项目目标物（颜色 / 形状 / 类别）确定感知技术路线。

## 目标

掌握 ROS 2 中处理图像流的基本方法；能用 HSV 颜色分割定位目标；理解相机内参与标定流程。

## 前置

- 已完成 Lab 03（相机话题 `/camera/image_raw` 可用）。

---

### 步骤 1：先"看见"图像

启动基础仿真，然后用 `rqt_image_view` 确认相机流：

```bash
$ rqt_image_view /camera/image_raw
```
**预期**：窗口显示机器人第一视角画面。

### 步骤 2（必做）：写 OpenCV 图像处理节点

新建 `color_seg.py`：订阅图像 → 转 HSV → 颜色分割 → 找轮廓 → 发布标注图与目标坐标。

```python
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

LOWER = np.array([35, 80, 60])    # HSV 下界（绿色示例，可换成项目目标色）
UPPER = np.array([85, 255, 255])  # HSV 上界

class ColorSeg(Node):
    def __init__(self):
        super().__init__('color_seg')
        self.bridge = CvBridge()
        self.pub_img = self.create_publisher(Image, '/seg_image', 10)
        self.sub = self.create_subscription(Image, '/camera/image_raw', self.cb, 10)

    def cb(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, LOWER, UPPER)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
                                np.ones((5, 5), np.uint8))   # 去小噪点
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
        out = frame.copy()
        for c in cnts:
            if cv2.contourArea(c) < 200:      # 面积过滤
                continue
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(out, (x, y), (x + w, y + h), (0, 0, 255), 2)
            self.get_logger().info(f'目标中心: ({x + w // 2}, {y + h // 2})')
        self.pub_img.publish(self.bridge.cv2_to_imgmsg(out, 'bgr8'))

def main():
    rclpy.init()
    rclpy.spin(ColorSeg())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
查看结果：
```bash
$ rqt_image_view /seg_image
```
**预期**：画面中目标颜色区域被红框圈出。

### 步骤 3（必做变式）：给场景放一个彩色目标

在 Gazebo 左侧 `Insert`/模型列表中向机器人视野内放一个彩色物体（或使用园区场景 `worlds/park_world.sdf` 里的彩色目标柱）。调整 `LOWER/UPPER` 直到稳定框住目标。

> 调 HSV 技巧：先用在线 HSV 取色器看目标大致色相，再微调 S、V 范围；每次改动保存重跑即可。

### 步骤 4（必做）：理解并获取相机内参

仿真相机的内参直接来自 Gazebo 配置：

```bash
$ ros2 topic echo /camera/camera_info --once
```
**预期输出**（关键字段）
```
height: 480
width: 640
distortion_model: plumb_bob
d: [0.0, 0.0, 0.0, 0.0, 0.0]        # 仿真相机无畸变
k: [554.38, 0.0, 320.5, 0.0, 554.38, 240.5, 0.0, 0.0, 1.0]   # 内参矩阵 K
```
> 请在检查点中解释：`k` 中 554.38、320.5、240.5 分别是什么？为什么畸变系数全为 0（真实相机呢）？

### 步骤 5（必做变式）：对真实相机做一次标定

仿真相机无畸变，标定流程用**笔记本摄像头**完成（一组一台即可）：

```bash
$ sudo apt install ros-humble-camera-calibration
$ ros2 run camera_calibration cameracalibrator.py \
    --size 8x6 --square 0.025 image:=/image_raw camera:=/camera
```
（用 `v4l2` 或 `usb_cam` 把笔记本相机发布到 `/image_raw`，对着屏幕上的棋盘格移动到四个角与中心。）
**预期**：界面 `CALIBRATED` 按钮变亮，保存输出的 `d`（畸变）与 `k`（内参）。

### 步骤 6（选做）：像素 → 世界坐标

利用步骤 4 的内参（针孔模型），写一个把目标中心像素 `(u, v)` 换算成"在已知高度平面上的 3D 坐标"的小函数，并思考：巡检上报异常目标时，像素坐标够用吗？

---

## ✅ 检查点（当次课内提交）

1. `/seg_image` 分割结果截图（有稳定红框）。
2. 相机内参数据（仿真 `camera_info` + 真实相机标定结果）。
3. 简答：内参矩阵各元素含义；为什么仿真相机畸变为 0。

## 🎯 最低完成线与进阶线

- **必做**：步骤 2–5，检查点 1–3 提交。
- **选做（进阶线）**：步骤 6 像素反投影；把 HSV 分割改为"多颜色多类别"并发布类似检测框的消息（为 Lab 11 的评估准备）；对比高斯滤波/中值滤波对分割抗噪的影响。

## 🛠 常见问题

- **`import cv2` 失败** → `pip3 install opencv-python`；确认用的是系统 Python。
- **分割全黑** → HSV 范围不对；先用取色器估色相，或把 `LOWER` 全设为 0、`UPPER` 全设 255 验证管线本身通畅。
- **框抖动严重** → 加形态学开运算、增大面积阈值、对中心坐标做滑动平均。
- **cameracalibrator 无画面** → 相机话题名不符；用 `ros2 topic list | grep image` 确认。
