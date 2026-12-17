# 大作业题目二：视觉语义导航

中文指令 → 本地 Qwen2.5-0.5B-Instruct → 目标类别 → Nav2 接近 → 实际相机 YOLOv8 → 对准、停车与上报。2026-12-16 在 WSL2 / Ubuntu22.04 / ROS2 Humble / Gazebo Classic / TurtleBot3 Waffle Pi 上实测。

[一键运行与复现](REPRODUCE.md) · [技术报告](TECHNICAL_REPORT.md) · [M1 开题材料](M1_PROPOSAL.md) · [演示视频](evidence/semantic_demo.mp4) · [答辩讲稿](DEMO_SCRIPT.md) · [原始数据](data)

## 实测指标

| 指标 | 实测值 |
| --- | --- |
| 指令理解准确率 | 12/15 = 80.0% |
| 正确到达并视觉确认停车 | 9/9 = 100.0% |
| 端到端墙钟时间均值 / P95 | 30.01 s / 39.84 s |
| 语言模型单次推理均值 | 2.65 s |
| 首轮开发测试 | 1/3 成功，失败保留 |
| 保护逻辑实测 | 3/3 项通过 |

![量化图](evidence/metrics.png)

成功须同时满足：模型解析为预期类别、Nav2 action 返回成功、新鲜目标检测连续三帧满足居中与接近条件、Gazebo 真值距预期地标 ≤2 m，且终止后1秒位移 <3 cm。不是“发出目标即成功”。接近条件为检测框面积占图像 ≥12% 或正前激光 ≤0.85 m；框面积只是该场景中的尺度启发，不等于公制距离。真实终点距离逐次公开如下。

| 轮次 | 目标 | 完整成功 | 墙钟时延/s | 距地标真值/m |
| --- | --- | --- | --- | --- |
| 1 | bottle | True | 40.19 | 1.706 |
| 1 | chair | True | 28.84 | 1.574 |
| 1 | person | True | 19.83 | 1.845 |
| 2 | bottle | True | 33.80 | 1.704 |
| 2 | chair | True | 39.30 | 1.535 |
| 2 | person | True | 19.35 | 1.844 |
| 3 | bottle | True | 33.78 | 1.693 |
| 3 | chair | True | 36.42 | 1.393 |
| 3 | person | True | 18.56 | 1.730 |

导航采用三条固定、有效中文指令各重复三次；语言理解另测15条提示示例以外的句子。导航数值是此开发场景的重复性结果，不代表任意中文或陌生场景成功率。端到端时延含语言推理、导航和视觉闭环；九次全部纳入分母与统计。

## 实际运行画面

![瓶子闭环结果](evidence/release_1_bottle.jpg)
![椅子闭环结果](evidence/release_1_chair.jpg)
![人员闭环结果](evidence/release_1_person.jpg)

图片与视频来自实时 ROS 相机、Gazebo 真值轨迹、模型原始输出和状态合成的监控画面。三张目标图案是有出处的 COCO 照片贴在碰撞地标板上，保留实际仿真相机成像与 YOLO 推理；未把照片板声称为真实三维目标。

## 模块与接口

~~~mermaid
flowchart LR
 UI[中文控制台] -->|/semantic/command| N[导航状态机]
 N -->|/semantic/request| L[本地 Qwen 语言模型]
 L -->|/semantic/intent| N
 C[Gazebo 相机] -->|/camera/image_raw| D[YOLOv8]
 D -->|/semantic/detections| N
 N -->|NavigateToPose| V[Nav2 + AMCL]
 N -->|/cmd_vel| B[底盘视觉对准]
 N -->|/semantic/report| O[结果与量化日志]
~~~

源码：[语言解析](../../src/course_ugv/course_ugv/semantic_language.py)、[视觉检测](../../src/course_ugv/course_ugv/semantic_detector.py)、[状态机](../../src/course_ugv/course_ugv/semantic_navigator.py)、[中文控制台](../../src/course_ugv/course_ugv/semantic_console.py)、[一键启动](../../src/course_ugv/launch/semantic_demo.launch.py)。

控制器用异步 action 与独立语言进程；请求 ID 隔离迟到响应，Nav2 生命周期未就绪时等待，拒绝忙时的新目标。无新鲜激光/检测时不前进，识别丢失只做有限转向搜索，超时标失败停车；文本“停止”和取消话题可中断任务。上报坐标是机器人 AMCL 位置，不是目标三维估计。

## 已知边界与失败记录

- 当前本地模型是文本 LLM，YOLO 独立读取像素；不是 Qwen-VL，也没有宣称模型直接理解原始图像。
- 目标类别仅 bottle/chair/person，位置预置在语义地图。地图按已知仿真几何栅格化，不是本项目新跑出的 SLAM 图。
- 15条语言测试中复合顺序句、二选一句产生非枚举输出并拒绝；“去苹果那里”误输出 person。这说明合法枚举也可能语义错误，原型只适合受控场景演示。
- 首轮瓶子/椅子到达后未确认目标，按失败保存。通过照片投影调参与有限转向搜索改善后再做九次重复测试，未删除首轮失败。开发调整用过该场景，当前结果不是独立泛化评估。
- [实验 09 笔记本摄像头标定](../lab09-calibration/README.md) 已完成。题目二仍使用 Gazebo 相机，尚未迁移至实车。

原始文件：[语言测试](data/language_holdout.json)、[逐次导航](data/release.json)、[首轮失败](data/pilot.json)、[事件时间线](data/release_events.json)、[保护检查](data/guard_checks.json)、[模型固定版本与校验](data/model_download_manifest.json)、[照片出处](data/texture_sources.json)。

## 提交与来源

视频为连续实测监控片段，保留指令、实时检测和轨迹；包含任务开始前的复位标注，不把复位当导航。权重与虚拟环境未打包进 Git，复现时单独下载。姓名学号、真实分工、教师与互评确认请按本人实际情况补全。

[课程题目要求](../../project/大作业题目.md) · [Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) · [COCO128 配置与照片许可说明](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco128.yaml) · [Ultralytics 项目与许可](https://github.com/ultralytics/ultralytics)。

课程代码保留原许可。新增模块沿用仓库代码许可；YOLO/Ultralytics、模型及 COCO 图片各自遵循其原始许可，不用仓库 MIT 覆盖第三方材料。照片裁剪出处、类别、bbox 与 SHA256 已逐项归档。

视频说明：监控帧连续采样并按5fps编码；采样间隔受系统负载影响，播放时长不能当任务墙钟时间。量化时延采用独立遥测日志。
