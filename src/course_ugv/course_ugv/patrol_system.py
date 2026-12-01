#!/usr/bin/env python3
"""集成节点（AI 系统核心）：有限状态机巡逻 + 目标检测反应。

状态机：
  PATROL  -> 依次前往航点（Nav2 目标）
          -> 检测到目标 -> REACT
  REACT   -> 暂停并上报（打印 + 记录），延时后回到 PATROL

展示"感知 -> 决策 -> 规划/控制"的 ROS 2 系统集成：
  - 感知：订阅 /detections（来自 perception 节点）
  - 规划/控制：nav2_simple_commander.BasicNavigator 发 Nav2 目标
  - 决策：本文件的有限状态机

用法：
  ros2 launch course_ugv patrol_system.launch.py
"""
import rclpy
import time
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from vision_msgs.msg import Detection2DArray
from nav2_simple_commander.commander import BasicNavigator

# 巡逻航点（map 坐标系下 x, y, yaw），lab06 要求学生自行测量/替换
WAYPOINTS = [
    (1.5, 0.0, 0.0),
    (1.5, 1.5, 1.57),
    (0.0, 1.5, 3.14),
    (0.0, 0.0, -1.57),
]
REACT_SECONDS = 3.0


def make_goal(x, y, yaw):
    goal = PoseStamped()
    goal.header.frame_id = 'map'
    goal.header.stamp = BasicNavigator().get_clock().now().to_msg() if False else rclpy.time.Time().to_msg()
    goal.pose.position.x = x
    goal.pose.position.y = y
    goal.pose.orientation.z = float(__import__('math').sin(yaw / 2.0))
    goal.pose.orientation.w = float(__import__('math').cos(yaw / 2.0))
    return goal


class PatrolFSM(Node):
    """用 BasicNavigator 自身作为节点，订阅检测、驱动状态机。"""

    def __init__(self):
        # BasicNavigator 本身就是一个 rclpy Node
        self.nav = BasicNavigator('patrol_system')
        self.nav.get_logger().info('等待 Nav2 激活...')
        self.nav.waitUntilNav2Active()
        self.detected = False
        self._reset_timer = None
        self.nav.create_subscription(
            Detection2DArray, '/detections', self._on_detect, 10)
        self.state = 'PATROL'
        self.idx = 0
        self.get_logger().info('巡逻系统启动')

    @property
    def get_logger(self):
        return self.nav.get_logger

    def _on_detect(self, msg: Detection2DArray):
        if len(msg.detections) > 0 and not self.detected:
            self.detected = True
            names = [d.results[0].hypothesis.class_id
                     for d in msg.detections if d.results]
            self.nav.get_logger().info(f'检测到目标: {names}')
            # 3 秒后清除检测标志，允许继续巡逻
            self._reset_timer = self.nav.create_timer(
                REACT_SECONDS, self._clear_detect)

    def _clear_detect(self):
        self.detected = False
        if self._reset_timer is not None:
            self._reset_timer.cancel()
            self._reset_timer = None

    def run(self):
        while rclpy.ok():
            if self.state == 'PATROL':
                x, y, yaw = WAYPOINTS[self.idx]
                self.nav.get_logger().info(
                    f'[PATROL] 前往航点 {self.idx+1}/{len(WAYPOINTS)}')
                self.nav.goToPose(make_goal(x, y, yaw))
                while not self.nav.isTaskComplete():
                    rclpy.spin_once(self.nav, timeout_sec=0.5)
                    if self.detected:
                        self.state = 'REACT'
                        self.nav.cancelTask()
                        break
                if self.state == 'PATROL' and self.nav.isTaskComplete():
                    self.idx = (self.idx + 1) % len(WAYPOINTS)
            elif self.state == 'REACT':
                self.nav.get_logger().info(
                    f'[REACT] 暂停 {REACT_SECONDS}s 并上报')
                # 上报：这里仅打印；可扩展为发布到话题 / 写日志 / 语音
                time.sleep(REACT_SECONDS)
                self.state = 'PATROL'


def main(args=None):
    rclpy.init(args=args)
    fsm = PatrolFSM()
    try:
        fsm.run()
    except KeyboardInterrupt:
        pass
    fsm.nav.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
