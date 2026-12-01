# Lab 11 — 目标跟踪与感知评估（第 11 次课 · 新增）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`，已 `pip3 install ultralytics opencv-python`。

## 本课定位

- **知识输入**：多目标跟踪（SORT / ByteTrack 概念）；时序信息与检测稳定化；误检与漏检的处理；数据增强与迁移学习微调。
- **教师演示**：在检测结果上加最近邻匹配跟踪，演示目标 ID 的稳定化。
- **课堂任务**：为检测框加跟踪输出稳定 ID；统计项目场景下的 mAP / PR / 时延 / 帧率。
- **项目挂载**：确定项目感知模块的指标目标（召回率、时延上限）。

## 目标

把"每帧独立的检测"升级为"跨帧稳定的跟踪"，并学会用一套小规模评测流程量化感知性能。

## 前置

- 已完成 Lab 09、Lab 10（分割节点与 YOLO 检测节点均可运行）。

---

### 步骤 1：先理解问题——检测框为什么"抖"

运行 Lab 10 的检测节点，观察同一个静止目标：框会偶尔消失、跳位置、类别偶尔变。原因：单帧检测无时序记忆，受光照/视角影响。跟踪就是用"上一帧的信息 + 匹配"把这些毛刺抹平。

### 步骤 2（必做）：写一个最小跟踪器

新建 `detector_tracker.py`：订阅 `/detections`，用**中心距最近邻匹配**给目标分配稳定 ID，发布到 `/tracks`：

```python
import rclpy
from rclpy.node import Node
from vision_msgs.msg import Detection2DArray
from std_msgs.msg import String
import math

class MiniTracker(Node):
    def __init__(self):
        super().__init__('mini_tracker')
        self.pub = self.create_publisher(String, '/tracks', 10)
        self.sub = self.create_subscription(
            Detection2DArray, '/detections', self.cb, 10)
        self.next_id = 0
        self.tracks = {}            # id -> (cx, cy, lost_count)

    def cb(self, msg):
        unmatched = list(self.tracks.keys())
        for d in msg.detections:
            cx, cy = d.bbox.center.x, d.bbox.center.y
            best, bdist = None, 1e9
            for tid in unmatched:
                tx, ty, _ = self.tracks[tid]
                dist = math.hypot(cx - tx, cy - ty)
                if dist < 80 and dist < bdist:   # 80px 匹配半径
                    best, bdist = tid, dist
            if best is None:                     # 新目标
                best = self.next_id; self.next_id += 1
                self.tracks[best] = (cx, cy, 0)
                unmatched.append(best)
            else:
                unmatched.remove(best)
                self.tracks[best] = (cx, cy, 0)
            cls = d.results[0].hypothesis.class_id
            self.pub.publish(String(data=f'id={best} {cls} @ ({cx:.0f},{cy:.0f})'))
        for tid in unmatched:                    # 丢失计数
            tx, ty, lost = self.tracks[tid]
            lost += 1
            if lost > 10:
                del self.tracks[tid]             # 连丢 10 帧才删
            else:
                self.tracks[tid] = (tx, ty, lost)

def main():
    rclpy.init()
    rclpy.spin(MiniTracker())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
验证：
```bash
$ ros2 topic echo /tracks
```
**预期**：同一个目标在连续帧中保持同一个 `id`，不再闪烁。

### 步骤 3（必做变式）：小规模评测集

用 `ros2 bag record /camera/image_raw -d 30 -o test_seq` 录 30 秒含目标的视频流（至少含 1 个目标、期间机器人有移动）。评测"真值"的两种做法：

- **简化做法（本课采用）**：人工看 bag，记录目标出现/离开的起止时间与类别；
- **规范做法（进阶）**：从 bag 中抽 30 帧，用标注工具（如 CVAT）画框保存为 JSON。

### 步骤 4（必做）：统计感知指标

对评测集统计以下指标并填表：

| 指标 | 定义 | 你的结果 |
|---|---|---|
| 召回率 Recall | 应检出帧中实际检出的比例 |  |
| 误检率 | 无目标帧中报了目标的比例 |  |
| ID 切换次数 | 跟踪器给同一目标换 ID 的次数 |  |
| 单帧时延 | 检测节点处理一帧的耗时（`/detections` 的 `hz` 取倒数） |  |
| 帧率 | `ros2 topic hz /detections` 平均值 |  |

> mAP 的直觉版：把 IoU≥0.5 的检出记为 TP，画 P-R 曲线取平均即近似 mAP@0.5。工程上记住一句话——**巡检系统宁可 mAP 低 2 个点，也不能在关键类别上召回率不够**。

### 步骤 5（必做变式）：误检治理

针对步骤 4 发现的误检/漏检，任选一种手段改进并复测一次：

- 类别白名单（只保留任务相关类别）；
- 面积/位置过滤（排除图像边缘的半目标）；
- 跟踪器"连 N 帧才算数"（抑制瞬时误检）。

### 步骤 6（选做）：迁移学习微调

采集自建目标物（如园区彩色柱）照片 50–100 张，标注后用 ultralytics 微调：

```bash
$ yolo detect train data=mydata.yaml model=yolov8n.pt epochs=30 imgsz=640
```
对比微调前后在自建目标上的召回率。

---

## ✅ 检查点（当次课内提交）

1. `detector_tracker.py` 源码 + `/tracks` 输出截图（同一目标 ID 稳定）。
2. 感知指标表（步骤 4）。
3. 改进措施与复测对比（步骤 5，任一手段即可）。

## 🎯 最低完成线与进阶线

- **必做**：步骤 2–5，检查点 1–3 提交。
- **选做（进阶线）**：步骤 6 微调；把最近邻匹配换成 IoU 匹配或卡尔曼预测，量化 ID 切换次数的下降；阅读 ByteTrack 论文摘要，写 5 行思路笔记。

## 🛠 常见问题

- **`/tracks` 没消息** → 确认 `/detections` 有数据（Lab 10 步骤 3）；检测节点是否在运行。
- **ID 还是频繁切换** → 匹配半径 80px 不合适（目标移动快就调大）；丢失阈值 10 帧太严就调小。
- **bag 回放没图像** → 回放时加 `--clock` 并让节点 `use_sim_time`；或直接实时录实时评。
- **真值标注太费时** → 本课只要求起止时间级别的人工记录；帧级标注放到进阶或大作业。
