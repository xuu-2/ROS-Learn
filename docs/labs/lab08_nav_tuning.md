# Lab 08 — 导航调参与评估（第 8 次课 · 新增 · 期中）

> 先 `source install/setup.bash` 并 `export TURTLEBOT3_MODEL=waffle_pi`。

## 本课定位

- **知识输入**：Dijkstra / A\* 与 DWB / TEB / RPP 的取舍；参数整定方法；导航评价指标（到达率、平均时延、路径长度、避障成功率）；**实验设计与数据记录规范**。
- **教师演示**：修改速度上限与目标容差，现场对比"更快但更易冲出"与"更稳但更慢"两种表现。
- **课堂任务**：做一次**对照实验**——改一组参数、批量跑同一组目标点、记录指标、画对比图。
- **项目挂载**：形成项目导航模块的指标基线，纳入骨架的评估记录。

## 目标

掌握"改参数 → 批量跑 → 出指标"的标准实验流程，为本项目（以及第 15 次课的系统评估）建立方法范式。

## 前置

- 已完成 Lab 07（会用 RViz 与命令行下发目标，有航点表）。

---

### 步骤 1：明确实验设计（先设计再动手）

一次合格的对照实验要固定三件事：

1. **自变量**：一次只改一组参数（如 `max_vel_x`）；
2. **控制变量**：同一张地图、同一组航点、同一初始位姿、同一仿真时钟；
3. **重复次数**：每组参数至少跑 3 轮，记录每轮结果（不能只跑一次就下结论）。

在检查点中先写出你的实验计划：改哪个参数、取哪两个值、怎么评"好坏"。

### 步骤 2：准备参数文件

复制一份 Nav2 参数并修改（以 DWB 为例）：

```bash
$ cp /opt/ros/humble/share/nav2_bringup/params/nav2_params.yaml my_params.yaml
$ gedit my_params.yaml
```
关注这些参数（均在 `controller_server` / `planner_server` 节）：

| 参数 | 默认参考 | 调大后 | 调小后 |
|---|---|---|---|
| `FollowPath.max_vel_x` | 0.26 | 更快、易冲 | 更稳、更慢 |
| `FollowPath.xy_goal_tolerance` | 0.25 | 到位更松 | 精确但易震荡 |
| `inflation_radius`（costmap） | 0.55 | 绕障更保守 | 更贴墙、易剐蹭 |

### 步骤 3：写批量导航脚本（必做）

用 `BasicNavigator` 依次走 Lab 07 的 4 个航点并统计指标。新建 `nav_batch.py`：

```python
import rclpy, time, csv, sys
from nav2_simple_commander.robot_navigator import BasicNavigator
from geometry_msgs.msg import PoseStamped

def run(waypoints, csv_path):
    rclpy.init()
    nav = BasicNavigator('nav_batch')
    nav.waitUntilNav2Active()
    rows = []
    for i, (x, y) in enumerate(waypoints):
        g = PoseStamped()
        g.header.frame_id = 'map'
        g.header.stamp = nav.get_clock().now().to_msg()
        g.pose.position.x, g.pose.position.y = float(x), float(y)
        g.pose.orientation.w = 1.0
        t0 = time.time()
        nav.goToPose(g)
        ok = nav.isTaskComplete()
        rows.append([i, x, y, ok, round(time.time() - t0, 1)])
        print(f'G{i+1} ok={ok} t={time.time()-t0:.1f}s')
    with open(csv_path, 'w', newline='') as f:
        csv.writer(f).writerows([['goal', 'x', 'y', 'reached', 'time_s']] + rows)

if __name__ == '__main__':
    pts = [(float(a), float(b)) for a, b in
           (p.split(',') for p in sys.argv[2:])]        # 用法: 脚本 输出.csv "1.5,1.0" "2.0,-0.5" ...
    run(pts, sys.argv[1])
```
运行：
```bash
$ python3 nav_batch.py runA.csv "1.5,1.0" "2.0,-0.5" "0.5,-1.5" "-1.5,0.5"
```
**预期输出**（每行一个航点）
```
G1 ok=True t=18.3s
G2 ok=True t=12.1s
...
```

### 步骤 4：跑对照实验（必做）

| 组别 | 参数改动 | 每轮结果 |
|---|---|---|
| A（基线） | 默认参数 × 3 轮 | runA1/A2/A3.csv |
| B（更快） | `max_vel_x` +50% × 3 轮 | runB1/B2/B3.csv |

每组跑完后用脚本汇总：**到达率 = 到达数 / 总目标数**，**平均时延**与 **P95 时延**（汇总脚本可直接参考 `tools/eval_park_patrol.py` 的统计写法）。

### 步骤 5：出图与结论（必做）

用 matplotlib 画柱状对比图（两组的平均时延 ± 波动范围，或每个航点的时延对比），并在结果旁写三句话：
1. 改了什么（自变量与取值）；
2. 数据说明什么（到达率 / 时延变化）；
3. 工程结论（你为巡检系统选哪组参数，为什么——快不一定好）。

---

## ✅ 检查点（当次课内提交）

1. 实验计划（自变量、取值、评价指标）。
2. `nav_batch.py` 源码 + 6 份 CSV（A×3、B×3）。
3. 对比图 + 三句话结论。

## 🎯 最低完成线与进阶线

- **必做**：步骤 1–5，检查点 1–3 提交。
- **选做（进阶线）**：加第三组 C（改 `inflation_radius` 或换 `RegulatedPurePursuit` 控制器）形成三组对比；统计路径长度（`/plan` 话题积分）；把流程整理成"一条命令跑完并出表"的 shell 脚本。

## 🛠 常见问题

- **某些轮次没到达（ok=False）** → 这就是**数据**，不要删；在结论里分析失败原因（超时？卡住？）。
- **改了参数没生效** → 参数文件路径是否传对（`params_file:=`）；是否重启了 Nav2。
- **每次轮结果差异很大** → 检查初始位姿是否一致；仿真时钟（`use_sim_time`）是否开启；不要用真实时间手工掐表。
- **`BasicNavigator` 报错** → 参照 `course_ugv/park_patrol.py`（骨架里的正确用法）检查导入与 `waitUntilNav2Active`。
