# ROS 2 无人系统课程 · 题目二：视觉语义导航

本仓库当前大作业选择 **题目二**：通过本地 Qwen 解析中文目标指令，结合 YOLOv8、AMCL 和 Nav2，在 Gazebo 中自主接近目标并完成视觉确认停车。

[大作业完整 README](submission/project2/README.md) · [启动命令与复现步骤](submission/project2/REPRODUCE.md) · [技术报告](submission/project2/TECHNICAL_REPORT.md) · [3–5分钟演示视频](submission/project2/evidence/semantic_demo.mp4)

![实际视觉导航运行](submission/project2/evidence/release_1_chair.jpg)

| 指标 | 实测值 |
| --- | --- |
| 指令理解准确率 | 12/15 = 80.0% |
| 正确到达并视觉确认停车 | 9/9 = 100.0% |
| 端到端墙钟时间均值 / P95 | 30.01 s / 39.84 s |
| 语言模型单次推理均值 | 2.65 s |
| 首轮开发测试 | 1/3 成功，失败保留 |
| 保护逻辑实测 | 3/3 项通过 |

以上是固定仿真场景的开发实测。语言15条独立于提示示例，导航三类固定指令各跑三轮。完整数据、失败案例与评估口径见大作业 README；照片地标板、预置语义位置与几何地图均已明确说明。

## 本机启动

在 WSL 的 Ubuntu 终端运行以下命令，同时启动 Gazebo、RViz 和中文控制台。若已有其他小车仿真在运行，请先停止，以免端口冲突。

~~~bash
bash ~/ai-unmanned-systems-course/tools/labs/run_semantic.sh all
~~~

等待模型就绪，在中文控制台输入“请前往那个饮料瓶。”并执行。也支持椅子和人员指令，红色按钮取消任务。首次安装、重新编译、无界面测试和命令行发送方式见[复现说明](submission/project2/REPRODUCE.md)。

## 课程材料

[课程实验记录](https://github.com/xuu-2/ROS-Learn/tree/main) · [原课程介绍](README.course.md) · [课程实验要求](docs/labs) · [项目要求](project/大作业题目.md)

题目二使用独立分支 project2-semantic-navigation。[实验 09 的实拍标定](submission/lab09-calibration/README.md) 已于 2026-12-17 完成。现场互评与教师确认仍待完成。
