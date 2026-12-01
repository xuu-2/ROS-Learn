# 实验 01–10 重跑说明

在 Ubuntu 22.04 / ROS 2 Humble 中执行。先阅读仓库根 README 的已完成范围与实验限制。所有实验会在 submission 下更新当前结果；需要保留本次数据时，请先备份该目录。

## 依赖与构建

~~~bash
cd ~/ai-unmanned-systems-course
source /opt/ros/humble/setup.bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r tools/labs/requirements.txt
PYTHONNOUSERSITE=1 colcon build --symlink-install --build-base .lab_build --install-base .lab_install
source .lab_install/setup.bash
export TURTLEBOT3_MODEL=waffle_pi
~~~

已安装系统 ROS 软件包：turtlebot3_gazebo、nav2_bringup、nav2_simple_commander、slam_toolbox、gazebo_ros、vision_msgs、cv_bridge、tf2_tools。正常加载 ROS 环境后再使用虚拟环境 Python。虚拟环境隔离 NumPy/OpenCV，避免改变其他 Python 项目。

下载 YOLO 权重到工作区根目录；模型来自 Ultralytics 官方发布，未放进 Git：
~~~bash
curl -L --fail https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt -o yolov8n.pt
curl -L --fail https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s.pt -o yolov8s.pt
~~~

## 实验 01–03

~~~bash
.venv/bin/python tools/labs/verify_lab02.py
ros2 launch course_ugv sim.launch.py
# 另开终端，source 环境：
ros2 run teleop_twist_keyboard teleop_twist_keyboard
ros2 run tf2_tools view_frames
~~~

原来的 hello_ros.py、count_action.py 来自用户现有文件；greet_subscriber.py 为补做的异步服务链。verify_lab02.py 会管理并停止它自己创建的四个进程。

## 实验 04

先打开编码器专用仿真，单独用端口 11346 和 ROS domain 41，避免与默认仿真串话题：
~~~bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=41
export GAZEBO_MASTER_URI=http://localhost:11346
export GAZEBO_MODEL_PATH=/opt/ros/humble/share/turtlebot3_gazebo/models
PYTHONNOUSERSITE=1 ros2 launch gazebo_ros gzserver.launch.py world:=$PWD/src/course_ugv/worlds/odometry.world
# 另开终端，source ROS，然后：
ROS_DOMAIN_ID=41 .venv/bin/python tools/labs/square_odometry.py
~~~

默认 domain 的正常仿真中，可分别运行：
~~~bash
.venv/bin/python tools/labs/tf_broadcaster.py
.venv/bin/python tools/labs/tf_listener.py
.venv/bin/python tools/labs/filter_signal.py
~~~

## 实验 05–08

已有地图位于 maps/。启动保存地图模式（不是 SLAM）：
~~~bash
ros2 launch course_ugv evaluation.launch.py map:=$PWD/maps/map.yaml
# 另一个终端，同样 source ROS：
.venv/bin/python tools/labs/nav_batch.py --groups ABH
.venv/bin/python tools/labs/relocalization.py
.venv/bin/python tools/labs/record_navigation.py
~~~

一次只执行一个会移动机器人的脚本，避免速度指令互相覆盖。nav_batch.py 的 A/B 各跑三轮，H 跑一轮较高粒子数实验；每次开始都会复位机器人并给初始位姿。采用仿真时间，保存失败和真实动作状态。复位 Gazebo 模型只是重复实验的起点准备，不是自主导航的运动方式。

想重新建图时，停止导航仿真后再启动原来的 slam.launch.py：
~~~bash
ros2 launch course_ugv slam.launch.py
ros2 run nav2_map_server map_saver_cli -f maps/map
~~~

slam.launch.py 自带的 RViz 配置仍是用户的原配置；建图时需要手动启用 Map 显示并按需设 Fixed Frame 为 map。

## 实验 09–10

保持 evaluation.launch.py 仿真运行：
~~~bash
.venv/bin/python tools/labs/verify_camera.py
~~~

该脚本只删除/替换它自己生成的 lab09_green_target 或 lab09_blue_target，创建蓝色无碰撞目标，保存相机/分割结果，并验证 Gazebo 相机的真实 YOLO ROS 输出。

参考图对比：
~~~bash
.venv/bin/python tools/labs/yolo_case.py yolov8n.pt 0.3
.venv/bin/python tools/labs/yolo_case.py yolov8n.pt 0.5
.venv/bin/python tools/labs/yolo_case.py yolov8n.pt 0.7
.venv/bin/python tools/labs/yolo_case.py yolov8s.pt 0.5
~~~

输入为 submission/data/bus.jpg，在 /lab10/reference_image 回放；不要将它与 /camera/image_raw 的 Gazebo 场景混为一谈。可另外用参数化启动文件：
~~~bash
ros2 launch course_ugv perception.launch.py model:=$PWD/yolov8n.pt conf:=0.5 image_topic:=/camera/image_raw
~~~

注意该 launch 自带一套 Gazebo，因此使用它前需停止另一套同端口仿真。

## 重新汇总

已有原始 CSV/JSON 完整时：
~~~bash
.venv/bin/python tools/labs/make_report.py
.venv/bin/python tools/labs/validate_submission.py
~~~

make_report.py 从数据生成图表与根 README；不生成/伪造运行结果。原有六张截图保存在 submission/evidence/original。程序生成的图表、真实 ROS 图像输出、窗口截图在 README 中分别标明来源。真实相机标定见 submission/CAMERA_CALIBRATION_TODO.md。
