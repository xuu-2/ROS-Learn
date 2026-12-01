# Lab 02 — ROS 2 通信基础：话题 / 服务 / 动作（第 2 次课）

> 先 `source install/setup.bash`。预期输出为代表性内容。

## 本课定位

- **知识输入**：ROS 2 计算图；话题、服务、动作的选型；参数与 QoS；自定义接口（msg / srv）；launch 与多节点编排。
- **教师演示**：跑官方 talker/listener；用 `ros2 topic / node / interface / service` 系列命令观察系统。
- **课堂任务**：自写话题节点、调用服务、写最小动作、用 launch 一键起多节点。
- **项目挂载**：在骨架上确定各层之间用什么话题 / 服务交互，形成接口约定（写进小组 README）。

## 目标

理解 ROS 2 三种通信机制及选型依据，能自写发布者 / 订阅者节点，会调用服务与实现最小动作，会用 launch 编排。

## 前置

- 已完成 Lab 01，环境可运行。

---

### 步骤 1：体验发布/订阅（官方示例）

终端 A：
```bash
$ ros2 run demo_nodes_cpp talker
```
**预期输出**
```
[INFO] [talker]: Publishing: 'Hello World: 0'
[INFO] [talker]: Publishing: 'Hello World: 1'
...
```
终端 B（新开）：
```bash
$ ros2 run demo_nodes_cpp listener
```
**预期输出**
```
[INFO] [listener]: I heard: 'Hello World: 8'
...
```

### 步骤 2：写自己的发布者 `hello_ros.py`

在任意目录新建 `hello_ros.py`（先 `source` 过 ROS 环境）：

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class Greeter(Node):
    def __init__(self):
        super().__init__('greeter')
        self.pub = self.create_publisher(String, '/greet', 10)
        self.timer = self.create_timer(1.0, self.cb)
    def cb(self):
        msg = String()
        msg.data = 'hello from lab02'
        self.pub.publish(msg)
        self.get_logger().info('published /greet')

def main():
    rclpy.init()
    rclpy.spin(Greeter())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
运行：
```bash
$ python3 hello_ros.py
```
**预期输出**
```
[INFO] [greeter]: published /greet
...
```

### 步骤 3：在另一个终端查看消息

```bash
$ ros2 topic echo /greet
```
**预期输出**
```
data: hello from lab02
---
data: hello from lab02
---
```

### 步骤 4：用命令行"观察"系统

```bash
$ ros2 node list
$ ros2 topic info /greet
$ ros2 interface show std_msgs/msg/String
```
**预期输出**（依次）
```
/greeter
```
```
Type: std_msgs/msg/String
Publisher count: 1
Subscription count: 1
```
```
string data
```

### 步骤 5（必做变式）：调用一个服务

再开一个终端，先列出可用的加法服务并调用：

```bash
$ ros2 service list | grep add
$ ros2 service call /add_two_ints example_interfaces/srv/AddTwoInts "{a: 3, b: 4}"
```
**预期输出**（service call 终端）
```
response:
example_interfaces.srv.AddTwoInts_Response(sum=7)
```
> 变式要求：把 `hello_ros.py` 扩展一个订阅者，收到 `/greet` 消息后调用 `/add_two_ints`（用 `AsyncClient`），把"订阅计数 + 求和结果"打印出来。这就是一次完整的"订阅 → 服务请求"链。

### 步骤 6（必做变式）：写一个最小动作服务端

新建 `count_action.py`，实现一个每秒反馈一次、共算到目标项数的动作服务端（动作 = 带反馈的长时任务）：

```python
import rclpy, time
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

    def execute(self, goal):
        self.get_logger().info(f'收到目标: 算 {goal.order} 项')
        fb = Fibonacci.Feedback()
        result = Fibonacci.Result()
        seq = [0, 1]
        for i in range(2, goal.order):
            seq.append(seq[-1] + seq[-2])
            fb.sequence = seq
            goal.publish_feedback(fb)   # 边算边反馈
            time.sleep(1.0)
        result.sequence = seq
        goal.succeed()
        return result

def main():
    rclpy.init()
    node = CountServer()
    executor = MultiThreadedExecutor()   # 允许执行与反馈并行
    rclpy.spin(node, executor=executor)
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
另开终端发目标：
```bash
$ ros2 action send_goal /count example_interfaces/action/Fibonacci "{order: 8}" --feedback
```
**预期输出**（能看到反馈流，最后返回序列）
```
Feedback: sequence=[0, 1, 1, 2]
...
Result: sequence=[0, 1, 1, 2, 3, 5, 8, 13, 21]
```

### 步骤 7（选做）：写一个 launch 文件同时起 3 个节点

在 `hello_ros.py` 同目录新建 `greet.launch.py`，用 `launch_ros.actions.Node` 同时启动发布者、订阅者、动作服务端，再 `ros2 launch greet.launch.py` 一键启动。

---

## ✅ 检查点（当次课内提交）

1. `hello_ros.py` 及扩展订阅者源码。
2. `ros2 topic echo /greet` 截图 + `ros2 service call` 结果截图。
3. 动作服务端运行截图（含反馈）。
4. 简答：话题 / 服务 / 动作分别适合什么场景？各举一个巡检系统中的例子。

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5（话题 + 服务）通过，检查点 1、2、4 提交。
- **选做（进阶线）**：步骤 6 动作 + 步骤 7 launch；尝试自定义一个 `.srv` 接口（如 `QueryWaypoint.srv`）并编译验证。

## 🛠 常见问题

- **`ModuleNotFoundError: rclpy`** → 没 `source /opt/ros/humble/setup.bash`。
- **`ros2: command not found`** → ROS 2 未安装或未 source。
- 节点已运行但 `ros2 topic echo` 没内容 → 确认话题名拼写一致（`/greet`）。
- **`example_interfaces` 找不到** → Humble 桌面版自带该包，通常是漏了 `source /opt/ros/humble/setup.bash`。
