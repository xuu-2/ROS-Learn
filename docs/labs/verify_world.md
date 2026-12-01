# 自定义世界 / 话题真实验证与回填（verify_world.md）

> 本文件用于把 `worlds/course_world.sdf` 和机器人话题在**有 ROS 2 + Gazebo 的实验室机器**上跑通，并把真实输出回填到 lab 教程。
> 说明：本仓库作者环境无 ROS/Gazebo/WSL/Docker 且出网受限，**以下命令未实跑**；请在 Lab 机器执行后把输出贴回本页表格与 lab03/lab12。

## 方法 A：验证自定义 world 能加载（Gazebo 话题）
```bash
$ source /opt/ros/${ROS_DISTRO}/setup.bash
$ export TURTLEBOT3_MODEL=waffle_pi
$ gz sim $(ros2 pkg prefix course_ugv)/share/course_ugv/worlds/course_world.sdf -r -s
# 另开终端
$ gz topic -l
```
- 成功信号：列出 `/world/course_world/...` 等话题；终端无 `ERROR`/`Exception`。
- 该 world 已改为**内联地面**，完全离线，不依赖 `fuel.gazebosim.org`。

## 方法 B：验证机器人话题（用已验证的 sim.launch.py）
机器人话题由 TurtleBot3 提供，与 world 无关；用官方场景验证即等同课程声明：
```bash
$ ros2 launch course_ugv sim.launch.py
# 另开终端
$ ros2 topic list
```
- 成功信号：`/cmd_vel /odom /scan /camera/image_raw /robot_description /tf /tf_static` 等都在。

## 方法 C（进阶）：在 course_world 中放 TurtleBot3
```bash
$ ros2 launch ros_gz_sim gz_sim.launch.py \
    world:=$(ros2 pkg prefix course_ugv)/share/course_ugv/worlds/course_world.sdf
# 另开终端：把 TB3 的 SDF spawn 进该 world（见 turtlebot3_gazebo 文档）
```
- 目标：在自定义场景里也能拿到方法 B 的全部机器人话题。待实测。

## 一键脚本
`tools/verify_world.sh` 自动执行 A+B，把结果写入 `verify_out/gz_topics.txt` 与 `verify_out/ros_topics.txt`：
```bash
$ bash tools/verify_world.sh
```

## 回填表格（把真实输出贴这里）
| 检查项 | 预期信号 | 实测结果 |
|---|---|---|
| world 加载 (A) | `gz topic -l` 含 `/world/course_world/...` 且无 ERROR | <在此填入> |
| 机器人话题 (B) | `ros2 topic list` 含 `/cmd_vel /odom /scan /camera/image_raw /tf` | <在此填入> |
| 自定义 world+TB3 (C) | 同 B 且场景为 course_world | <在此填入> |

填好后，把关键几行复制回 `docs/labs/lab03_sim.md` 步骤 7 与 `docs/labs/lab12_integration.md` 顶部「实测备注」处。
