import rclpy
import time
from rclpy.node import Node
from rclpy.action import ActionServer
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from example_interfaces.action import Fibonacci

class CountServer(Node):
    def __init__(self):
        super().__init__('count_server')
        self._as = ActionServer(
            self, Fibonacci, 'count', self.execute,
            callback_group=ReentrantCallbackGroup())

    def execute(self, goal_handle):
        req = goal_handle.request
        self.get_logger().info(f'收到目标: 算 {req.order} 项')
        
        fb = Fibonacci.Feedback()
        result = Fibonacci.Result()
        seq = [0, 1]

        for i in range(2, req.order):
            seq.append(seq[-1] + seq[-2])
            fb.sequence = seq   # example_interfaces反馈字段是 sequence！
            goal_handle.publish_feedback(fb)
            time.sleep(1.0)

        result.sequence = seq
        goal_handle.succeed()
        return result

def main():
    rclpy.init()
    node = CountServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    executor.spin()
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
