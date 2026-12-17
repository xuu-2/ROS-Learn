# 技术报告：面向异常上报可靠性的无人车巡检系统

## 1. 问题与需求

在已建图静态场景中，机器人需完成四航点巡检，看到指定异常目标后取消当前导航、发布结构化上报、暂停观察，再继续原目标。单点感知故障不得导致决策崩溃。实验采用真实 Gazebo 图像和动力学，不使用预写导航成功日志。

## 2. 系统设计

![系统架构](../evidence/architecture.png)

[PatrolFSM 源码](../../../src/course_ugv/course_ugv/patrol_system.py) · [基线参数](../../../src/course_ugv/config/inspection.yaml) · [增强参数](../../../src/course_ugv/config/inspection_enhanced.yaml) · [上报 CSV](../data/reports.csv)。

状态 IDLE → PATROL → CANCELING → REACT → IDLE；正常完成全航点后 RETURN → DONE。反应时等待真实取消结果，不阻塞回调，不跳过被中断航点；只有 Nav2 status=4 才算成功，失败/取消/超时分别留痕。报告包含类别、track ID、检测时间、上报时间及 AMCL 机器人位置；这里的坐标是**机器人位置，不是目标三维位置**。


## 3. 实现与取舍

选择课程允许的主线深化；默认 HSV 识别蓝色方柱，YOLO 支线用于 COCO 对照。跟踪采用类别约束的一对一匹配，决策采用异步 ActionClient，事件/数据包使用仿真时间。过期消息在触发反应前拒绝。执行器回调不调用阻塞等待，避免取消动作、感知更新和上报互相卡住。

集成过程中发现并修复 rclpy Node.handle 保留属性冲突、PoseWithCovarianceStamped 的访问层次、课程错误 BasicNavigator 导入，以及旧示例发出目标就算成功等问题。启动期生成小车等待延长，默认初始定位写入已验证地图配置。

## 4. 实验与结果

## Lab14–15：端到端、消融与增强

| 运行 | 航点 | 完整结束 | 任务仿真秒 | 上报次数 |
| --- | --- | --- | --- | --- |
| fsm_stable_1 | 4/4 | True | 51.200 | 2 |
| fsm_stable_2 | 4/4 | True | 58.200 | 3 |
| fsm_stable_3 | 4/4 | True | 47.800 | 2 |
| fsm_raw_1 | 4/4 | True | 57.500 | 2 |
| fsm_raw_2 | 4/4 | True | 47.700 | 2 |
| fsm_raw_3 | 4/4 | True | 69.700 | 4 |
| bt_stable_1 | 4/4 | True | 57.600 | 2 |
| fsm_enhanced_1 | 4/4 | True | 59.800 | 2 |

三轮对照只改变 use_tracking：同地图、起点、四航点、检测器、控制参数。下表的单点耗时从第一次发送该航点开始直到真正到达，包含期间的取消、暂停与重试；不把取消视为到达。

| 配置 | 轮数 | 到达 | 单点均值/s | 单点P95/s | 任务均值/s | 上报 |
| --- | --- | --- | --- | --- | --- | --- |
| fsm_stable | 3 | 12/12 | 12.625 | 21.345 | 52.400 | 7 |
| fsm_raw | 3 | 12/12 | 14.042 | 24.340 | 58.300 | 8 |

[逐目标 CSV](../data/navigation_events.csv) · [完整三轮及消融统计](../data/baseline_ablation.json) · [全部状态及原始轨迹](../data/mission_metrics.json)。

![消融及确认参数复测](../evidence/final_metrics.png)

不同确认策略会改变反应时机和路线暂停次数，因此本表测量的是整套系统的边际代价，不将其当作纯检测推理速度对比。增强版另跑一轮端到端，未冒充增强版已有三轮。末航点与返航点相同，RETURN 动作可能立即成功；零秒返航不作为导航性能优势。

### 三类真实故障测试

| 故障 | 实际观察 | 恢复及设计 |
| --- | --- | --- |
| 感知进程中断 | BT 运行中真正终止 color_perception；出现 perception_offline_patrol_only | 决策进程未退出，继续巡逻；感知进程重启后 perception_restored，最终任务完成 |
| 延迟/错误类别消息 | 实际向 ROS 发布 10 秒旧目标与新鲜 cat 消息 | 过期拒绝 3 次，旧帧/非目标类均未上报；新鲜目标上报 1 次 |
| 错误定位 | 给 AMCL 故意错误初值 | 转两圈后位置误差 0.701 m → 0.026 m，随后重置正确位姿 |

[数据包故障记录](../data/packet_faults.json) · [定位故障 CSV](../data/relocation_fault.csv) · [BT 故障过程](../data/bt_stable_1.json) · [测试源码](../../../tools/labs/run_fault_trials.py)。

### 自定义场景附加手册

[实测结果](../data/world_validation.json)：course 和 park 都成功生成 Waffle Pi，实际收到相机、激光和里程计。课程 SDF1.9 文件另生成 Classic1.6 兼容版本，保留原场景：
[classic_course.world](../../../src/course_ugv/worlds/classic_course.world)、
[classic_park.world](../../../src/course_ugv/worlds/classic_park.world)。

这验证了加载和话题，不代表已在 park 地图完成 SLAM/AMCL 导航；端到端量化实验使用此前实际建出的官方场景地图。方法与原手册差异见 [验证说明](../reports/WORLD_VALIDATION.md)。


## 5. 局限与后续改进

27个精确配对抽样帧中仅5帧含目标，80%召回来自同序列调参；应扩大到独立场景/不同光照/不同速度。连续确认存在漏掉瞬时可见目标的风险，大面积快速确认也可能放大大面积误检，需要更多负例。当前机器人位置上报不是目标的三维定位。未计算无bbox标注条件下不可信的mAP。未实施多机、VLM或无人机支线。

[实验 09 笔记本相机标定](../../lab09-calibration/README.md) 已完成。巡检评估使用 Gazebo 图像。开题确认、成员分工、互评与反思由实际参与者填写。
