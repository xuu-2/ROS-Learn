# 实验11–16重跑说明

平台：Ubuntu22.04、ROS2 Humble、Gazebo Classic11。已有环境可直接从构建步骤开始。

首次复现时先将仓库克隆到 ~/ai-unmanned-systems-course；已有目录则直接使用。所有命令均在仓库根目录执行。首次安装依赖可能超过30分钟，未声称第三方冷环境限时复现已通过。

## 依赖

~~~bash
sudo apt install ros-humble-turtlebot3-gazebo ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-slam-toolbox ros-humble-cv-bridge ros-humble-vision-msgs ros-humble-tf2-tools graphviz python3-venv
source /opt/ros/humble/setup.bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r tools/labs/requirements.txt
~~~

使用系统 ROS 接口和虚拟环境 NumPy1/OpenCV4，避免 NumPy2 的 cv_bridge ABI 问题。py-trees2.6.0为此次验证版本，imageio-ffmpeg0.6.0仅在重新编码视频时使用。无须API密钥。默认颜色感知不下载模型；YOLO支线仍需按早期重跑说明下载权重。

## 构建与一键启动

~~~bash
cd ~/ai-unmanned-systems-course
source /opt/ros/humble/setup.bash
PYTHONNOUSERSITE=1 colcon build --symlink-install --build-base .lab_build --install-base .lab_install
source .lab_install/setup.bash
ros2 launch course_ugv inspection.launch.py python:=$PWD/.venv/bin/python mode:=fsm demo_target:=true
~~~

BT版把 mode:=fsm 改为 mode:=bt。不要同时运行两个导航栈或两套决策，以免抢占目标。默认地图随功能包安装，参数来自 inspection_enhanced.yaml，AMCL默认初始位姿为(-2,-0.5,0)。启动后可在RViz用2D Goal Pose演示手动导航，但需停止巡逻决策，避免自动任务覆盖手动目标。

向摄像头视野加入蓝色测试目标（另开终端并source ROS）：
~~~bash
ros2 run gazebo_ros spawn_entity.py -entity final_blue_target -file "$PWD/src/course_ugv/worlds/blue_target.sdf" -x -0.9 -y -0.5 -z 0.35 -timeout 120
~~~

该目标只用于视觉验证，不带碰撞体。若显示“实体已存在”，沿用已有目标即可。当前蓝色模块发布blue_target类别，YOLO支线识别COCO类别，不能混为一谈。

兼容入口 patrol_system.launch.py 和 park_patrol.launch.py 均转到此经过验证的保存地图管线。要切换自定义园区场景，需要先另建对应地图并配置航点，不使用官方地图假装园区定位。

## 全套量化运行

先停止上一套一键系统，单独启动仿真/Nav2（不启动任何决策）：
~~~bash
ros2 launch course_ugv evaluation.launch.py map:=$PWD/maps/map.yaml gui:=false rviz:=false
# 另一个终端，source ROS及.lab_install后：
.venv/bin/python tools/labs/run_final_integration.py
~~~

默认基线/消融各三轮，BT一轮；如果调试时某阶段失败，可单独重跑BT或增强版：
~~~bash
.venv/bin/python tools/labs/run_final_integration.py --bt-only
.venv/bin/python tools/labs/run_final_integration.py --enhanced-only
.venv/bin/python tools/labs/run_fault_trials.py
.venv/bin/python tools/labs/verify_tracker.py
~~~

这些脚本会真实复位机器人、执行航点、插入/删除自己创建的 final_blue_target，并保存真实动作状态。只有status=4计成功。实验会覆盖同名当前结果，需要留存之前数据时先备份 submission/final。

原始全量录包超过普通Git文件限制，留在本机且被.gitignore排除；公开精简包为 replay_sample，保留约1Hz原始图像和其他完整话题。回放请使用独立ROS domain，避免向正在运行的机器人注入重复数据：
~~~bash
ROS_DOMAIN_ID=43 ros2 bag play submission/final/data/replay_sample --clock 20
ROS_DOMAIN_ID=43 .venv/bin/python tools/labs/verify_replay.py
~~~

第二条是自动验证，它自行启动回放，不应和第一条同时执行。保存的27帧评测图是原相机与跟踪消息按header.stamp精确匹配，人工标签在 paired_manual_labels.json。不要使用未经同步的调试快照代替它们。

跟踪复测及自定义场景验证：
~~~bash
.venv/bin/python tools/labs/retest_camera_tracking.py
ROS_DOMAIN_ID=42 .venv/bin/python tools/labs/validate_custom_worlds.py
~~~

自定义场景脚本自己使用Gazebo端口11347和独立domain，启动及停止它自己的实例。它验证场景加载、生成、相机、雷达和里程计，不冒充园区导航指标。

## 重新汇总与检查

~~~bash
.venv/bin/python tools/labs/make_final_report.py
.venv/bin/python tools/labs/validate_final_submission.py
~~~

make_final_report读取已有记录绘图和生成技术报告，不制造实验结果。[实验 09 的实拍标定](../lab09-calibration/README.md) 单独归档。个人反思和互评需由参与者确认。

原始视频是实时ROS监控渲染，5帧/仿真秒，含FSM/BT运行段；最终视频inspection_demo.mp4为H.264。相关原始事件和真实机器人轨迹均可检查。
