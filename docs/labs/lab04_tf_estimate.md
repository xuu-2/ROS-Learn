# Lab 04 — 传感器与坐标变换：TF2 与里程计（第 4 次课 · 新增）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：激光 / IMU / 相机的工作原理与噪声特性；TF2 深入（静态与动态变换、多坐标系链）；四元数与欧拉角；里程计漂移的成因；卡尔曼滤波的直觉。
- **教师演示**：广播一个虚拟传感器坐标系，用监听器打印它与底盘的相对位姿；对比里程计与真值画出漂移曲线。
- **课堂任务**：写 TF 广播/监听节点；统计里程计累积误差；用一维滤波抑制噪声。
- **项目挂载**：确定项目传感器方案；用 `ros2 bag record` 录制一段数据并验证可回放。

## 目标

掌握 TF2 的广播 / 监听 / 坐标系查询；能量化里程计漂移，并用简单滤波抑制噪声。

## 前置

- 已完成 Lab 03（会看 TF 树、知道 `/odom` 的含义）。

---

### 步骤 1：用命令行查询坐标系变换

启动基础仿真（`ros2 launch course_ugv sim.launch.py`），另开终端：

```bash
$ ros2 run tf2_ros tf2_echo base_footprint base_scan
```
**预期输出**（持续刷新）
```
At time 1234.567
- Translation: [0.000, 0.000, 0.144]
- Rotation: in Quaternion [0.0, 0.0, 0.0, 1.0]
            in RPY (radian) [0.0, -0.0, 0.0]
```
> 问题：为什么雷达装在底盘上方 0.144 m？去 `turtlebot3_waffle_pi.urdf.xacro` 里找到对应 joint 验证。

### 步骤 2（必做）：写一个 TF 广播器

新建 `tf_broadcaster.py`，向 TF 树广播一个虚拟传感器坐标系 `my_sensor`（位于底盘前上方 0.2 m、前倾 15°）：

```python
import rclpy
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster
from geometry_msgs.msg import TransformStamped
from tf_transformations import quaternion_from_euler

class VirtualSensorTF(Node):
    def __init__(self):
        super().__init__('virtual_sensor_tf')
        self.br = StaticTransformBroadcaster(self)
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'base_footprint'
        t.child_frame_id = 'my_sensor'
        t.transform.translation.x = 0.2
        t.transform.translation.z = 0.15
        q = quaternion_from_euler(0.0, 0.26, 0.0)   # 前倾 15°
        t.transform.rotation.x, t.transform.rotation.y = q[0], q[1]
        t.transform.rotation.z, t.transform.rotation.w = q[2], q[3]
        self.br.sendTransform(t)
        self.get_logger().info('已广播 my_sensor 坐标系')

def main():
    rclpy.init()
    rclpy.spin(VirtualSensorTF())
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
运行后用步骤 1 的命令验证：
```bash
$ ros2 run tf2_ros tf2_echo base_footprint my_sensor
```

### 步骤 3（必做）：写一个 TF 监听器

新建 `tf_listener.py`，每秒查询一次 `my_sensor` 相对 `odom` 的位姿并打印：

```python
import rclpy
from rclpy.node import Node
from tf2_ros import Buffer, TransformListener

class TFWatcher(Node):
    def __init__(self):
        super().__init__('tf_watcher')
        self.buf = Buffer()
        self.tl = TransformListener(self.buf, self)
        self.timer = self.create_timer(1.0, self.tick)

    def tick(self):
        try:
            t = self.buf.lookup_transform('odom', 'my_sensor', rclpy.time.Time())
            tr = t.transform.translation
            self.get_logger().info(
                f'my_sensor in odom: x={tr.x:.2f} y={tr.y:.2f} z={tr.z:.2f}')
        except Exception as e:
            self.get_logger().warn(f'查询失败: {e}')

def main():
    rclpy.init()
    rclpy.spin(TFWatcher())
    rclpy.shutdown()
```
> 变式：遥控机器人移动（参照 Lab 03），观察 `my_sensor in odom` 随运动变化——`odom → base` 是**动态**变换，而 `base → my_sensor` 是**静态**变换，体会二者区别。

### 步骤 4（必做）：量化里程计漂移（方形轨迹实验）

1. 在 Gazebo 中记下机器人起始位置（可从 Gazebo 界面或 `/odom` 读出）。
2. 用遥控沿一个约 `2m × 2m` 的方形走一圈回到起点（不借助 RViz 辅助，只用 `/odom` 数字）。
3. 记录终点 `/odom` 位置 `(x_end, y_end)` 与真实回到的起点之差。
4. 重复 3 次，填表：

| 轮次 | 里程计终点 | 真实终点 | 位置误差 (m) | 朝向误差 (°) |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |

> 结论要点：误差是否随里程**累积**？这就是为什么纯里程计不能长距离导航，需要 SLAM / AMCL 来校正——为 Lab 05、06 埋下伏笔。

### 步骤 5（必做变式）：一维滤波抑制噪声

对任一带噪声的一维信号（如 `/odom` 的 `twist.linear.x`，或随机生成的含高斯噪声数据）实现互补滤波或一维卡尔曼，画原始 vs 滤波曲线（matplotlib）：

```python
# 互补滤波核心两行
alpha = 0.9
x_f = alpha * (x_f + x_raw - x_prev_raw) + (1 - alpha) * x_raw
```
**预期**：滤波曲线明显更平滑，且延迟可接受。

### 步骤 6（选做）：录制与回放

```bash
$ ros2 bag record /odom /scan -d 20 -o test_bag
$ ros2 bag play test_bag
```
回放时用 Lab 02 的订阅脚本收 `/odom`，验证 bag 可复用。

---

## ✅ 检查点（当次课内提交）

1. `tf_broadcaster.py` 与 `tf_listener.py` 源码 + 运行截图。
2. 里程计漂移误差表（3 轮数据）。
3. 原始 vs 滤波对比曲线图。

## 🎯 最低完成线与进阶线

- **必做**：步骤 2–5，检查点 1–3 提交。
- **选做（进阶线）**：对比 IMU 姿角与四元数换算，手写一个四元数 ↔ 欧拉角转换并验证；把漂移实验改成"走 10 m 直线"再统计一次，比较误差率。

## 🛠 常见问题

- **`tf2_echo` 报 "Invalid frame"** → 该坐标系不存在，先 `view_frames` 确认 TF 树；或仿真还没启动完。
- **`tf_transformations` 没装** → `pip3 install transforms3d`，并 `sudo apt install ros-humble-tf-transformations`。
- **监听器查不到 `odom → my_sensor`** → 两帧之间没有连通链路：确认 `my_sensor` 挂在 `base_footprint` 下且机器人已发布 `odom → base`。
- **漂移实验误差为 0** → 太理想，多半是把 RViz 位姿当成了真值；真值请以 Gazebo 中模型实际位置为准。
