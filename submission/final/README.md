# 实验 11–16 · 园区巡检课程记录

整理与实测日期：2026-12-15。平台为 Ubuntu 22.04 / WSL2 / ROS 2 Humble / Gazebo Classic。实验 01–10 的前次记录仍保留在根 README。

本阶段选择 Lab14 允许的“深化主线”：Gazebo 相机蓝色目标 → 跟踪确认 → FSM / 行为树 → Nav2 → JSON 上报。YOLO 支线保留，蓝色方柱不属于 COCO 类别，默认演示因此采用可解释 HSV 感知；不把颜色分割结果称为 YOLO 检出，也未声称完成未选择的多机、VLM 或无人机路线。

## 交付索引

| 课程 | 实际产出 | 状态 |
| --- | --- | --- |
| 11 跟踪评估 | 最近邻跟踪、仿真相机与跟踪消息按时间戳配对、人工标签、误检治理复测 | 软件与数据完成 |
| 12 FSM 集成 | 参数航点、类过滤、取消/上报/暂停/重试同一航点、返航、CSV | 三轮完整实测 |
| 13 BT / M1 | 真正异步行为树、Blackboard、树图、立项材料 | 代码及材料完成；教师确认待现场 |
| 14 M2 主线深化 | 稳定确认/大目标快速确认、过期拒绝、断流降级 | 基线及增强版均端到端实测 |
| 15 M3 | 三轮消融、三类故障、回放包、技术报告与图表 | 软件评估完成；独立场景泛化待扩展 |
| 16 M4 | 代码/README、4.43 分钟演示视频、技术报告、答辩稿、反思草稿 | 材料完成；答辩、互评、本人反思确认待现场 |
| 附加手册 | course / park 自定义场景的 Classic 兼容版本、机器人相机/激光/里程计 | 两场景加载及话题验证通过 |

[实验 09 实拍标定](../lab09-calibration/README.md) 已完成。仍需补充真实姓名/学号及分工确认；教师 M1 审批；现场答辩与互评；本人审阅确认个人反思。原始课程“预期输出”没有被当成本机数据。

## 一键演示

在 WSL 的仓库根目录，先按 [重跑说明](REPRODUCE.md) 建好虚拟环境并构建：

~~~bash
source /opt/ros/humble/setup.bash
source .lab_install/setup.bash
ros2 launch course_ugv inspection.launch.py python:=$PWD/.venv/bin/python mode:=fsm demo_target:=true
# 行为树版：停止前一套系统后，再启动
ros2 launch course_ugv inspection.launch.py python:=$PWD/.venv/bin/python mode:=bt demo_target:=true
~~~

默认加载随包安装的自建地图及测得航点，默认起点 (-2,-0.5,0)。首次地图不匹配时需在 RViz 重设初始位姿。默认开启 HSV 蓝色目标感知、跟踪、上报日志；相机没有目标时系统继续巡逻。放置测试蓝色目标的命令见重跑说明。

[完整演示视频](evidence/inspection_demo.mp4) 为实际 ROS 监控画面：含世界真值轨迹、原始 Gazebo 相机、跟踪框及收到的事件。按仿真时钟 5 帧/秒采集，FSM 与 BT 两段串接，总长 265.6 秒。

![FSM 实录帧](evidence/demo_fsm.jpg)
![BT 实录帧](evidence/demo_bt.jpg)

## Lab11：跟踪与感知评估

[跟踪源码](../../src/course_ugv/course_ugv/detector_tracker.py) 采用类别约束、一对一最近中心匹配、80px 距离门限、丢失10帧删除及连续3帧确认。修正了课程示例中 Humble bbox 字段和“新目标在同帧被再次匹配”的问题。[匹配与过期不变量检查](logs/tracker_tests.log)。

录制相机期间机器人真实移动，原始完整 bag 为 33.80 秒。原始大包留在本机，提交 [精简 bag](data/replay_sample/metadata.yaml)：保留原图约1Hz，以及完整检测、跟踪、上报、事件和里程计；实际回放验证收到 30 帧图像和 106 条 tracks。每个保留帧都沿用原时间戳。2026-12-17 从独立解压的课程实验包再次回放，[复核记录](data/replay_recheck.json) 显示收到 31 帧图像和 108 条 tracks。两次数据是订阅端各次实收量。

用于指标的 27 帧相机图像与 tracks 按原始 header.stamp **精确配对**，人工逐图判定可见蓝色目标（含截断目标）。[配对记录](data/paired_camera_tracks.json) · [人工标签](data/paired_manual_labels.json) · [抽帧总览](evidence/paired_contact_sheet.jpg)。其中正例仅 5 帧，置信区间很宽；不能视为大规模测试集。

| 指标 | 基线实测 |
| --- | --- |
| 原始颜色检测召回 | 100%（5/5 可见目标抽样帧有检测） |
| 三帧稳定确认召回 | 20%（1/5） |
| 无目标抽样帧误报 | 0%（0/22） |
| 感知节点处理时延 | 均值 3.26 ms，P95 4.42 ms（per-frame CPU处理计时，非 Hz 倒数） |
| ID 切换 | 故障流三轮均为0；真实图像粗抽样不足以精确计数全序列 IDSW |
| mAP | 未计算：本课采用出现/消失及类别级标签，没有人工 bbox 真值 |

基线抑制短暂误报，同时漏掉很快掠过视野的目标。因此新增可选参数 immediate_area_px=40000：大面积近处目标可立即确认，小目标仍需连续3帧。用同一真实检测序列回放复测：

| 快速确认面积/px² | 稳定确认召回 | 无目标帧误报 |
| --- | --- | --- |
| 0 | 20% | 0% |
| 40000 | 80% | 0% |

[复测源码](../../tools/labs/retest_camera_tracking.py) · [逐帧复测](data/camera_retest.json)。阈值是在该序列上调整的，80% 为序列内结果，不是独立测试集泛化精度。

另外做三次固定协议的**合成检测故障注入**（有意插入单帧误检和漏检），见 [全部协议数据](data/tracker_protocol.json)。无确认门限时，误报帧率为6.67%、召回96.67%；连续3帧确认使误报降到0、召回降至86.67%，ID切换均为0。该结果用于检查跟踪逻辑，**不是摄像头实拍/仿真相机精度**。

## Lab12：非阻塞 FSM 与接口

![系统架构](evidence/architecture.png)

[PatrolFSM 源码](../../src/course_ugv/course_ugv/patrol_system.py) · [基线参数](../../src/course_ugv/config/inspection.yaml) · [增强参数](../../src/course_ugv/config/inspection_enhanced.yaml) · [上报 CSV](data/reports.csv)。

状态 IDLE → PATROL → CANCELING → REACT → IDLE；正常完成全航点后 RETURN → DONE。反应时等待真实取消结果，不阻塞回调，不跳过被中断航点；只有 Nav2 status=4 才算成功，失败/取消/超时分别留痕。报告包含类别、track ID、检测时间、上报时间及 AMCL 机器人位置；这里的坐标是**机器人位置，不是目标三维位置**。

## Lab13：行为树与 M1

[立项一页纸](reports/M1_PROPOSAL.md) · [行为树源码](../../src/course_ugv/course_ugv/bt_park.py) · [真实末次 tick 状态](data/bt_last_tick.txt)。

![由实际可运行树对象导出的结构](evidence/bt_structure.png)

根 Selector 按“异常处理 → 全航点完成返航 → 普通巡逻”优先级执行；Sequence 保留异步动作状态，Blackboard 共享当前任务与检测缓存。巡逻 Action 在导航结束前返回 RUNNING，不再把 goToPose 调用本身当 SUCCESS。异常分支取消当前动作，报告后暂停并恢复原航点。

新增低电量返航时，BT 可以插入高优先级条件/动作分支，复用返航动作；FSM 需要修改触发、状态转移和恢复条件。简单固定流程用 FSM 更直接；复杂优先级和并行开发更适合 BT。当前没有虚构电池传感器数据，也未声称执行了未实现的低电量分支。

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

[逐目标 CSV](data/navigation_events.csv) · [完整三轮及消融统计](data/baseline_ablation.json) · [全部状态及原始轨迹](data/mission_metrics.json)。

![消融及确认参数复测](evidence/final_metrics.png)

不同确认策略会改变反应时机和路线暂停次数，因此本表测量的是整套系统的边际代价，不将其当作纯检测推理速度对比。增强版另跑一轮端到端，未冒充增强版已有三轮。末航点与返航点相同，RETURN 动作可能立即成功；零秒返航不作为导航性能优势。

### 三类真实故障测试

| 故障 | 实际观察 | 恢复及设计 |
| --- | --- | --- |
| 感知进程中断 | BT 运行中真正终止 color_perception；出现 perception_offline_patrol_only | 决策进程未退出，继续巡逻；感知进程重启后 perception_restored，最终任务完成 |
| 延迟/错误类别消息 | 实际向 ROS 发布 10 秒旧目标与新鲜 cat 消息 | 过期拒绝 3 次，旧帧/非目标类均未上报；新鲜目标上报 1 次 |
| 错误定位 | 给 AMCL 故意错误初值 | 转两圈后位置误差 0.701 m → 0.026 m，随后重置正确位姿 |

[数据包故障记录](data/packet_faults.json) · [定位故障 CSV](data/relocation_fault.csv) · [BT 故障过程](data/bt_stable_1.json) · [测试源码](../../tools/labs/run_fault_trials.py)。

### 自定义场景附加手册

[实测结果](data/world_validation.json)：course 和 park 都成功生成 Waffle Pi，实际收到相机、激光和里程计。课程 SDF1.9 文件另生成 Classic1.6 兼容版本，保留原场景：
[classic_course.world](../../src/course_ugv/worlds/classic_course.world)、
[classic_park.world](../../src/course_ugv/worlds/classic_park.world)。

这验证了加载和话题，不代表已在 park 地图完成 SLAM/AMCL 导航；端到端量化实验使用此前实际建出的官方场景地图。方法与原手册差异见 [验证说明](reports/WORLD_VALIDATION.md)。

## Lab16 / M4 材料

- [4 分多钟实录视频](evidence/inspection_demo.mp4)
- [技术报告](reports/TECHNICAL_REPORT.md)
- [8–10分钟答辩讲稿](reports/DEFENSE_SCRIPT.md)
- [个人反思草稿，须本人确认](reports/REFLECTION_DRAFT.md)
- [待现场互评表](reports/PEER_REVIEW.md)
- [交付与待办检查单](reports/FINAL_CHECKLIST.md)

[期末选题二 · 视觉语义导航](https://github.com/xuu-2/ROS-Learn/tree/project2-semantic-navigation) 在独立分支维护。


## 最终启动复核

最终版本的一键 FSM 启动（包含真实蓝色目标、跟踪和CSV记录器）再次实测完成四航点并返航，产生3条真实上报：[启动日志](logs/one_command_target_smoke.log)、[CSV](data/reports_live.csv)。另一次无目标的BT一键启动也走完四航点且未产生虚假上报：[BT启动日志](logs/one_command_smoke.log)。
