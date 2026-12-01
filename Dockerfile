# 课程 ROS 2 环境镜像（Ubuntu 22.04 + ROS 2 Humble）
# 用法：
#   docker build -t ai-ugv-course .
#   docker run -it --net=host --env="TURTLEBOT3_MODEL=waffle_pi" ai-ugv-course
FROM ros:humble-ros-base-jammy

ENV DEBIAN_FRONTEND=noninteractive
ENV TURTLEBOT3_MODEL=waffle_pi

RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-turtlebot3* \
    ros-humble-navigation2 ros-humble-nav2-bringup \
    ros-humble-slam-toolbox \
    ros-humble-ros-gz-sim ros-humble-ros-gz-bridge \
    ros-humble-teleop-twist-keyboard \
    ros-humble-vision-msgs \
    ros-humble-nav2-simple-commander \
    ros-humble-xacro ros-humble-joint-state-publisher \
    python3-pip git \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir ultralytics opencv-python py-trees

# 课程工作区（挂载源码后 colcon build）
WORKDIR /root/ai-unmanned-systems-course
COPY . /root/ai-unmanned-systems-course

RUN . /opt/ros/humble/setup.sh && colcon build --symlink-install || true

RUN echo 'source /opt/ros/humble/setup.bash' >> /root/.bashrc \
    && echo 'source /root/ai-unmanned-systems-course/install/setup.bash' >> /root/.bashrc \
    && echo 'export TURTLEBOT3_MODEL=waffle_pi' >> /root/.bashrc

CMD ["bash"]
