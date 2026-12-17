# ROS 2 无人系统课程 · 实验 01–16

在下表点击实验名称可直接跳到对应的运行截图和结果。期末大作业题目二单独放在[视觉语义导航分支](https://github.com/xuu-2/ROS-Learn/tree/project2-semantic-navigation)。

[课程实验要求](docs/labs) · [实验 09 实拍标定](submission/lab09-calibration/README.md) · [实验 11–16 巡检详报](submission/final/README.md) · [巡检演示视频](submission/final/evidence/inspection_demo.mp4)

实验环境为 WSL 2、Ubuntu 22.04、ROS 2 Humble、Gazebo Classic 11.10.2 和 TurtleBot3 Waffle Pi。实验 01–10 于 2026-12-01 补跑整理，实验 09 的笔记本相机标定于 2026-12-17 完成。

## 提交检查索引

| 实验 | 实验内容 | 原始材料 |
| --- | --- | --- |
| [01 环境](#lab-01) | 重新编译，验证话题、Gazebo 与 RViz | [日志](submission/logs/lab01_environment.log) |
| [02 通信](#lab-02) | 发布/订阅、异步服务链、动作反馈及成功结果 | [验证脚本](tools/labs/verify_lab02.py) |
| [03 仿真与 TF](#lab-03) | 仿真运动、重生成并标注 TF 树 | [TF 图](submission/evidence/lab03_tf_tree.png) |
| [04 TF 与里程计](#lab-04) | 广播/监听、方形轨迹 3 轮、一维滤波 | [漂移 CSV](submission/data/lab04_drift.csv) |
| [05 SLAM](#lab-05) | 原有地图归档，并用于定位导航实测 | [地图 YAML](maps/map.yaml) |
| [06 AMCL](#lab-06) | 五点误差、两组粒子数、错误初值重定位 | [指标](submission/data/lab06_summary.json) |
| [07 Nav2](#lab-07) | 四航点自主到达、命令行动作、导航短录屏 | [结果](submission/data/lab07_navigation.csv) |
| [08 调参](#lab-08) | A/B 各三轮，共 24 次目标 | [汇总](submission/data/lab08_summary.json) |
| [09 视觉](#lab-09) | 蓝色目标分割、中心坐标、仿真内参、[实拍标定](submission/lab09-calibration/README.md) | [内参](submission/data/camera_info.json) |
| [10 YOLO](#lab-10) | 三阈值、两模型、实际 ROS 检测消息与频率 | [消息](submission/data/lab10_yolov8s_0.5.json) |
| [11 目标跟踪](#lab-11) | 27 帧配对，比较两种确认策略 | [逐帧复测](submission/final/data/camera_retest.json) |
| [12 状态机巡检](#lab-12) | 停车上报、恢复原航点、返航 | [上报记录](submission/final/data/reports.csv) |
| [13 行为树](#lab-13) | 异常优先、巡逻与返航 | [树结构](submission/final/evidence/bt_structure.png) |
| [14 系统集成](#lab-14) | 8 次端到端巡检，完成 32 个航点 | [任务记录](submission/final/data/mission_metrics.json) |
| [15 系统评估](#lab-15) | 各三轮对照、故障恢复、数据回放 | [对照数据](submission/final/data/baseline_ablation.json) |
| [16 演示与答辩](#lab-16) | 巡检视频、技术报告和答辩讲稿 | [演示视频](submission/final/evidence/inspection_demo.mp4) |

<a id="lab-01"></a>

## Lab 01 · 环境搭建与验证

[编译成功日志](submission/logs/build.log) · [话题列表](submission/logs/lab01_topics.log) · [节点列表](submission/logs/lab01_nodes.log)。

![本次实际运行的 Gazebo 仿真](submission/evidence/lab01_gazebo.jpg)
![原有话题列表截图](submission/evidence/original/provided-1.png)

无人系统的感知层获取相机/激光信息，决策层安排巡检任务，规划层生成路径，控制层执行底盘速度指令。

<a id="lab-02"></a>

## Lab 02 · 话题、服务、动作

源码：[发布者](tools/labs/hello_ros.py) · [异步订阅者](tools/labs/greet_subscriber.py) · [动作服务端](tools/labs/count_action.py)。

本次实际运行 /greet → 订阅计数 → /add_two_ints 异步服务链。3+4=7，见 [服务调用日志](submission/logs/lab02_service.log) 和 [订阅计数日志](submission/logs/lab02_subscriber.log)。
order=8 的动作返回 [0,1,1,2,3,5,8,13]，状态 SUCCEEDED，见 [完整反馈](submission/logs/lab02_action.log)。课程预期示例多列一项 21，此处按实际代码的八项结果记录。

![原有发布者运行截图](submission/evidence/original/provided-4.png)
![原有订阅截图](submission/evidence/original/provided-5.png)
![原有节点、话题与接口查询截图](submission/evidence/original/provided-6.png)
![原有动作反馈截图；本次成功结果另附日志](submission/evidence/original/provided-3.png)

话题适合持续传图像/里程计；服务适合单次状态查询；动作适合带反馈、可取消的长时导航任务。

<a id="lab-03"></a>

## Lab 03 · 仿真、机器人模型与 TF

![原有 Gazebo 激光显示截图](submission/evidence/original/provided-2.png)
![从实际 TF 拓扑生成的标注图](submission/evidence/lab03_tf_tree.png)

[view_frames 日志](submission/logs/lab03_frames.log) · [原始图文件](submission/data/frames_2026-12-01_11.39.39.gv)。

标注的两条链：map → odom → base_footprint → base_link → base_scan；map → odom → base_footprint → base_link → camera_link → camera_rgb_frame → camera_rgb_optical_frame。蓝色为底盘/激光，绿色为相机，橙色为自定义传感器。

odom 是连续局部参考系；base_link 固定在机体上，随机器人运动。/cmd_vel 是速度命令，/odom 是位姿/速度估计。本次默认仿真的 /odom 来自世界真值；实验 04 单独切到编码器模式。运动由程序向相同速度接口发指令并由 Nav2 驱动，未另补录人工键盘按键过程。

<a id="lab-04"></a>

## Lab 04 · TF2、里程计与滤波

[广播器](tools/labs/tf_broadcaster.py) · [监听器](tools/labs/tf_listener.py) · [广播日志](submission/logs/lab04_tf_broadcaster.log) · [监听日志](submission/logs/lab04_tf_listener.log)。

my_sensor 位于 base_footprint 前方 0.20 m、上方 0.15 m，俯仰 15°。底盘到传感器为静态变换；odom 到底盘为动态变换，监听日志可见坐标随运动改变。

为避免把理想世界位姿当成编码器里程计，另建 [空场地](src/course_ugv/worlds/odometry.world)，设 odometry_source=0，隔离在 ROS domain 41。每边按编码器累计约 2 m、转角约 90°，连续三圈，真值来自 /gazebo/model_states，两条轨迹先转换到各自起始参考系。

| 轮次 | 累计名义里程/m | 里程计终点/m | 真实终点/m | 位置误差/m | 朝向误差/° |
| --- | --- | --- | --- | --- | --- |
| 1 | 8 | (0.296,-0.250) | (0.287,-0.249) | 0.009 | 0.859 |
| 2 | 16 | (0.646,-0.406) | (0.608,-0.402) | 0.038 | 2.201 |
| 3 | 24 | (1.024,-0.455) | (0.947,-0.462) | 0.078 | 3.772 |

![三轮实测轨迹与漂移误差](submission/evidence/lab04_drift.png)
![合成高斯噪声与一维卡尔曼滤波](submission/evidence/lab04_filter.png)

[轨迹源码](tools/labs/square_odometry.py) · [漂移 CSV](submission/data/lab04_drift.csv) · [滤波源码](tools/labs/filter_signal.py) · [滤波 CSV](submission/data/lab04_filter.csv)。

漂移按**估计终点与真实终点之差**计算，不能把“未精确回到起点”的控制误差全当漂移。轮速加减速、转弯惯性使轨迹闭合不完美。三轮中估计与真值之差随累计里程增加。
滤波使用手册允许的固定种子 42 合成噪声，**不是实测传感器噪声**；原始 RMSE 0.02854 m/s，滤波后 0.01365 m/s。

插件默认世界位姿及编码器取值可核对 [Gazebo ROS 官方源码](https://github.com/ros-simulation/gazebo_ros_pkgs/blob/ros2/gazebo_plugins/src/gazebo_ros_diff_drive.cpp)。

<a id="lab-05"></a>

## Lab 05 · SLAM 地图保存

此前家目录中的地图已归档为 [map.pgm](maps/map.pgm) 与 [map.yaml](maps/map.yaml)，未覆盖原文件。本次用它成功完成 AMCL 和 Nav2；未伪造此前手动建图或回环录像。

分辨率 0.05 m/像素，尺寸 112×120，原点 [-2.99, -3.24, 0]。

![此前保存的地图，直接从 PGM 导出显示](submission/evidence/map_original.png)

闭环把重访区域的新旧观测联系起来，减少累计漂移引起的地图错位、重影；实际建图应低速、避免急转并覆盖已走区域。

<a id="lab-06"></a>

## Lab 06 · AMCL 定位与重定位

固定地图、起点与航点；两个粒子范围各采样五个实际位置。真值来自 Gazebo，估计来自 /amcl_pose。P95 用百分位数计算，同时给出最大值；五点样本量有限。

| 组别 | 粒子范围 | 均值/m | P95/m | 最大/m |
| --- | --- | --- | --- | --- |
| A | 500–2000 | 0.063 | 0.152 | 0.171 |
| H | 500–5000 | 0.057 | 0.135 | 0.157 |

[五点明细 A](submission/data/lab06_A.csv) · [五点明细 H](submission/data/lab06_H.csv)。

![实测粒子云：分散、收敛、错误初值与重定位](submission/evidence/lab06_particles.png)

上图是保存真实粒子云后绘制的数据图。本机 /particle_cloud 类型为 nav2_msgs/ParticleCloud，RViz 使用 nav2_rviz_plugins/ParticleCloud，不能直接套课程示例的 PoseArray。

| 阶段 | 位置误差/m | 朝向误差/° |
| --- | --- | --- |
| correct_initial | 0.054 | 1.419 |
| wrong_initial | 0.672 | 26.945 |
| after_two_turns | 0.025 | 0.066 |

错误初值设为 (-1.4,-0.2,0.5 rad)，真值约 (-2,-0.5,0)。转两圈后重新收敛。[原始记录](submission/data/lab06_relocalization.csv)。

AMCL 用激光扫描与地图的一致性给粒子赋权、重采样淘汰低权重粒子。更多粒子增加假设覆盖，也增加算力需求；本次未独立测 CPU 占用，五点数据不证明粒子越多一定越准确。

<a id="lab-07"></a>

## Lab 07 · 多目标自主导航

使用保存地图的 AMCL 模式，定位与建图分离。客户端等待真实动作结束，仅把状态 4 / SUCCEEDED 计为成功。默认位置容差仍为 0.25 m，成功不表示零位置误差。

| 目标坐标/m | 成功 | 仿真用时/s | 实际路径/m |
| --- | --- | --- | --- |
| (-2.0,0.55) | True | 8.100 | 0.821 |
| (-0.55,0.55) | True | 6.900 | 1.306 |
| (-0.55,-0.55) | True | 10.600 | 1.031 |
| (-2.0,-0.5) | True | 19.000 | 1.869 |

![本次 RViz 导航画面](submission/evidence/lab07_rviz.jpg)
![实际窗口的短录屏片段，覆盖部分导航过程](submission/evidence/lab07_navigation_excerpt.gif)
![四个航点的地图标注](submission/evidence/lab07_waypoints.png)
![A1 轮次完整 Gazebo 真值轨迹](submission/evidence/lab07_trajectory.png)

GIF 为实际截图连续帧，只覆盖部分导航过程；全四目标的状态/用时见 [CSV](submission/data/lab07_navigation.csv)，另附 [命令行下发动作及成功反馈](submission/logs/lab07_cli_goal.log)。

以左上角像素为 (0,0)，像素中心换算为 x=origin_x+(column+0.5)×resolution；y=origin_y+(height-row-0.5)×resolution。所选连续坐标对应最近栅格如下，量化误差至多半格。

| 目标 | map 坐标/m | 像素 column,row |
| --- | --- | --- |
| G1 | (-2.0,0.55) | (19,44) |
| G2 | (-0.55,0.55) | (48,44) |
| G3 | (-0.55,-0.55) | (48,66) |
| G4 | (-2.0,-0.5) | (19,65) |

全局规划器选择通向目标的路径；局部控制器结合附近障碍生成速度。路径不可行、长时间不前进或控制失败时，可触发清图、旋转、后退等恢复。

<a id="lab-08"></a>

## Lab 08 · 导航调参评估

固定同张地图、起点 (-2,-0.5,0)、四航点与仿真时钟；每轮复位真实机器人并重设 AMCL 初值。A 的 DWB max_vel_x=0.20，B=0.30 m/s（+50%）；其余相同，包括 max_speed_xy=0.30、速度平滑器上限 0.40 m/s。A 为本作业自选基线，**不是宣称原厂默认值为 0.20**。

[批量脚本](tools/labs/nav_batch.py) · [A 参数](src/course_ugv/config/lab08_A.yaml) · [B 参数](src/course_ugv/config/lab08_B.yaml)。

| A 三轮 | B 三轮 |
| --- | --- |
| [runA1.csv](submission/data/runA1.csv) | [runB1.csv](submission/data/runB1.csv) |
| [runA2.csv](submission/data/runA2.csv) | [runB2.csv](submission/data/runB2.csv) |
| [runA3.csv](submission/data/runA3.csv) | [runB3.csv](submission/data/runB3.csv) |

| 组别 | 速度上限/m/s | 到达率 | 均值/s | P95/s | 标准差/s | 均路径/m |
| --- | --- | --- | --- | --- | --- | --- |
| A | 0.2 | 12/12 | 11.125 | 17.055 | 3.952 | 1.234 |
| B | 0.3 | 12/12 | 10.342 | 19.395 | 5.038 | 1.317 |

![三轮四目标的用时均值与标准差](submission/evidence/lab08_comparison.png)

1. 对比同一套 DWB 参数中的 0.20 与 0.30 m/s；运行时参数服务均检查 successful 响应。
2. 两组均 100% 到达，B 的平均用时从 11.125 s 降到 10.342 s，减少 7.0%，仍存在轮间波动。
3. B 的 P95 从 17.055 s 升到 19.395 s，说明平均更快但长尾更差。巡检优先稳定时选 A，若优先平均效率可选 B。尚未独立量化碰撞率，不把到达率写成避障安全率。

<a id="lab-09"></a>

## Lab 09 · 视觉与相机模型

[颜色分割源码](tools/labs/color_seg.py) 实际订阅 /camera/image_raw，转 HSV，阈值 [100,80,60]–[130,255,255]，5×5 开运算，过滤面积小于 200 的轮廓，发布 /seg_image 与 /seg_center_pixels。场景原有绿色结构会干扰，因此本次插入独立蓝色方柱。[验证脚本](tools/labs/verify_camera.py) · [运行日志](submission/logs/lab09_camera.log)。

![Gazebo 相机画面与蓝色目标](submission/evidence/lab09_raw.png)
![实际分割掩膜](submission/evidence/lab09_mask.png)
![实际分割结果：目标红框](submission/evidence/lab09_segmentation.png)

中心与框尺寸 [u,v,width,height]（像素）：[[320.0, 148.0, 208, 296]]。

实际相机 640×480，畸变模型 plumb_bob：

~~~text
K = [530.4669406576809, 0.0, 320.5, 0.0, 530.4669406576809, 240.5, 0.0, 0.0, 1.0]
D = [0.0, 0.0, 0.0, 0.0, 0.0]
~~~

fx=530.467、fy=530.467 为像素焦距，cx=320.5、cy=240.5 为主点。仿真使用理想无畸变模型，所以 D 全零；不能将此冒充真实镜头标定。

**2026-12-17 已完成笔记本相机标定。** 采用 11×8 格 ChArUco 板和 24 张 1280×720 实拍图，1,525 个角点的重投影 RMS 为 1.167 像素。实测 fx=884.359、fy=884.743、cx=633.279、cy=383.254。画面左右边缘样本较少，求解时固定 k3=0。

[实拍标定报告与畸变系数](submission/lab09-calibration/README.md) · [ROS 参数 YAML](submission/lab09-calibration/camera.yaml)

![角点覆盖与逐张误差](submission/lab09-calibration/quality.png)

<a id="lab-10"></a>

## Lab 10 · YOLO 目标检测

修复 Humble 边框中心字段为 BoundingBox2D.center.position.x/y，使用传感器 QoS，并保留标注图原消息头。[感知源码](src/course_ugv/course_ugv/perception.py)。

先实际运行 Gazebo 相机 → /detections + /detections_image，方柱场景输出空检测，见 [原始消息](submission/data/lab10_gazebo_detections.json)。COCO 模型不保证识别方柱，不能把空检测写成检出成功。

有目标的对比使用本机 Ultralytics 包自带 bus.jpg，以 10 Hz 回放到**独立话题 /lab10/reference_image**，运行相同节点，保存实际 ROS 输出。**带框照片是参考图回放，不是 Gazebo 拍摄或实时摄像头采集。** [官方资源来源](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/assets/bus.jpg)。

固定 CPU、2 线程，频率剔除最初两帧后按实际消息接收间隔计算；各组系统负载不同，短时间输出频率不能当严格纯模型速度基准。

![YOLOv8n：实际 ROS 输出，输入为参考图](submission/evidence/lab10_yolov8n_0.5.jpg)
![YOLOv8s：实际 ROS 输出，输入为参考图](submission/evidence/lab10_yolov8s_0.5.jpg)

人工参照：1 辆公交车、4 位可见行人（含左侧截断行人）。仅对该图目视核对，未计算 mAP。

| n 模型阈值 | 检出数 | 明显误检 | 漏检 | ROS 输出/Hz |
| --- | --- | --- | --- | --- |
| 0.3 | 4 | 本图未见 | 左侧截断行人 | 3.682 |
| 0.5 | 4 | 本图未见 | 左侧截断行人 | 3.938 |
| 0.7 | 4 | 本图未见 | 左侧截断行人 | 5.732 |

| 模型 | 阈值 | 检出数 | ROS 输出/Hz |
| --- | --- | --- | --- |
| yolov8n.pt | 0.5 | 4 | 3.938 |
| yolov8s.pt | 0.5 | 5 | 2.795 |

n 模型的三个阈值在本图检出数相同，不能据此宣称降低阈值已提高召回。s 模型在 0.5 下补检出左侧截断行人，输出频率较低。感知与控制独立可避免推理阻塞速度控制，便于独立调参与替换模型。

[对比源码](tools/labs/yolo_case.py) · [n/0.3](submission/data/lab10_yolov8n_0.3.json) · [n/0.5](submission/data/lab10_yolov8n_0.5.json) · [n/0.7](submission/data/lab10_yolov8n_0.7.json) · [s/0.5](submission/data/lab10_yolov8s_0.5.json)。

<a id="lab-11"></a>

## Lab 11 · 多目标跟踪与感知评估

对 Gazebo 相机中的蓝色目标做颜色分割，再按类别和中心距离逐帧匹配。每个检测框只匹配一次，中心距离上限为 80 像素。基线要求连续 3 帧命中才确认目标，快速经过视野的目标容易漏报。

![按时间戳配对的仿真相机画面与跟踪结果](submission/final/evidence/paired_contact_sheet.jpg)

按时间戳配对的 27 帧中，人工标注了 5 帧可见目标和 22 帧无目标。调整确认条件后，大面积目标在第一次出现时即可触发上报。

| 确认条件 | 可见目标帧命中 | 无目标帧误报 |
| --- | --- | --- |
| 连续命中 3 帧 | 1/5（20%） | 0/22 |
| 面积达到 40,000 平方像素立即确认，其余仍需 3 帧 | 4/5（80%） | 0/22 |

阈值调整和复测使用同一段录像，样本较少，结果仅适用于本序列。

[跟踪源码](src/course_ugv/course_ugv/detector_tracker.py) · [人工标注](submission/final/data/paired_manual_labels.json) · [配对记录](submission/final/data/paired_camera_tracks.json) · [复测结果](submission/final/data/camera_retest.json)

<a id="lab-12"></a>

## Lab 12 · 有限状态机巡检与停车上报

巡检中确认目标后，状态机请求取消当前导航，等待 Nav2 返回取消结果，再停车、上报并恢复原航点。只有 Nav2 返回成功状态码 4，系统才进入下一航点。上报坐标来自 AMCL，表示机器人当时的位置。

![相机、跟踪器、巡检决策和导航接口](submission/final/evidence/architecture.png)

在有蓝色目标的一次启动复核中，小车完成 4 个航点并返航，记录了 3 次上报。

[状态机源码](src/course_ugv/course_ugv/patrol_system.py) · [航点与参数](src/course_ugv/config/inspection.yaml) · [启动日志](submission/final/logs/one_command_target_smoke.log) · [本次上报 CSV](submission/final/data/reports_live.csv)

<a id="lab-13"></a>

## Lab 13 · 行为树与巡检方案

根节点优先处理异常，其次判断是否完成全部航点并返航，最后执行普通巡逻。各分支通过黑板共享当前任务和检测结果。发出导航请求后，动作节点保持 RUNNING，直到收到导航结果。

![从实际巡检行为树导出的分支结构](submission/final/evidence/bt_structure.png)

状态机适合逐步核对固定的停车和恢复流程。行为树把优先级直接呈现在分支顺序中，便于检查异常能否打断巡逻。无目标复核时，行为树完成四航点巡检，未产生目标上报。

[行为树源码](src/course_ugv/course_ugv/bt_park.py) · [末次执行状态](submission/final/data/bt_last_tick.txt) · [无目标运行日志](submission/final/logs/one_command_smoke.log) · [巡检方案](submission/final/reports/M1_PROPOSAL.md)

<a id="lab-14"></a>

## Lab 14 · 感知与导航集成

将相机检测、目标跟踪、巡检决策和 Nav2 接入同一启动文件。在已建图的仿真场景中，每轮依次导航至 4 个航点并返航。**8 轮任务全部结束，共到达 32/32 个航点。**

![行为树巡检时的仿真相机、轨迹和任务状态](submission/final/evidence/demo_bt.jpg)

| 决策和感知方式 | 轮数 | 到达航点 | 上报次数 |
| --- | --- | --- | --- |
| 状态机和连续帧确认 | 3 | 12/12 | 7 |
| 状态机和原始检测 | 3 | 12/12 | 8 |
| 行为树和连续帧确认 | 1 | 4/4 | 2 |
| 状态机和大目标快速确认 | 1 | 4/4 | 2 |

另在 course 和 park 两个自定义场景中验证了模型加载、相机、激光雷达和里程计话题。上表的巡检数据均来自原有地图。

[启动文件](src/course_ugv/launch/inspection.launch.py) · [增强参数](src/course_ugv/config/inspection_enhanced.yaml) · [八轮任务记录](submission/final/data/mission_metrics.json) · [场景验证](submission/final/reports/WORLD_VALIDATION.md)

<a id="lab-15"></a>

## Lab 15 · 对照实验、故障恢复与回放

固定地图、起点、四个航点及控制参数，仅切换是否启用跟踪。每组运行 3 轮，单点耗时包含取消、暂停和重试。

| 配置 | 单点平均耗时 | 单点耗时 P95 | 平均任务耗时 |
| --- | --- | --- | --- |
| 启用跟踪 | 12.625 秒 | 21.345 秒 | 52.400 秒 |
| 直接使用检测结果 | 14.042 秒 | 24.340 秒 | 58.300 秒 |

![巡检耗时对照与确认策略复测](submission/final/evidence/final_metrics.png)

本次启用跟踪后，任务平均用时缩短了 5.9 秒。确认时机会改变停车和重试次数，因此该差值反映整个巡检过程的用时变化。

- [感知进程中断](submission/final/data/bt_stable_1.json)后，小车继续巡逻。感知进程重启后，系统恢复检测并完成任务。
- [过期消息和错误类别](submission/final/data/packet_faults.json)均未触发上报，新鲜的目标消息触发了 1 次上报。
- [AMCL 初始位姿设错](submission/final/data/relocation_fault.csv)后，原地旋转两圈，位置误差从 0.701 米降至 0.026 米。

精简数据包再次回放时，订阅端收到 31 帧图像和 108 条跟踪消息。

[逐航点事件](submission/final/data/navigation_events.csv) · [三轮对照统计](submission/final/data/baseline_ablation.json) · [精简数据包](submission/final/data/replay_sample) · [回放复核](submission/final/data/replay_recheck.json)

<a id="lab-16"></a>

## Lab 16 · 巡检演示与答辩材料

**[观看巡检视频（4 分 26 秒）](submission/final/evidence/inspection_demo.mp4)**。视频展示 ROS 监控画面，可对照相机图像、行驶轨迹和任务状态，检查发现目标后的停车上报和恢复巡检过程。

[![巡检视频预览，点击打开视频](submission/final/evidence/demo_fsm.jpg)](submission/final/evidence/inspection_demo.mp4)

[技术报告](submission/final/reports/TECHNICAL_REPORT.md) · [答辩讲稿](submission/final/reports/DEFENSE_SCRIPT.md) · [互评表](submission/final/reports/PEER_REVIEW.md) · [个人反思草稿](submission/final/reports/REFLECTION_DRAFT.md) · [交付检查单](submission/final/reports/FINAL_CHECKLIST.md)

提交前需本人核对姓名、学号、分工和个人反思。教师确认、现场答辩、互评和第三方复现仍待完成。

## 复现与材料说明

[实验 01–10 重跑说明](tools/labs/README.md) · [实验 11–16 复现步骤](submission/final/REPRODUCE.md) · [课程原仓库](https://gitee.com/kuangyucong/ai-unmanned-systems-course/tree/master/docs/labs) · [原课程介绍](README.course.md)

保留仓库目录结构即可查看相对路径引用的图片、日志和数据。早期手动遥控和建图过程没有补录，实验 07 的导航 GIF 仅展示部分过程。
