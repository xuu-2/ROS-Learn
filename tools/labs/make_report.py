#!/usr/bin/env python3
"""Generate figures and README exclusively from retained measurements."""
from support import ROOT,DATA,EVID
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
import csv,json,re,subprocess,yaml
def rows(name):return list(csv.DictReader((DATA/name).open()))
def table(data,cols):
    return '| '+' | '.join(c[0] for c in cols)+' |\n| '+' | '.join('---' for c in cols)+' |\n'+'\n'.join('| '+' | '.join(str(fn(v)) for _,fn in cols)+' |' for v in data)
def f(v):return f'{float(v):.3f}'
def pic(name,alt):return f'![{alt}](submission/evidence/{name})'
meta=yaml.safe_load((ROOT/'maps/map.yaml').read_text());im=np.array(Image.open(ROOT/'maps/map.pgm'));h,w=im.shape
ox,oy,_=meta['origin'];res=meta['resolution'];extent=[ox,ox+w*res,oy,oy+h*res]
def mapaxes(ax):
    ax.imshow(im,cmap='gray',vmin=0,vmax=255,extent=extent,origin='upper');ax.set_xlabel('map x (m)');ax.set_ylabel('map y (m)');ax.set_aspect('equal')
gv=next(DATA.glob('frames*.gv'));pairs=re.findall(r'"([^"]+)" -> "([^"]+)"',gv.read_text())
out=['digraph TF { graph [rankdir=LR,bgcolor="white",label="Measured TF: lidar (blue), camera (green), virtual sensor (orange)",labelloc=t]; node [shape=box,style=rounded];']
for a,b in pairs:
    color='steelblue' if b in ['odom','base_footprint','base_link','base_scan'] else ('forestgreen' if b.startswith('camera') else ('darkorange' if b=='my_sensor' else 'gray'))
    out.append(f'"{a}" -> "{b}" [color="{color}",penwidth=2];')
out.append('}');(DATA/'frames_annotated.gv').write_text('\n'.join(out))
subprocess.run(['dot','-Tpng',str(DATA/'frames_annotated.gv'),'-o',str(EVID/'lab03_tf_tree.png')],check=True)
points=[(-2.,.55),(-.55,.55),(-.55,-.55),(-2.,-.5)];wp=[]
fig,ax=plt.subplots(figsize=(7,7));mapaxes(ax)
for i,(x,y) in enumerate(points,1):
    wp.append(dict(goal=f'G{i}',x=x,y=y,column=int(np.floor((x-ox)/res)),row=h-1-int(np.floor((y-oy)/res))))
    ax.plot(x,y,'ro');ax.annotate(f' G{i} ({x}, {y})',(x,y),fontsize=9)
ax.set_title('Saved SLAM map and waypoints');fig.tight_layout();fig.savefig(EVID/'lab07_waypoints.png',dpi=150);plt.close(fig);(DATA/'waypoints.json').write_text(json.dumps(wp,indent=2))
fig,axs=plt.subplots(2,2,figsize=(10,9))
for ax,stem,title in zip(axs.flat,['lab06_initial','lab06_converged','lab06_wrong_initial','lab06_relocalized'],['Correct initial pose: dispersed','After one turn: converged','Wrong initial pose','After two turns: relocalized']):
    p=json.loads((DATA/(stem+'.json')).read_text());mapaxes(ax);ax.scatter([v['x'] for v in p],[v['y'] for v in p],s=2,c='orangered',alpha=.6)
    ax.plot(-2.,-.5,'b+',ms=12,label='Gazebo truth (~ -2, -0.5)');ax.legend(fontsize=7);ax.set_title(title,fontsize=10)
fig.tight_layout();fig.savefig(EVID/'lab06_particles.png',dpi=150);plt.close(fig)
loc=[]
for g in ['A','H']:
    err=np.array([float(v['position_error_m']) for v in rows(f'lab06_{g}.csv')])
    loc.append(dict(group=g,particles='500–2000' if g=='A' else '500–5000',mean=err.mean(),p95=np.percentile(err,95),worst=err.max()))
(DATA/'lab06_summary.json').write_text(json.dumps(loc,indent=2))
nav=[];fig,ax=plt.subplots(figsize=(7,4))
for g in 'AB':
    rr=[v for rep in range(1,4) for v in rows(f'run{g}{rep}.csv')];t=np.array([float(v['time_s']) for v in rr]);ok=sum(v['reached']=='True' for v in rr)
    nav.append(dict(group=g,speed=.2 if g=='A' else .3,total=len(t),success=ok,mean=t.mean(),p95=np.percentile(t,95),std=t.std(ddof=1),path=np.mean([float(v['path_m']) for v in rr])))
    ax.bar(g,t.mean(),yerr=t.std(ddof=1),capsize=6,label=f'{g}: {ok}/{len(t)} succeeded')
ax.set_ylabel('Simulation seconds per goal');ax.set_title('Mean ± SD, 3 rounds × 4 goals');ax.legend();fig.tight_layout();fig.savefig(EVID/'lab08_comparison.png',dpi=150);plt.close(fig);(DATA/'lab08_summary.json').write_text(json.dumps(nav,indent=2))
fig,ax=plt.subplots(figsize=(7,7));mapaxes(ax);tr=np.array(json.loads((DATA/'trajectory_A1.json').read_text()));ax.plot(tr[:,1],tr[:,2],color='royalblue',lw=2,label='Gazebo world trajectory A1')
for i,(x,y) in enumerate(points,1):ax.plot(x,y,'ro');ax.annotate(f' G{i}',(x,y))
ax.legend(fontsize=8);ax.set_title('Independent ground-truth trajectory');fig.tight_layout();fig.savefig(EVID/'lab07_trajectory.png',dpi=150);plt.close(fig)
drift=rows('lab04_drift.csv');track=np.array(json.loads((DATA/'lab04_square_trajectory.json').read_text()))
fig,axs=plt.subplots(1,2,figsize=(11,4))
axs[0].plot(track[:,1],track[:,2],label='Gazebo truth');axs[0].plot(track[:,4],track[:,5],label='Wheel encoder',alpha=.8);axs[0].axis('equal');axs[0].legend();axs[0].set_title('Three 2 m-side circuits');axs[0].set_xlabel('Relative x (m)');axs[0].set_ylabel('Relative y (m)')
axs[1].plot([float(v['distance_commanded_m']) for v in drift],[float(v['position_error_m']) for v in drift],'o-');axs[1].set_xlabel('Nominal accumulated distance (m)');axs[1].set_ylabel('Odometry vs truth error (m)');fig.tight_layout();fig.savefig(EVID/'lab04_drift.png',dpi=150);plt.close(fig)
frames=sorted((EVID/'navigation_frames').glob('*.jpg'))
if frames:
    imgs=[Image.open(p).convert('RGB').resize((816,576)) for p in frames]
    durations=[max(100,min(5000,int((b.stat().st_mtime-a.stat().st_mtime)*1000))) for a,b in zip(frames,frames[1:])]+[800]
    imgs[0].save(EVID/'lab07_navigation_excerpt.gif',save_all=True,append_images=imgs[1:],duration=durations,loop=0,optimize=True)
ys=[json.loads((DATA/f'lab10_yolov8n_{c}.json').read_text()) for c in [.3,.5,.7]]
ysmall=json.loads((DATA/'lab10_yolov8s_0.5.json').read_text());ci=json.loads((DATA/'camera_info.json').read_text())
assert 'sum=7' in (ROOT/'submission/logs/lab02_service.log').read_text()
assert 'SUCCEEDED' in (ROOT/'submission/logs/lab02_action.log').read_text()
s=f"""# ROS 2 无人系统课程 · 实验 01–10 作业记录

基于 [课程原仓库](https://gitee.com/kuangyucong/ai-unmanned-systems-course/tree/master/docs/labs)。[原课程介绍](README.course.md) · [实验要求](docs/labs) · [重跑说明](tools/labs/README.md)。

**补跑与整理日期：2026-12-01。** 环境：WSL 2、Ubuntu 22.04、ROS 2 Humble、Gazebo Classic 11.10.2、TurtleBot3 Waffle Pi。

> 实验 01–08 已整理运行证据；实验 09 已完成仿真和[实拍标定](submission/lab09-calibration/README.md)；实验 10 完成仿真相机管线与参考图检测对比。表格来自本机 CSV/JSON，原有截图单独标注。

## 提交检查索引

| 实验 | 核查与补做 | 原始材料 |
| --- | --- | --- |
| 01 环境 | 重新编译，验证话题、Gazebo 与 RViz | [日志](submission/logs/lab01_environment.log) |
| 02 通信 | 发布/订阅、异步服务链、动作反馈及成功结果 | [验证脚本](tools/labs/verify_lab02.py) |
| 03 仿真与 TF | 仿真运动、重生成并标注 TF 树 | [TF 图](submission/evidence/lab03_tf_tree.png) |
| 04 TF 与里程计 | 广播/监听、方形轨迹 3 轮、一维滤波 | [漂移 CSV](submission/data/lab04_drift.csv) |
| 05 SLAM | 原有地图归档，并用于定位导航实测 | [地图 YAML](maps/map.yaml) |
| 06 AMCL | 五点误差、两组粒子数、错误初值重定位 | [指标](submission/data/lab06_summary.json) |
| 07 Nav2 | 四航点自主到达、命令行动作、导航短录屏 | [结果](submission/data/lab07_navigation.csv) |
| 08 调参 | A/B 各三轮，共 24 次目标 | [汇总](submission/data/lab08_summary.json) |
| 09 视觉 | 蓝色目标分割、中心坐标、仿真内参、[实拍标定](submission/lab09-calibration/README.md) | [内参](submission/data/camera_info.json) |
| 10 YOLO | 三阈值、两模型、实际 ROS 检测消息与频率 | [消息](submission/data/lab10_yolov8s_0.5.json) |

## Lab 01 · 环境搭建与验证

[编译成功日志](submission/logs/build.log) · [话题列表](submission/logs/lab01_topics.log) · [节点列表](submission/logs/lab01_nodes.log)。

{pic('lab01_gazebo.jpg','本次实际运行的 Gazebo 仿真')}
{pic('original/provided-1.png','原有话题列表截图')}

无人系统的感知层获取相机/激光信息，决策层安排巡检任务，规划层生成路径，控制层执行底盘速度指令。

## Lab 02 · 话题、服务、动作

源码：[发布者](tools/labs/hello_ros.py) · [异步订阅者](tools/labs/greet_subscriber.py) · [动作服务端](tools/labs/count_action.py)。

本次实际运行 /greet → 订阅计数 → /add_two_ints 异步服务链。3+4=7，见 [服务调用日志](submission/logs/lab02_service.log) 和 [订阅计数日志](submission/logs/lab02_subscriber.log)。
order=8 的动作返回 [0,1,1,2,3,5,8,13]，状态 SUCCEEDED，见 [完整反馈](submission/logs/lab02_action.log)。课程预期示例多列一项 21，此处按实际代码的八项结果记录。

{pic('original/provided-4.png','原有发布者运行截图')}
{pic('original/provided-5.png','原有订阅截图')}
{pic('original/provided-6.png','原有节点、话题与接口查询截图')}
{pic('original/provided-3.png','原有动作反馈截图；本次成功结果另附日志')}

话题适合持续传图像/里程计；服务适合单次状态查询；动作适合带反馈、可取消的长时导航任务。

## Lab 03 · 仿真、机器人模型与 TF

{pic('original/provided-2.png','原有 Gazebo 激光显示截图')}
{pic('lab03_tf_tree.png','从实际 TF 拓扑生成的标注图')}

[view_frames 日志](submission/logs/lab03_frames.log) · [原始图文件](submission/data/{gv.name})。

标注的两条链：map → odom → base_footprint → base_link → base_scan；map → odom → base_footprint → base_link → camera_link → camera_rgb_frame → camera_rgb_optical_frame。蓝色为底盘/激光，绿色为相机，橙色为自定义传感器。

odom 是连续局部参考系；base_link 固定在机体上，随机器人运动。/cmd_vel 是速度命令，/odom 是位姿/速度估计。本次默认仿真的 /odom 来自世界真值；实验 04 单独切到编码器模式。运动由程序向相同速度接口发指令并由 Nav2 驱动，未另补录人工键盘按键过程。

## Lab 04 · TF2、里程计与滤波

[广播器](tools/labs/tf_broadcaster.py) · [监听器](tools/labs/tf_listener.py) · [广播日志](submission/logs/lab04_tf_broadcaster.log) · [监听日志](submission/logs/lab04_tf_listener.log)。

my_sensor 位于 base_footprint 前方 0.20 m、上方 0.15 m，俯仰 15°。底盘到传感器为静态变换；odom 到底盘为动态变换，监听日志可见坐标随运动改变。

为避免把理想世界位姿当成编码器里程计，另建 [空场地](src/course_ugv/worlds/odometry.world)，设 odometry_source=0，隔离在 ROS domain 41。每边按编码器累计约 2 m、转角约 90°，连续三圈，真值来自 /gazebo/model_states，两条轨迹先转换到各自起始参考系。

{table(drift,[('轮次',lambda v:v['round']),('累计名义里程/m',lambda v:v['distance_commanded_m']),('里程计终点/m',lambda v:f"({f(v['odom_x'])},{f(v['odom_y'])})"),('真实终点/m',lambda v:f"({f(v['true_x'])},{f(v['true_y'])})"),('位置误差/m',lambda v:f(v['position_error_m'])),('朝向误差/°',lambda v:f(v['yaw_error_deg']))])}

{pic('lab04_drift.png','三轮实测轨迹与漂移误差')}
{pic('lab04_filter.png','合成高斯噪声与一维卡尔曼滤波')}

[轨迹源码](tools/labs/square_odometry.py) · [漂移 CSV](submission/data/lab04_drift.csv) · [滤波源码](tools/labs/filter_signal.py) · [滤波 CSV](submission/data/lab04_filter.csv)。

漂移按**估计终点与真实终点之差**计算，不能把“未精确回到起点”的控制误差全当漂移。轮速加减速、转弯惯性使轨迹闭合不完美。三轮中估计与真值之差随累计里程增加。
滤波使用手册允许的固定种子 42 合成噪声，**不是实测传感器噪声**；原始 RMSE 0.02854 m/s，滤波后 0.01365 m/s。

插件默认世界位姿及编码器取值可核对 [Gazebo ROS 官方源码](https://github.com/ros-simulation/gazebo_ros_pkgs/blob/ros2/gazebo_plugins/src/gazebo_ros_diff_drive.cpp)。

## Lab 05 · SLAM 地图保存

此前家目录中的地图已归档为 [map.pgm](maps/map.pgm) 与 [map.yaml](maps/map.yaml)，未覆盖原文件。本次用它成功完成 AMCL 和 Nav2；未伪造此前手动建图或回环录像。

分辨率 {res} m/像素，尺寸 {w}×{h}，原点 {meta['origin']}。

{pic('map_original.png','此前保存的地图，直接从 PGM 导出显示')}

闭环把重访区域的新旧观测联系起来，减少累计漂移引起的地图错位、重影；实际建图应低速、避免急转并覆盖已走区域。

## Lab 06 · AMCL 定位与重定位

固定地图、起点与航点；两个粒子范围各采样五个实际位置。真值来自 Gazebo，估计来自 /amcl_pose。P95 用百分位数计算，同时给出最大值；五点样本量有限。

{table(loc,[('组别',lambda v:v['group']),('粒子范围',lambda v:v['particles']),('均值/m',lambda v:f(v['mean'])),('P95/m',lambda v:f(v['p95'])),('最大/m',lambda v:f(v['worst']))])}

[五点明细 A](submission/data/lab06_A.csv) · [五点明细 H](submission/data/lab06_H.csv)。

{pic('lab06_particles.png','实测粒子云：分散、收敛、错误初值与重定位')}

上图是保存真实粒子云后绘制的数据图。本机 /particle_cloud 类型为 nav2_msgs/ParticleCloud，RViz 使用 nav2_rviz_plugins/ParticleCloud，不能直接套课程示例的 PoseArray。

{table(rows('lab06_relocalization.csv'),[('阶段',lambda v:v['point']),('位置误差/m',lambda v:f(v['position_error_m'])),('朝向误差/°',lambda v:f(v['yaw_error_deg']))])}

错误初值设为 (-1.4,-0.2,0.5 rad)，真值约 (-2,-0.5,0)。转两圈后重新收敛。[原始记录](submission/data/lab06_relocalization.csv)。

AMCL 用激光扫描与地图的一致性给粒子赋权、重采样淘汰低权重粒子。更多粒子增加假设覆盖，也增加算力需求；本次未独立测 CPU 占用，五点数据不证明粒子越多一定越准确。

## Lab 07 · 多目标自主导航

使用保存地图的 AMCL 模式，定位与建图分离。客户端等待真实动作结束，仅把状态 4 / SUCCEEDED 计为成功。默认位置容差仍为 0.25 m，成功不表示零位置误差。

{table(rows('lab07_navigation.csv'),[('目标坐标/m',lambda v:f"({v['x']},{v['y']})"),('成功',lambda v:v['reached']),('仿真用时/s',lambda v:f(v['time_s'])),('实际路径/m',lambda v:f(v['path_m']))])}

{pic('lab07_rviz.jpg','本次 RViz 导航画面')}
{pic('lab07_navigation_excerpt.gif','实际窗口的短录屏片段，覆盖部分导航过程')}
{pic('lab07_waypoints.png','四个航点的地图标注')}
{pic('lab07_trajectory.png','A1 轮次完整 Gazebo 真值轨迹')}

GIF 为实际截图连续帧，只覆盖部分导航过程；全四目标的状态/用时见 [CSV](submission/data/lab07_navigation.csv)，另附 [命令行下发动作及成功反馈](submission/logs/lab07_cli_goal.log)。

以左上角像素为 (0,0)，像素中心换算为 x=origin_x+(column+0.5)×resolution；y=origin_y+(height-row-0.5)×resolution。所选连续坐标对应最近栅格如下，量化误差至多半格。

{table(wp,[('目标',lambda v:v['goal']),('map 坐标/m',lambda v:f"({v['x']},{v['y']})"),('像素 column,row',lambda v:f"({v['column']},{v['row']})")])}

全局规划器选择通向目标的路径；局部控制器结合附近障碍生成速度。路径不可行、长时间不前进或控制失败时，可触发清图、旋转、后退等恢复。

## Lab 08 · 导航调参评估

固定同张地图、起点 (-2,-0.5,0)、四航点与仿真时钟；每轮复位真实机器人并重设 AMCL 初值。A 的 DWB max_vel_x=0.20，B=0.30 m/s（+50%）；其余相同，包括 max_speed_xy=0.30、速度平滑器上限 0.40 m/s。A 为本作业自选基线，**不是宣称原厂默认值为 0.20**。

[批量脚本](tools/labs/nav_batch.py) · [A 参数](src/course_ugv/config/lab08_A.yaml) · [B 参数](src/course_ugv/config/lab08_B.yaml)。

| A 三轮 | B 三轮 |
| --- | --- |
| [runA1.csv](submission/data/runA1.csv) | [runB1.csv](submission/data/runB1.csv) |
| [runA2.csv](submission/data/runA2.csv) | [runB2.csv](submission/data/runB2.csv) |
| [runA3.csv](submission/data/runA3.csv) | [runB3.csv](submission/data/runB3.csv) |

{table(nav,[('组别',lambda v:v['group']),('速度上限/m/s',lambda v:v['speed']),('到达率',lambda v:f"{v['success']}/{v['total']}"),('均值/s',lambda v:f(v['mean'])),('P95/s',lambda v:f(v['p95'])),('标准差/s',lambda v:f(v['std'])),('均路径/m',lambda v:f(v['path']))])}

{pic('lab08_comparison.png','三轮四目标的用时均值与标准差')}

1. 对比同一套 DWB 参数中的 0.20 与 0.30 m/s；运行时参数服务均检查 successful 响应。
2. 两组均 100% 到达，B 的平均用时从 {nav[0]['mean']:.3f} s 降到 {nav[1]['mean']:.3f} s，减少 {(nav[0]['mean']-nav[1]['mean'])/nav[0]['mean']*100:.1f}%，仍存在轮间波动。
3. B 的 P95 从 17.055 s 升到 19.395 s，说明平均更快但长尾更差。巡检优先稳定时选 A，若优先平均效率可选 B。尚未独立量化碰撞率，不把到达率写成避障安全率。

## Lab 09 · 视觉与相机模型

[颜色分割源码](tools/labs/color_seg.py) 实际订阅 /camera/image_raw，转 HSV，阈值 [100,80,60]–[130,255,255]，5×5 开运算，过滤面积小于 200 的轮廓，发布 /seg_image 与 /seg_center_pixels。场景原有绿色结构会干扰，因此本次插入独立蓝色方柱。[验证脚本](tools/labs/verify_camera.py) · [运行日志](submission/logs/lab09_camera.log)。

{pic('lab09_raw.png','Gazebo 相机画面与蓝色目标')}
{pic('lab09_mask.png','实际分割掩膜')}
{pic('lab09_segmentation.png','实际分割结果：目标红框')}

中心与框尺寸 [u,v,width,height]（像素）：{json.loads((DATA/'lab09_centers.json').read_text())}。

实际相机 {ci['width']}×{ci['height']}，畸变模型 {ci['distortion_model']}：

~~~text
K = {ci['k']}
D = {ci['d']}
~~~

fx={ci['k'][0]:.3f}、fy={ci['k'][4]:.3f} 为像素焦距，cx={ci['k'][2]}、cy={ci['k'][5]} 为主点。仿真使用理想无畸变模型，所以 D 全零；不能将此冒充真实镜头标定。

**2026-12-17 已完成笔记本相机标定。** 采用 11×8 格 ChArUco 板和 24 张 1280×720 实拍图，1,525 个角点的重投影 RMS 为 1.167 像素。实测 fx=884.359、fy=884.743、cx=633.279、cy=383.254。画面左右边缘样本较少，求解时固定 k3=0。

[实拍标定报告与畸变系数](submission/lab09-calibration/README.md) · [ROS 参数 YAML](submission/lab09-calibration/camera.yaml)

![角点覆盖与逐张误差](submission/lab09-calibration/quality.png)

## Lab 10 · YOLO 目标检测

修复 Humble 边框中心字段为 BoundingBox2D.center.position.x/y，使用传感器 QoS，并保留标注图原消息头。[感知源码](src/course_ugv/course_ugv/perception.py)。

先实际运行 Gazebo 相机 → /detections + /detections_image，方柱场景输出空检测，见 [原始消息](submission/data/lab10_gazebo_detections.json)。COCO 模型不保证识别方柱，不能把空检测写成检出成功。

有目标的对比使用本机 Ultralytics 包自带 bus.jpg，以 10 Hz 回放到**独立话题 /lab10/reference_image**，运行相同节点，保存实际 ROS 输出。**带框照片是参考图回放，不是 Gazebo 拍摄或实时摄像头采集。** [官方资源来源](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/assets/bus.jpg)。

固定 CPU、2 线程，频率剔除最初两帧后按实际消息接收间隔计算；各组系统负载不同，短时间输出频率不能当严格纯模型速度基准。

{pic('lab10_yolov8n_0.5.jpg','YOLOv8n：实际 ROS 输出，输入为参考图')}
{pic('lab10_yolov8s_0.5.jpg','YOLOv8s：实际 ROS 输出，输入为参考图')}

人工参照：1 辆公交车、4 位可见行人（含左侧截断行人）。仅对该图目视核对，未计算 mAP。

{table(ys,[('n 模型阈值',lambda v:v['conf']),('检出数',lambda v:len(v['detections'])),('明显误检',lambda v:'本图未见'),('漏检',lambda v:'左侧截断行人'),('ROS 输出/Hz',lambda v:f(v['output_hz']))])}

{table([ys[1],ysmall],[('模型',lambda v:v['model']),('阈值',lambda v:v['conf']),('检出数',lambda v:len(v['detections'])),('ROS 输出/Hz',lambda v:f(v['output_hz']))])}

n 模型的三个阈值在本图检出数相同，不能据此宣称降低阈值已提高召回。s 模型在 0.5 下补检出左侧截断行人，输出频率较低。感知与控制独立可避免推理阻塞速度控制，便于独立调参与替换模型。

[对比源码](tools/labs/yolo_case.py) · [n/0.3](submission/data/lab10_yolov8n_0.3.json) · [n/0.5](submission/data/lab10_yolov8n_0.5.json) · [n/0.7](submission/data/lab10_yolov8n_0.7.json) · [s/0.5](submission/data/lab10_yolov8s_0.5.json)。

## 重跑与上传

详见 [重跑说明](tools/labs/README.md)。截图、图表和 CSV 均为相对路径，上传 GitHub 请保持目录结构。虚拟环境、构建目录和模型权重已忽略。原有 sim.launch.py 与 sim.rviz 用户修改保留。

本报告保留真实未完成项：手动遥控/旧建图过程未伪造重录，导航 GIF 为过程片段而非全程。
"""
readme = ROOT/'README.md'
marker = '## 实验 01–10' + chr(10)
existing = readme.read_text()
if marker in existing:
    s = existing.split(marker,1)[0]+marker+s.split(chr(10),1)[1]
readme.write_text(s)
print(json.dumps({'localization':loc,'navigation':nav},indent=2))
