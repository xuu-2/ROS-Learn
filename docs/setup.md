# 环境安装（docs/setup.md）

面向《人工智能系统设计——无人系统》实践课。推荐 **Ubuntu 22.04 + ROS 2 Humble**（或 24.04 + Jazzy）。

## 方案 A：本机

### 1. 安装 Ubuntu 22.04 LTS

Ubuntu 是 Linux 的一种，是一种计算机系统，它需要安装在硬盘中。

#### 1.1 决定 Ubuntu 装在哪里

接下来，决定一下你的 Ubuntu 装在哪个硬盘中？

（1）虚拟机（2）与 Windows 共用一个硬盘，即一般说的双系统（3）Ubuntu 单独一个硬盘，单独一台电脑（4）Ubuntu 单独一个硬盘 1，Windows 单独一个硬盘 2，硬盘 1 与硬盘 2，装在同一个电脑（5）Ubuntu to Go

（1）虚拟机，即在常用的 Windows 中，使用虚拟机的软件，仿真出一个额外的系统，玩游戏的同学可以类比一下游戏模拟器。很多 ROS 的入门书、教程都让装虚拟机。但是虚拟机在实现 Gazebo 仿真时非常卡，所以上课不建议使用了，在此甚至不需要提虚拟机有哪些软件。在此呼吁上课的同学不要再用虚拟机摸鱼了。

（2）双系统。在同一个硬盘中，安装两种系统。在开机后会有个界面，让选择进入哪一个系统，如图。这样的操作还算优雅，不麻烦。但是，要承担硬盘损坏的风险，毕竟是两个不同的系统，在同一个硬盘中切换运行。如果熟悉电脑硬件，熟悉操作系统原理的话，不怕。另外，安装第二个系统时，要做好硬盘分区，不要把第一个系统覆盖了，所谓的引导分区要知道什么回事。

![](./ubuntu安装_media/media/image1.jpeg)

（3）Ubuntu 单独一个硬盘。这很好理解。买一台全新的笔记本电脑，在上面只安装 Ubuntu 系统，你就获得一个专门用于机器人操作系统设计的电脑了。

![](./ubuntu安装_media/media/image2.jpeg)

（4）两个硬盘对应两个系统。启动时要立刻进入 BIOS，选择你的启动顺序 boot sequence。如图中的 1st boot device、2nd boot device 等，选中谁是 1st，就用哪个硬盘启动。

![](./ubuntu安装_media/media/image3.jpeg)

（5）to go 是走外卖嘛，Ubuntu to Go 就是便携式的 Ubuntu 系统。把 Ubuntu 系统装在一个移动固态 U 盘（也可以装在移动硬盘，从体积、便携性、易丢体质、数据安全、价格、传输速度等方面可以自行对比）里面，使用时，将电脑的安全启动 Secure Boot disable 掉，用该 U 盘启动。跟上面（4）差不多意思，要把 U 盘作为 1st 启动设备。与（4）的区别在于，这个系统是比较方便在断电时进行插拔的。

![303](./ubuntu安装_media/media/image4.jpeg) ![354](./ubuntu安装_media/media/image5.jpeg)

<p align="center">固态U盘　　　　　　　　　　　　　　　　　　移动硬盘</p>

明白了以上区别后，决定你的 Ubuntu 装在哪里？包括学习阶段，以及设备运行阶段。

- 学习阶段，还是比较建议 Ubuntu to Go 的，便携，不影响 Windows 的主力系统。就算以后不用 Ubuntu 了，U 盘格一下可以继续用。
- 设备运行阶段，比如你的移动机器人是用 ROS 开发运行的，那一般是用 Jetson 小电脑、树莓派、小电脑等，在上面安装 Ubuntu 单系统，运行 ROS。
- 工作阶段，如果是深度的 ROS 使用者，那有一台专用的 Ubuntu 电脑也是很合情合理的。

#### 1.2 怎么制作 Ubuntu to Go

我的方法是准备两个 U 盘：

- 第一个 U 盘为 Ubuntu 的系统安装盘，提前在 Ubuntu 官网下载好 22.04 的 Ubuntu 系统镜像，使用 Rufus 软件制作启动 U 盘。这部分过程参考网络。如果没有，只要附近圈子有一个人做好了，那么大家都可以轮着用来安装。这个 U 盘空间不要求太大，速度也不要求快。如果是树莓派的系统安装，有专门的系统镜像。
- 第二个 U 盘要好一点的，当前可以用 120G 的，USB3.1 的固态 U 盘。有的运行时有灯，也很好，因为你可以看着灯，知道它断电了没有。这个 U 盘因为要被装成 Ubuntu 系统，所以要格式化成 fat32 格式。

准备好以上两个 U 盘后，再来一台电脑，开始安装 Ubuntu 到第二个 U 盘。

（1）第一个 U 盘插到 USB，启动电脑，而后快速进入电脑的 BIOS，关闭安全启动，选择该启动 U 盘为 1st boot device。

（2）如果之前镜像制作无误，会进入一个菜单，问你是直接安装还是试用 Ubuntu，如下图。此时选左边第一个先试用一下，因为接着要做一步很重要的修改。

![](./ubuntu安装_media/media/image6.png)

（3）这步非常重要。我是从一个博客中看到学到的，现在已经找不到原链接，但是这样的操作在网络上很少见到。我后来装了一批的 U 盘，发现成功率很高，没出什么问题。由此可见，开源世界中崇尚的分享精神是多么重要，可以帮助到很多人。试用过程中，当然可以熟悉一下 Ubuntu 的一些工具、界面等，具体不说了。现在，请点击左下角九个点，打开程序搜索，找到一个叫 Gparted 的自带软件。这个软件就是硬盘分区大师。

![](./ubuntu安装_media/media/image7.jpeg)

打开这个软件，可以在右上角，确认一下当前电脑连接多少个硬盘设备，包括它原来的硬盘（有些同学的电脑是一个固态硬盘做启动，一个机械硬盘存储），以及当前这个 U 盘 1。现在很重要的一个操作是，找到当前电脑的启动硬盘，找到这个硬盘中的引导分区，改一下这个分区的标签 flag。这个操作叫做 manage flag，管理标签。这样操作的原理是，等下安装 Ubuntu 的时候，把原来的 Windows 的引导信息屏蔽掉，这样装起来就减少了新装系统引导的出错几率，反正我这么多次都成功了。

（4）做了以上准备，可以点击 install 图标安装 Ubuntu 了。有三件事注意一下：

这里又要确定的账户名和 PC 名。比如我为学院装的移动 U 盘，叫做 `gcuXX@gcuXX`。前面的 `gcuXX` 是账户名，后面的 `gcuXX` 是 PC 名，比如 `gcu18@gcu18`。以后 PC 名在多机通讯中会用到，保证不要重复。

另一个让很多人头痛的是 Ubuntu 的分区。我这里有的分区方案是这样的，启动 efi 分区 550M，交换分区 16000M，剩下的都是硬盘的存储分区，挂在一个 `/` 底下，这样类比于在 Windows 你只留一个 C 区。不一定合理，但是能用。熟悉了之后，可以按照自己喜好来分区。

最后一个注意事项，决定了 Ubuntu 的安装位置对不对，有的同学就错在这一步，把此时安装电脑的系统给搞坏了。

（5）消耗时间走安装进度条。

（6）安装完成后，问你要不要重启。这时记得，千万不要重启！要再一次打开 Gparted 软件，把原来硬盘的 flag 给改回来，然后再退出，重启。

（7）这时，一个 Ubuntu to Go 的 U 盘就制作好了，可以在任意电脑，来使用 Ubuntu 系统了。如果第（3）步没有做，那么这个 U 盘 2 有可能只能在这一台电脑上使用。

### 2. 安装 ROS 2 Humble（桌面版）

使用鱼香 ROS 一键安装即可：

```bash
wget http://fishros.com/install -O fishros && . fishros
```

### 3. 安装课程依赖

```bash
sudo apt install -y \
  ros-humble-turtlebot3* \
  ros-humble-navigation2 ros-humble-nav2-bringup \
  ros-humble-slam-toolbox \
  ros-humble-ros-gz-sim ros-humble-ros-gz-bridge \
  ros-humble-teleop-twist-keyboard \
  ros-humble-vision-msgs ros-humble-nav2-simple-commander \
  python3-pip
pip3 install ultralytics opencv-python py-trees
```

### 4. 配置环境变量

把 ROS 2 与环境变量写入 `~/.bashrc`：

```bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
echo "export TURTLEBOT3_MODEL=waffle_pi" >> ~/.bashrc
echo "export GAZEBO_MODEL_PATH=\$GAZEBO_MODEL_PATH:/opt/ros/humble/share/turtlebot3_gazebo/models" >> ~/.bashrc
source ~/.bashrc
```

## 方案 B：Docker（机房零配置，见仓库 Dockerfile）

```bash
docker build -t ai-ugv-course .
docker run -it --net=host --env="TURTLEBOT3_MODEL=waffle_pi" ai-ugv-course
```
> 注意：Docker 内 Gazebo 需要宿主显示，机房建议用方案 A 或 Xvfb。

## 方案 C：WSL2（Windows 用户）

Ubuntu 22.04 on WSL2 + 安装 ROS 2 Humble（同方案 A）。Gazebo 用 `headless` 或 `xvfb-run` 跑，RViz 用 Windows 侧 X Server（VcXsrv）显示。

## 方案 D：虚拟机（推荐 VMware/VirtualBox 给无 Linux 的同学）

只用于临时解决问题。对人工智能专业的学生，真的不建议用虚拟机了。

## 验证

```bash
printenv ROS_DISTRO          # 应输出 humble
ros2 topic list              # 应列出系统话题
colcon --version             # 应已安装
```

## 工作区准备

```bash
mkdir -p ~/ai-unmanned-systems-course/src
# 把本仓库的 src/course_ugv 放入 src/
cd ~/ai-unmanned-systems-course
colcon build --symlink-install
source install/setup.bash
ros2 launch course_ugv sim.launch.py   # 应弹出 Gazebo + RViz
```
