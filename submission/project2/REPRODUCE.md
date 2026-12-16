# 题目二复现与现场演示

全部 Linux 命令在 **WSL Ubuntu 22.04 的 Bash 终端**运行。先用 Ctrl+C 停止以前的 Gazebo、SLAM、Nav2、巡检进程，避免两个系统同时发布速度或争用 Gazebo 端口。

## 一条命令演示

本机已编译时，在 WSL Ubuntu 终端运行以下命令。Gazebo、RViz 和中文控制台将同时启动。等待“已就绪”和相机画面出现后再点击执行。按 Ctrl+C 结束整套演示。

~~~bash
bash ~/ai-unmanned-systems-course/tools/labs/run_semantic.sh all
~~~

本机启动时约 35 秒后出现小车，随后 Nav2 激活。首次加载时日志可能提示 GLSL 链接错误。本机实际窗口仍显示地图、小车、激光和相机画面，左侧 Global Status 显示 OK。

![本机一键启动后的 RViz 窗口](evidence/rviz_startup.png)

## 分开启动仿真与控制台

```bash
cd ~/ai-unmanned-systems-course
source /opt/ros/humble/setup.bash
PYTHONNOUSERSITE=1 colcon build --symlink-install --build-base .lab_build --install-base .lab_install
bash tools/labs/run_semantic.sh demo
```

Gazebo、RViz 启动后等约 40 秒。新开第二个 WSL 终端：

```bash
cd ~/ai-unmanned-systems-course
bash tools/labs/run_semantic.sh console
```

控制台输入“请前往那个饮料瓶。”，点击执行；也支持“请开到座椅前面。”“请到工作人员身边。”。等待 SUCCEEDED 或 FAILED 后再发下一条。红色按钮可随时取消。场景内的物体是照片地标板，目标在预置语义地图中。

如只需后台测试，第一条启动命令把 demo 换成 headless。RViz 选择 Fixed Frame=map，RobotModel 的 Description Topic=/robot_description；一键启动已经运行 robot_state_publisher 与默认 AMCL 初值，无须再启动另一套小车。

## 命令行发指令

```bash
cd ~/ai-unmanned-systems-course
source /opt/ros/humble/setup.bash
source .lab_install/setup.bash
ros2 topic pub --once /semantic/command std_msgs/msg/String "{data: '请前往那个饮料瓶。'}"
# 观察最终结果
ros2 topic echo /semantic/report
# 另一个终端紧急取消
ros2 topic pub --once /semantic/cancel std_msgs/msg/Empty '{}'
```

若模型未加载，检查 /semantic/model_status 和终端错误；若 Nav2 未激活会拒绝进入运动阶段。端到端时延包含模型推理、导航与视觉调整的墙钟时间。

## 新机器安装

先按 [课程环境说明](../../docs/setup.md) 安装 ROS Humble、TurtleBot3、Gazebo Classic 与 Nav2。额外系统依赖：

```bash
sudo apt install python3-venv python3-pyqt5 ros-humble-cv-bridge ros-humble-vision-msgs ros-humble-gazebo-ros-pkgs ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-turtlebot3-gazebo
cd ~/ai-unmanned-systems-course
python3 -m venv --system-site-packages .semantic_venv
.semantic_venv/bin/python -m pip install -r tools/labs/requirements-semantic.txt
python3 tools/labs/download_semantic_model.py --model-dir "$PWD/.semantic_models/qwen2.5-0.5b"
.semantic_venv/bin/python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
source /opt/ros/humble/setup.bash
PYTHONNOUSERSITE=1 colcon build --symlink-install --build-base .lab_build --install-base .lab_install
```

下载 Qwen 权重约 988 MB，下载脚本固定 revision 并校验 LFS SHA256。权重、虚拟环境不进入 Git；三张纹理及地图已经随源码提供，无须重新下载 COCO 数据集。实测环境见 [environment_freeze.txt](data/environment_freeze.txt)。本机用现有 Torch 的 CPU 路径运行；无需升级显卡驱动。若其他机器无法取得相同 Torch 版本，替换环境后应重跑评估，原数值不可直接沿用。

控制台中文字体在本机加载 Windows 微软雅黑。其他系统可安装中文字体；量化数据与导航不依赖显示字体。

## 重新采集指标

保持 headless 系统运行，每次只启动一个评估程序：

```bash
source /opt/ros/humble/setup.bash
source .lab_install/setup.bash
.semantic_venv/bin/python tools/labs/evaluate_semantic_language.py
.semantic_venv/bin/python tools/labs/evaluate_semantic_navigation.py --repeats 3 --tag my_run --video
.semantic_venv/bin/python tools/labs/verify_semantic_guards.py
```

导航脚本只在每次任务开始前复位到相同起点；任务期间由 Nav2 与视觉控制真实驱动，复位不计成功。默认评估会写同名结果，需保留旧数据时先复制或使用新 tag。语言集包含 5 条提示示例以外的 15 条测试指令；测试规模较小。

评估画面是从实时 ROS 相机、真值轨迹、指令与状态合成的监控视频，不冒充桌面录屏。原始 AVI 不加入 Git；成片的转换脚本见 tools/labs/make_semantic_report.py。

## 常见问题

- 找不到小车：检查 spawn_entity 日志，先确认只运行一套 gzserver；RViz 的 TF 与 RobotModel 加载可能晚于地图。
- 小车停在接近点：Nav2 成功后仍须新鲜 YOLO 目标与激光数据；视觉确认超时会标记失败，不能只看地图已到达。
- 椅子不识别：使用仓库提供的修订照片；原照片和不同视角确实出现过漏检，失败记录保留在 pilot.json。
- 网络下载失败：给 WSL 设置实际可达的 HTTP(S) 代理，或在 Windows 用下载脚本保存到 WSL 目录；不要将代理账号或密钥提交到 Git。

视频说明：监控帧连续采样并按5fps编码；采样间隔受系统负载影响，播放时长不能当任务墙钟时间。量化时延采用独立遥测日志。
