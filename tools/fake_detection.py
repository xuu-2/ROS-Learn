#!/usr/bin/env python3
"""检测注入器（调试 / 演示用）。

在没有真实 COCO 目标物、或 YOLOv8 不可用时，周期性向 `/detections` 发布一条伪造检测，
用来独立验证「决策 → 上报」链路（park_patrol 的 REACT 与 /report）是否通畅。

用法：
  # 每 8 秒注入一次 person 检测
  python3 tools/fake_detection.py --class-id person --period 8.0

  # 只注入一次
  python3 tools/fake_detection.py --class-id person --once

验证：
  终端 A：ros2 launch course_ugv park_patrol.launch.py
  终端 B：python3 tools/fake_detection.py --class-id person --period 8.0
  终端 C：ros2 topic echo /report
  → 应看到 park_patrol 打印 [REACT] 与 [REPORT]，report_logger 打印"上报已记录"。
"""

import argparse

import rclpy
from rclpy.node import Node
from vision_msgs.msg import (BoundingBox2D, Detection2D, Detection2DArray,
                             ObjectHypothesisWithPose, Point2D)


class FakeDetection(Node):
    def __init__(self, class_id, score, period, once):
        super().__init__('fake_detection')
        self.class_id = class_id
        self.score = score
        self.once = once
        self.pub = self.create_publisher(Detection2DArray, '/detections', 10)
        self.timer = self.create_timer(period, self._tick)
        self.count = 0
        self.get_logger().info(
            f'检测注入器启动：class_id={class_id} score={score} period={period}s '
            f'{"（仅一次）" if once else ""}')

    def _tick(self):
        msg = Detection2DArray()
        msg.header.frame_id = 'camera_link'
        msg.header.stamp = self.get_clock().now().to_msg()

        d = Detection2D()
        d.header = msg.header
        bb = BoundingBox2D()
        bb.center = Point2D(x=320.0, y=240.0)
        bb.size_x = 90.0
        bb.size_y = 180.0
        d.bbox = bb
        hyp = ObjectHypothesisWithPose()
        hyp.hypothesis.class_id = self.class_id
        hyp.hypothesis.score = self.score
        d.results.append(hyp)
        msg.detections.append(d)

        self.pub.publish(msg)
        self.count += 1
        self.get_logger().info(f'已注入第 {self.count} 条伪造检测：{self.class_id} ({self.score})')
        if self.once:
            self.timer.cancel()


def main():
    parser = argparse.ArgumentParser(description='向 /detections 注入伪造检测')
    parser.add_argument('--class-id', default='person', help='伪造的类别名（默认 person）')
    parser.add_argument('--score', type=float, default=0.87, help='伪造的置信度（默认 0.87）')
    parser.add_argument('--period', type=float, default=8.0, help='注入周期秒（默认 8.0）')
    parser.add_argument('--once', action='store_true', help='只注入一次')
    args = parser.parse_args()

    rclpy.init()
    node = FakeDetection(args.class_id, args.score, args.period, args.once)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == '__main__':
    main()
