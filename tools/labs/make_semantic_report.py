"""Generate project documentation and plots strictly from saved measured results."""
from pathlib import Path
import json,csv,statistics,math,argparse,subprocess
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];P=R/'submission/project2'
ap=argparse.ArgumentParser();ap.add_argument('--encode',action='store_true');a=ap.parse_args()
lang=json.loads((P/'data/language_holdout.json').read_text());nav=json.loads((P/'data/release.json').read_text());pilot=json.loads((P/'data/pilot.json').read_text())
assert len(nav)==9,'Finish all nine trials before finalizing documentation'
guards=json.loads((P/'data/guard_checks.json').read_text())
lat=[r['end_to_end_wall_s'] for r in nav];ok=sum(r['verified_success'] for r in nav);lc=sum(r['correct'] for r in lang)
summary={'language_correct':lc,'language_total':len(lang),'language_accuracy':lc/len(lang),'navigation_correct':ok,'navigation_total':len(nav),'navigation_accuracy':ok/len(nav),'end_to_end_mean_s':statistics.mean(lat),'end_to_end_p95_s':float(np.percentile(lat,95)),'mean_llm_inference_s':statistics.mean(r['inference_wall_s'] for r in lang),'pilot_correct':sum(r['verified_success'] for r in pilot),'pilot_total':len(pilot),'guard_checks_passed':sum(r['passed'] for r in guards),'guard_checks_total':len(guards),'date':'2026-12-16','protocol':'development benchmark; fixed scene, known positions, same three navigation utterances x3; not an independent unseen-scene benchmark'}
(P/'data/summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
with (P/'data/navigation_trials.csv').open('w') as f:
 fields=['repeat','expected','target_class','verified_success','end_to_end_wall_s','distance_to_target_m','stop_drift_m','reason'];w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(nav)
classes=['bottle','chair','person'];fig,axs=plt.subplots(1,3,figsize=(12,3.4),layout='constrained')
axs[0].bar(['Correct','Incorrect'],[lc,len(lang)-lc],color=['#399a86','#db765d']);axs[0].set_title('Language: 15 held-out utterances');axs[0].set_ylabel('Count');axs[0].set_ylim(0,15)
axs[1].bar(classes,[sum(r['verified_success'] for r in nav if r['expected']==c) for c in classes],color='#4688c4');axs[1].set_ylim(0,3.5);axs[1].set_title('Verified arrival: 3 repeats/class')
for i,c in enumerate(classes):
 vals=[r['end_to_end_wall_s'] for r in nav if r['expected']==c];axs[2].scatter([i]*len(vals),vals,s=45)
axs[2].set_xticks(range(3),classes);axs[2].set_ylabel('Wall seconds');axs[2].set_title('End-to-end latency (all trials)')
fig.savefig(P/'evidence/metrics.png',dpi=170);plt.close(fig)
rows='\n'.join(f"| {r['repeat']} | {r['expected']} | {r['verified_success']} | {r['end_to_end_wall_s']:.2f} | {r['distance_to_target_m']:.3f} |" for r in nav)
metrics=f"""| 指标 | 实测值 |
| --- | --- |
| 指令理解准确率 | {lc}/{len(lang)} = {lc/len(lang):.1%} |
| 正确到达并视觉确认停车 | {ok}/{len(nav)} = {ok/len(nav):.1%} |
| 端到端墙钟时间均值 / P95 | {statistics.mean(lat):.2f} s / {np.percentile(lat,95):.2f} s |
| 语言模型单次推理均值 | {summary['mean_llm_inference_s']:.2f} s |
| 首轮开发测试 | {summary['pilot_correct']}/{len(pilot)} 成功，失败保留 |
| 保护逻辑实测 | {summary['guard_checks_passed']}/{len(guards)} 项通过 |
"""
(P/'README.md').write_text(f"""# 大作业题目二：视觉语义导航

中文指令 → 本地 Qwen2.5-0.5B-Instruct → 目标类别 → Nav2 接近 → 实际相机 YOLOv8 → 对准、停车与上报。2026-12-16 在 WSL2 / Ubuntu22.04 / ROS2 Humble / Gazebo Classic / TurtleBot3 Waffle Pi 上实测。

[一键运行与复现](REPRODUCE.md) · [技术报告](TECHNICAL_REPORT.md) · [M1 开题材料](M1_PROPOSAL.md) · [演示视频](evidence/semantic_demo.mp4) · [答辩讲稿](DEMO_SCRIPT.md) · [原始数据](data)

## 实测指标

{metrics}
![量化图](evidence/metrics.png)

成功须同时满足：模型解析为预期类别、Nav2 action 返回成功、新鲜目标检测连续三帧满足居中与接近条件、Gazebo 真值距预期地标 ≤2 m，且终止后1秒位移 <3 cm。不是“发出目标即成功”。接近条件为检测框面积占图像 ≥12% 或正前激光 ≤0.85 m；框面积只是该场景中的尺度启发，不等于公制距离。真实终点距离逐次公开如下。

| 轮次 | 目标 | 完整成功 | 墙钟时延/s | 距地标真值/m |
| --- | --- | --- | --- | --- |
{rows}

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

视频为连续采样的实测监控画面，按5fps编码，采样间隔受系统负载影响，播放时间不等于任务墙钟时间；时延指标仅取遥测日志。保留指令、检测和轨迹；包含任务开始前的复位标注，不把复位当导航。权重与虚拟环境未打包进 Git，复现时单独下载。姓名学号、真实分工、教师与互评确认请按本人实际情况补全。

[课程题目要求](../../project/大作业题目.md) · [Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) · [COCO128 配置与照片许可说明](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco128.yaml) · [Ultralytics 项目与许可](https://github.com/ultralytics/ultralytics)。

课程代码保留原许可。新增模块沿用仓库代码许可；YOLO/Ultralytics、模型及 COCO 图片各自遵循其原始许可，不用仓库 MIT 覆盖第三方材料。照片裁剪出处、类别、bbox 与 SHA256 已逐项归档。
""",encoding='utf-8')
(R/'README.md').write_text(f"""# ROS 2 无人系统课程 · 题目二：视觉语义导航

本仓库当前大作业选择 **题目二**：通过本地 Qwen 解析中文目标指令，结合 YOLOv8、AMCL 和 Nav2，在 Gazebo 中自主接近目标并完成视觉确认停车。

[大作业完整 README](submission/project2/README.md) · [启动命令与复现步骤](submission/project2/REPRODUCE.md) · [技术报告](submission/project2/TECHNICAL_REPORT.md) · [3–5分钟演示视频](submission/project2/evidence/semantic_demo.mp4)

![实际视觉导航运行](submission/project2/evidence/release_1_chair.jpg)

{metrics}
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
""",encoding='utf-8')
(P/'TECHNICAL_REPORT.md').write_text(f"""# 课程技术报告：基于本地语言模型与视觉闭环的语义导航

提交人：请填写本人姓名、学号。项目选择：题目二。开发与实测日期：2026-12-16。教师确认、互评和真实协作分工需按本人实际情况补充。

## 1. 问题与目标

用户以中文指定目标，机器人理解意图、规划路径并在目标旁完成识别确认与停车。系统集成感知、决策、规划与控制，并公开理解准确率、正确到达率和端到端时延。当前工程范围为静态仿真环境中的瓶、椅、人三类已知地标；不把任意语言与陌生环境语义导航作为已实现能力。

## 2. 架构与职责

[节点架构图与源码接口](README.md#模块与接口)。semantic_language 在工作线程加载固定版本 Qwen2.5-0.5B-Instruct，采用5条示例提示并用贪心解码生成类别，未以关键词表替代模型。semantic_detector 对实际仿真相机图像运行 YOLOv8n，输出带源帧时间戳的 Detection2DArray。semantic_navigator 关联请求 ID、检查 Nav2 生命周期、异步发送/取消目标，再执行视觉调整与结果上报。中文 Qt 控制台显示相机与事件并提供取消。

状态：IDLE → UNDERSTANDING → WAIT_NAV → NAVIGATING → VISUAL_ALIGN → SUCCEEDED/FAILED。三次不同且新鲜的检测帧都满足居中与接近条件才成功；仅 Nav2 成功不算完整成功。LLM 与 YOLO 是独立模块，本系统使用文本 LLM 而非原始像素 VLM。

## 3. 实现与参数

地图按已知几何栅格化，三类目标的地标与接近点配置于 semantic.yaml。选择接近点防止直接驶入物体；目标未进入视野时只允许有界角速度搜索。识别目标后根据横向框中心误差控制角速度，已对准且未接近时以0.06 m/s前进。角速度上限0.35 rad/s，框中心容差归一化0.10，框面积阈值0.12，激光停止阈值0.85 m。框尺度阈值是当前场景启发，不能换算为物体真实距离。

感知失去新鲜帧或激光时停止前进；视觉阶段限时30秒。语言限时60秒、导航90秒。未知/歧义/非枚举输出拒绝，忙时新目标拒绝，文本停止优先于忙时拦截。未匹配请求 ID 的模型输出不会控制新任务。上报位姿为 AMCL 机器人位姿，评估独立采用 Gazebo 真值。

## 4. 实验设计与结果

{metrics}
语言15条测试句与提示示例不同，包含同义表达、人员称谓、未知目标、模糊指代、否定与顺序句。正确判定采用严格类别一致；非枚举输出算错。导航三条明确指令各三轮，从相同初始点复位后真实执行全链路；统计包含所有九轮，不以重试成功覆盖失败。该开发场景和固定目标在调参中使用过，所以不能把导航结果解释为开放场景泛化。

正确到达同时要求：目标类正确、Nav2成功、视觉闭环满足、真值距预期地标≤2 m及停车1秒漂移<3 cm。端到端时间用单调墙钟；P95使用九个值的线性百分位。模型加载发生于测试前，加载时间不计单次任务时延；推理时间纳入任务时延。

![量化结果](evidence/metrics.png)

[逐轮表格](README.md#实测指标) · [完整CSV](data/navigation_trials.csv) · [测试源码](../../tools/labs/evaluate_semantic_navigation.py)。首轮 {summary['pilot_correct']}/{len(pilot)}，修订后 {ok}/{len(nav)}；样本小、场景固定，不作统计显著性或泛化结论。

## 5. 失败分析与改进

首轮瓶子虽导航成功，最终朝向偏差使瓶子位于相机边缘；没有检测就不前进，30秒后失败停车。原椅子海滩照片在人与背景干扰下，实际相机检测约0.25并容易丢失，同样失败。首轮人员成功。改进为目标地图方位引导的有限转向搜索，以及替换有出处的椅子裁剪；实际相机复查椅子置信度约0.76。阈值从0.30调至0.23，不把静态裁剪图检测当导航证明。

语言模型的顺序复合句输出“bottle person”，二选一句输出“bottle or chair”，均因非枚举被拒绝；“去苹果那里”错误输出person。这是合法格式仍可能意图错误的实际反例。后续应加独立负例集、改善语言模型与不确定性拒绝，不能只靠枚举校验。此次保留原始15条结果，不依据答案覆盖输出。

工程修复还包括 rclpy Node.clients 保留属性冲突、Gazebo纹理资源安装路径、Ogre材质格式，以及忙时停止指令的优先级。仿真运行中出现过TF时间滞后警告；未以警告直接当失败，任务按真实动作与闭环结果计分。

## 6. 验证、复现与材料

保护测试真实发布不支持指令、错误请求 ID 数据包、忙时新目标与导航中停止，详细事件保留。错误ID属于协议注入测试，与真实模型准确率分开。源码编译、启动参数、依赖加载、模型SHA256、Qt控制台加载与证据完整性另做检查。完整版本、下载校验与照片来源均在data目录。

[复现命令](REPRODUCE.md) · [3–5分钟连续监控视频](evidence/semantic_demo.mp4) · [答辩讲稿](DEMO_SCRIPT.md)。视频由实际ROS图像与遥测绘制，不声称是桌面原始录屏；任务复位明确标注。

## 7. 局限与下一步

照片板替代真实3D物体，位置先验已知，地图不是SLAM新测，单一光照与小规模样本均限制结论。系统没有实现桌子与瓶子的关系查询、动态人员追踪、开放词汇目标定位或真实相机公制目标重建。应在新场景/新指令上独立验证，并用真实相机标定与深度/多视角接地替换目前的几何先验与尺度启发。

姓名学号、实际分工、现场答辩互评和个人反思由本人确认；本材料不代替教师验收。
""",encoding='utf-8')
if a.encode:
 import imageio_ffmpeg,cv2
 raw=P/'evidence/release_raw.avi';cap=cv2.VideoCapture(str(raw));duration=cap.get(cv2.CAP_PROP_FRAME_COUNT)/cap.get(cv2.CAP_PROP_FPS);cap.release()
 assert duration>=180,('Need at least 3 minutes actual footage',duration)
 target=min(290,duration)
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-i',str(raw),'-t',str(target),'-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(P/'evidence/semantic_demo.mp4')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 (P/'data/video_manifest.json').write_text(json.dumps({'source':'continuous live ROS monitor capture release_raw.avi','source_duration_s':duration,'export_duration_s':target,'playback_fps':5,'speed':'variable sampling; wall time comes only from telemetry','audio':False,'note':'continuous periodic samples; playback may be faster than wall time; no fabricated navigation frames'},indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
